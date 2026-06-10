"""
ShelfWise — Use Case: Update Inventory From Scan
Orchestrates the full scan pipeline:
  1. Identify the product (Gemma 4).
  2. Count items in the frame (YOLOv8).
  3. Upsert the inventory record (InventoryRepository).
  4. Write a scan log entry.
  5. Return a ScanResult DTO.

This is the main entry point called by the API route.
It coordinates the two AI use-cases but does not duplicate their logic.
"""

import logging
from datetime import datetime

from ..dto.scan_result_dto import ScanRequest, ScanResult
from .count_items_in_frame import CountItemsInFrame
from .identify_product_from_image import IdentifyProductFromImage
from ...domain.entities.stock_item import StockItem
from ...domain.services.exceptions import (
    InvalidQuantity,
    LocationNotFound,
)
from ...domain.services.inventory_service import InventoryService
from ...infrastructure.db.repositories.inventory_repository import InventoryRepository
from ...infrastructure.db.repositories.location_repository import LocationRepository

logger = logging.getLogger(__name__)


class UpdateInventoryFromScan:
    """
    Full scan pipeline: identify → count → upsert inventory → log.

    All dependencies are injected so the use-case is fully unit-testable
    with mocked repositories and AI clients.
    """

    def __init__(
        self,
        identify_use_case: IdentifyProductFromImage,
        count_use_case: CountItemsInFrame,
        inventory_repo: InventoryRepository,
        location_repo: LocationRepository,
        inventory_service: InventoryService,
    ) -> None:
        self._identify = identify_use_case
        self._count = count_use_case
        self._inventory = inventory_repo
        self._locations = location_repo
        self._inv_service = inventory_service

    # ─── Public API ──────────────────────────────────────────────────────────

    def execute(self, request: ScanRequest) -> ScanResult:
        """
        Parameters
        ----------
        request : ScanRequest DTO (image_bytes, location_id, operator_hint).

        Returns
        -------
        ScanResult DTO — full details ready to be serialised to JSON by the route.

        Raises
        ------
        LocationNotFound      — location_id does not exist.
        RecognitionFailed     — Gemma could not identify any product.
        ProductNotFound       — product recognised but not in DB.
        AmbiguousRecognition  — multiple DB matches; carries suggestion list.
        InvalidQuantity       — YOLO returned a negative count (shouldn't happen).
        AIServiceUnavailable  — either AI model timed out.
        """
        # ── 1. Validate location ──────────────────────────────────────────
        location = self._locations.get_by_id(request.location_id)
        if not location:
            raise LocationNotFound(request.location_id)

        logger.info(
            "Scan started — location=%s  hint=%r",
            location.code, request.operator_hint,
        )

        # ── 2. Identify product ───────────────────────────────────────────
        # AmbiguousRecognition and RecognitionFailed propagate to the route.
        id_result = self._identify.execute(
            image_bytes=request.image_bytes,
            operator_hint=request.operator_hint,
        )

        # ── 3. Count items ────────────────────────────────────────────────
        count_result = self._count.execute(
            image_bytes=request.image_bytes,
            expected_sku=id_result.sku,
        )

        if count_result.count < 0:
            raise InvalidQuantity(count_result.count)

        logger.info(
            "Scan pipeline — product=%s  count=%d  location=%s",
            id_result.sku, count_result.count, location.code,
        )

        # ── 4. Upsert inventory ───────────────────────────────────────────
        existing = self._inventory.get_by_product_and_location(
            product_id=id_result.product_id,
            location_id=location.id,
        )

        updated_item = self._inv_service.merge_scan(
            existing=existing,
            product_id=id_result.product_id,
            location_id=location.id,
            scanned_count=count_result.count,
        )

        saved_item = self._inventory.upsert(updated_item)
        logger.info("Inventory upserted — stock_item_id=%s", saved_item.id)

        # ── 5. Write scan log ─────────────────────────────────────────────
        scan_log_id = self._inventory.write_scan_log(
            product_id=id_result.product_id,
            location_id=location.id,
            quantity=count_result.count,
            confidence=id_result.recognition_confidence,
            raw_output=id_result.raw_model_output,
        )

        # ── 6. Build and return result ────────────────────────────────────
        return ScanResult(
            scan_log_id=scan_log_id,
            product_id=id_result.product_id,
            sku=id_result.sku,
            product_name=id_result.product_name,
            location_id=location.id,
            location_code=location.code,
            quantity_detected=count_result.count,
            recognition_confidence=id_result.recognition_confidence,
            inventory_updated=True,
            scanned_at=datetime.utcnow(),
        )