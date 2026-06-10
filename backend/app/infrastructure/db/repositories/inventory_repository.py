from sqlalchemy.orm import Session
from datetime import datetime
from app.infrastructure.db.models import StockItemModel
from app.domain.entities.stock_item import StockItem

class InventoryRepository:
    def __init__(self, db: Session):
        self.db = db

    def _to_entity(self, m: StockItemModel) -> StockItem:
        return StockItem(
            id=m.id,
            product_id=m.product_id,
            location_id=m.location_id,
            quantity=m.quantity,
            last_updated=m.last_updated,
        )

    def get_by_product_and_location(
        self, product_id: int, location_id: int
    ) -> StockItem | None:
        m = self.db.query(StockItemModel).filter_by(
            product_id=product_id, location_id=location_id
        ).first()
        return self._to_entity(m) if m else None

    def list_by_product(self, product_id: int) -> list[StockItem]:
        return [
            self._to_entity(m)
            for m in self.db.query(StockItemModel)
            .filter_by(product_id=product_id).all()
        ]

    def list_all(self) -> list[StockItem]:
        return [self._to_entity(m) for m in self.db.query(StockItemModel).all()]

    def upsert(self, item: StockItem) -> StockItem:
        """Insert or update a stock item by (product_id, location_id)."""
        existing = self.db.query(StockItemModel).filter_by(
            product_id=item.product_id,
            location_id=item.location_id,
        ).first()
        if existing:
            existing.quantity = item.quantity
            existing.last_updated = datetime.utcnow()
            self.db.commit()
            return self._to_entity(existing)
        else:
            model = StockItemModel(
                product_id=item.product_id,
                location_id=item.location_id,
                quantity=item.quantity,
            )
            self.db.add(model)
            self.db.commit()
            self.db.refresh(model)
            return self._to_entity(model)