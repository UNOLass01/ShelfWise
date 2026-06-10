import sys, os
sys.path.insert(0, os.path.abspath("."))

from app.infrastructure.db.database import SessionLocal
from app.infrastructure.db.repositories.product_repository import ProductRepository
from app.infrastructure.db.repositories.inventory_repository import InventoryRepository

db = SessionLocal()
pr = ProductRepository(db)
ir = InventoryRepository(db)

products = pr.list_all()
print(f"Products: {[str(p) for p in products]}")

stock = ir.list_all()
print(f"Stock items: {len(stock)} items")
print(f"First stock: qty={stock[0].quantity}")

db.close()