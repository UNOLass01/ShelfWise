from __future__ import annotations
from datetime import datetime
from sqlalchemy.orm import Session
from app.infrastructure.db.models import ScanLogModel


class ScanLogRepository:

    def __init__(self, db: Session) -> None:
        self.db = db

    def save(
        self,
        product_id: int | None,
        location_id: int,
        scanned_count: int,
        recognized_sku: str | None,
        confidence: str,
        image_hash: str,
        barcode_detected: bool = False,
    ) -> ScanLogModel:
        log = ScanLogModel(
            product_id=product_id,
            location_id=location_id,
            scanned_count=scanned_count,
            recognized_sku=recognized_sku,
            confidence=confidence,
            image_hash=image_hash,
            barcode_detected=barcode_detected,
            created_at=datetime.utcnow(),
        )
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log

    def list_recent(self, limit: int = 50) -> list[ScanLogModel]:
        return (
            self.db.query(ScanLogModel)
            .order_by(ScanLogModel.created_at.desc())
            .limit(limit)
            .all()
        )