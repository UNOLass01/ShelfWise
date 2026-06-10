import sys, os
sys.path.insert(0, os.path.abspath("."))

from app.infrastructure.db.database import SessionLocal
from app.infrastructure.db.models import ProductModel, LocationModel, StockItemModel

def seed():
    db = SessionLocal()
    try:
        products = [
            ProductModel(sku="BOLT-M8", name="M8 Bolt", category="Fasteners"),
            ProductModel(sku="BOLT-M10", name="M10 Bolt", category="Fasteners"),
            ProductModel(sku="PIPE-50MM", name="50mm PVC Pipe", category="Plumbing"),
        ]
        locations = [
            LocationModel(code="A-01-A", aisle="A", shelf="01", bin="A"),
            LocationModel(code="A-01-B", aisle="A", shelf="01", bin="B"),
            LocationModel(code="B-03-C", aisle="B", shelf="03", bin="C"),
        ]
        db.add_all(products + locations)
        db.commit()

        stock = [
            StockItemModel(product_id=1, location_id=1, quantity=45),
            StockItemModel(product_id=2, location_id=2, quantity=30),
            StockItemModel(product_id=3, location_id=3, quantity=12),
        ]
        db.add_all(stock)
        db.commit()
        print("Seeded: 3 products, 3 locations, 3 stock items")
    finally:
        db.close()

if __name__ == "__main__":
    seed()  