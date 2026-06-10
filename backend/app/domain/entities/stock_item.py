from dataclasses import dataclass
from datetime import datetime, timezone

@dataclass
class StockItem:
    id: int | None
    product_id: int
    location_id: int
    quantity: int
    last_updated: datetime = None

    def is_low_stock(self, threshold: int = 5) -> bool:
        return self.quantity <= threshold

    def adjust(self, delta: int) -> None:
        if self.quantity + delta < 0:
            raise ValueError("Stock cannot go below zero")
        self.quantity += delta
        self.last_updated = datetime.timezone.now(timezone.utc)