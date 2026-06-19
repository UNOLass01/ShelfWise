from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session
from app.infrastructure.db.database import get_db
from app.infrastructure.db.repositories.product_repository import ProductRepository
from app.infrastructure.db.repositories.inventory_repository import InventoryRepository
from app.infrastructure.db.repositories.location_repository import LocationRepository
from app.infrastructure.db.repositories.scan_log_repository import ScanLogRepository
from app.application.use_cases.identify_product_from_image import IdentifyProductFromImage
from app.application.use_cases.count_items_in_frame import CountItemsInFrame
from app.application.use_cases.update_inventory_from_scan import UpdateInventoryFromScan
from app.interfaces.schemas.scan_schemas import ScanResponse, ProductOut
from app.domain.entities.location import Location
from app.infrastructure.config.settings import settings

router = APIRouter(tags=["scans"])
MAX_IMAGE_BYTES = 5 * 1024 * 1024


def _product_out(p) -> ProductOut | None:
    if p is None: return None
    return ProductOut(id=p.id, sku=p.sku, name=p.name, category=p.category)


@router.post("/scans", response_model=ScanResponse)
async def create_scan(
    request: Request,
    image: UploadFile = File(...),
    location_code: str = Form(...),
    hint: str = Form(default=""),
    override_confidence: bool = Form(default=False),
    db: Session = Depends(get_db),
):
    raw_bytes = await image.read()
    if not raw_bytes:
        raise HTTPException(status_code=422, detail="Empty image file")
    if len(raw_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds 5 MB limit")

    loc_repo = LocationRepository(db)
    location = loc_repo.get_by_code(location_code)
    if not location:
        parts = location_code.split("-", 2)
        location = loc_repo.save(Location(
            id=None,
            code=location_code,
            aisle=parts[0] if len(parts) > 0 else location_code,
            shelf=parts[1] if len(parts) > 1 else "00",
            bin=parts[2] if len(parts) > 2 else "00",
        ))

    identify = IdentifyProductFromImage(
        gemma=request.app.state.gemma,
        repo=ProductRepository(db),
        preprocessor=request.app.state.preprocessor,
        barcode_reader=request.app.state.barcode,
    )
    count = CountItemsInFrame(
        yolo=request.app.state.yolo,
        label_map_path=settings.yolo_label_map_path,
    )
    use_case = UpdateInventoryFromScan(
        identify=identify,
        count=count,
        preprocessor=request.app.state.preprocessor,
        inventory_repo=InventoryRepository(db),
        scan_log_repo=ScanLogRepository(db),
    )
    result = use_case.execute(
        raw_bytes,
        location_id=location.id,
        hint=hint,
        override_confidence=override_confidence,
    )

    return ScanResponse(
        matched=result.matched,
        confidence=result.confidence,
        barcode_detected=result.barcode_detected,
        product=_product_out(result.product),
        suggestions=[_product_out(p) for p in result.suggestions],
        raw_gemma_output=result.raw_gemma_output,
        image_hash=result.image_hash,
        summary=result.summary(),
        location_code=location_code,
    )