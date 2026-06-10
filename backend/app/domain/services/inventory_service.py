from app.domain.entities.stock_item import StockItem

class InventoryService:
    def merge_scan(
        self,
        existing: StockItem | None,
        product_id: int,
        location_id: int,
        scanned_count: int,
    ) -> StockItem:
        """
        Given an optional existing stock item and a new scan count,
        return the updated StockItem. Pure logic, no I/O.
        """
        if existing is None:
            return StockItem(
                id=None,
                product_id=product_id,
                location_id=location_id,
                quantity=scanned_count,
            )
        existing.quantity = scanned_count  # scan = absolute count
        return existing