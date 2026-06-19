from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.infrastructure.db.database import get_db
from app.infrastructure.db.repositories.inventory_repository import InventoryRepository
from app.infrastructure.db.repositories.product_repository import ProductRepository
from app.infrastructure.db.repositories.scan_log_repository import ScanLogRepository
from app.interfaces.schemas.inventory_schemas import InventoryItemOut, ScanLogOut

router = APIRouter(tags=["inventory"])


@router.get("/inventory", response_model=list[InventoryItemOut])
def get_inventory(
    location_code: str | None = Query(default=None),
    product_sku: str | None   = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, le=200),
    db: Session = Depends(get_db),
):
    inv_repo     = InventoryRepository(db)
    product_repo = ProductRepository(db)
    items        = inv_repo.list_all()

    if product_sku:
        product = product_repo.get_by_sku(product_sku)
        items = [i for i in items if product and i.product_id == product.id]

    results = []
    for item in items[skip: skip + limit]:
        product = product_repo.get_by_id(item.product_id)
        if product:
            results.append(InventoryItemOut(
                product_id=item.product_id,
                sku=product.sku,
                name=product.name,
                category=product.category,
                location_id=item.location_id,
                quantity=item.quantity,
                last_updated=str(item.last_updated),
            ))
    return results


@router.get("/inventory/logs", response_model=list[ScanLogOut])
def get_scan_logs(
    limit: int = Query(default=20, le=100),
    db: Session = Depends(get_db),
):
    logs = ScanLogRepository(db).list_recent(limit)
    return [
        ScanLogOut(
            id=log.id,
            recognized_sku=log.recognized_sku,
            confidence=log.confidence,
            scanned_count=log.scanned_count,
            barcode_detected=log.barcode_detected,
            image_hash=log.image_hash,
            created_at=str(log.created_at),
        )
        for log in logs
    ]