"""
ShelfWise — POST /api/v1/scans  (Week 3 — real implementation)
Replaces the stub from Week 1.

What changed:
  - Accepts multipart image upload + location_id form field (same contract).
  - Builds the use-case dependency graph and calls update_inventory_from_scan.
  - Translates domain exceptions → typed HTTP responses (no 500s leaking).
  - Returns a structured ScanResponse schema (validates output with Pydantic).
"""

import logging
from datetime import datetime
from functools import lru_cache

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.application.dto.scan_result_dto import ScanRequest
from app.application.use_cases.count_items_in_frame import CountItemsInFrame
from app.application.use_cases.identify_product_from_image import IdentifyProductFromImage
from app.application.use_cases.update_inventory_from_scan import UpdateInventoryFromScan
from app.domain.services.exceptions import (
    AIServiceUnavailable,
    AmbiguousRecognition,
    InvalidQuantity,
    LocationNotFound,
    ProductNotFound,
    RecognitionFailed,
)
from app.domain.services.inventory_service import InventoryService
from app.infrastructure.ai.gemma_client import GemmaClient
from app.infrastructure.ai.yolo_detector import YOLODetector
from app.infrastructure.config.settings import settings
from app.infrastructure.db.database import get_db
from app.infrastructure.db.repositories.inventory_repository import InventoryRepository
from app.infrastructure.db.repositories.location_repository import LocationRepository
from app.infrastructure.db.repositories.product_repository import ProductRepository

logger = logging.getLogger(__name__)
router = APIRouter(tags=["scans"])


# ─── Response schema ──────────────────────────────────────────────────────────

class ScanResponse(BaseModel):
    """JSON shape returned by POST /scans on success."""
    scan_log_id: int
    product_id: int
    sku: str
    product_name: str
    location_id: int
    location_code: str
    quantity_detected: int
    recognition_confidence: str
    inventory_updated: bool
    scanned_at: datetime
    suggestions: list[str] = []


class AmbiguousResponse(BaseModel):
    """Returned with HTTP 422 when recognition matched multiple products."""
    error: str = "ambiguous_recognition"
    product_name: str
    suggestions: list[str]


# ─── AI client singletons (loaded once at startup) ────────────────────────────
# Using lru_cache means the heavy model load happens exactly once per process.

@lru_cache(maxsize=1)
def _get_gemma() -> GemmaClient:
    logger.info("Loading Gemma model from: %s", settings.gemma_model_path)
    return GemmaClient(settings.gemma_model_path)


@lru_cache(maxsize=1)
def _get_yolo() -> YOLODetector:
    logger.info("Loading YOLO model from: %s", settings.yolo_model_path)
    return YOLODetector(settings.yolo_model_path)


# ─── Dependency builder ───────────────────────────────────────────────────────

def _build_scan_use_case(db: Session = Depends(get_db)) -> UpdateInventoryFromScan:
    """
    Assembles the full use-case dependency graph on each request.
    Repositories receive a fresh DB session; AI clients are shared singletons.
    """
    product_repo   = ProductRepository(db)
    inventory_repo = InventoryRepository(db)
    location_repo  = LocationRepository(db)
    inv_service    = InventoryService()

    identify = IdentifyProductFromImage(
        gemma_client=_get_gemma(),
        product_repo=product_repo,
    )
    count = CountItemsInFrame(yolo_detector=_get_yolo())

    return UpdateInventoryFromScan(
        identify_use_case=identify,
        count_use_case=count,
        inventory_repo=inventory_repo,
        location_repo=location_repo,
        inventory_service=inv_service,
    )


# ─── Route ───────────────────────────────────────────────────────────────────

@router.post(
    "/scans",
    response_model=ScanResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Scan a warehouse image",
    description=(
        "Upload a product/shelf image and a location ID. "
        "Returns the identified product, item count, and updated inventory record."
    ),
)
async def create_scan(
    image: UploadFile = File(..., description="Product or shelf image (JPEG/PNG)"),
    location_id: int  = Form(..., description="Numeric ID of the warehouse location"),
    hint: str         = Form("", description="Optional operator hint, e.g. 'aisle A bolts'"),
    use_case: UpdateInventoryFromScan = Depends(_build_scan_use_case),
) -> ScanResponse:
    # ── Validate file type ────────────────────────────────────────────────
    if image.content_type not in ("image/jpeg", "image/png", "image/webp"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported image type: {image.content_type}. Use JPEG or PNG.",
        )

    image_bytes = await image.read()
    if len(image_bytes) > 10 * 1024 * 1024:  # 10 MB guard
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image must be under 10 MB.",
        )

    request = ScanRequest(
        image_bytes=image_bytes,
        location_id=location_id,
        operator_hint=hint,
    )

    # ── Execute & translate domain exceptions → HTTP ──────────────────────
    try:
        result = use_case.execute(request)

    except LocationNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Location ID {exc.location_id} not found.",
        )

    except RecognitionFailed as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "recognition_failed", "reason": exc.reason},
        )

    except ProductNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "product_not_found",
                "identifier": exc.identifier,
                "suggestion": "Add the product to the database first.",
            },
        )

    except AmbiguousRecognition as exc:
        # HTTP 422 with suggestions so the frontend can show a pick-list.
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "error": "ambiguous_recognition",
                "product_name": exc.product_name,
                "suggestions": exc.suggestions,
            },
        )

    except InvalidQuantity as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid quantity returned from detection: {exc.quantity}",
        )

    except AIServiceUnavailable as exc:
        logger.error("AI service unavailable: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI service '{exc.service}' is currently unavailable. Try again shortly.",
        )

    return ScanResponse(
        scan_log_id=result.scan_log_id,
        product_id=result.product_id,
        sku=result.sku,
        product_name=result.product_name,
        location_id=result.location_id,
        location_code=result.location_code,
        quantity_detected=result.quantity_detected,
        recognition_confidence=result.recognition_confidence,
        inventory_updated=result.inventory_updated,
        scanned_at=result.scanned_at,
        suggestions=result.suggestions,
    )