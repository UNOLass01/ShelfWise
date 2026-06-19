from __future__ import annotations
import logging
from app.infrastructure.db.repositories.inventory_repository import InventoryRepository
from app.infrastructure.db.repositories.scan_log_repository import ScanLogRepository
from app.application.use_cases.identify_product_from_image import IdentifyProductFromImage
from app.application.use_cases.count_items_in_frame import CountItemsInFrame
from app.infrastructure.ai.image_preprocessor import ImagePreprocessor
from app.domain.entities.stock_item import StockItem
from app.domain.services.inventory_service import InventoryService
from app.application.dto.scan_result_dto import ScanResultDTO

logger = logging.getLogger(__name__)


class UpdateInventoryFromScan:

    def __init__(
        self,
        identify: IdentifyProductFromImage,
        count: CountItemsInFrame,
        preprocessor: ImagePreprocessor,
        inventory_repo: InventoryRepository,
        scan_log_repo: ScanLogRepository,
    ) -> None:
        self._identify       = identify
        self._count          = count
        self._pre            = preprocessor
        self._inventory_repo = inventory_repo
        self._scan_log_repo  = scan_log_repo
        self._inv_service    = InventoryService()

    def execute(
        self,
        raw_image_bytes: bytes,
        location_id: int,
        hint: str = "",
        override_confidence: bool = False,
    ) -> ScanResultDTO:
        pre = self._pre.process(raw_image_bytes)

        result: ScanResultDTO = self._identify.execute(
            raw_image_bytes,
            hint=hint,
            require_min_confidence=not override_confidence,
        )

        scanned_count = 1
        if result.matched:
            count_result = self._count.execute(pre)
            sku = result.product.sku
            scanned_count = count_result.counts.get(sku, 1)

            existing = self._inventory_repo.get_by_product_and_location(
                result.product.id, location_id
            )
            updated = self._inv_service.merge_scan(
                existing, result.product.id, location_id, scanned_count
            )
            self._inventory_repo.upsert(updated)
            logger.info(
                "Inventory updated: sku=%s location=%s qty=%s",
                sku, location_id, scanned_count,
            )

        self._scan_log_repo.save(
            product_id=result.product.id if result.matched else None,
            location_id=location_id,
            scanned_count=scanned_count,
            recognized_sku=result.product.sku if result.matched else None,
            confidence=result.confidence,
            image_hash=result.image_hash,
            barcode_detected=result.barcode_detected,
        )

        return result