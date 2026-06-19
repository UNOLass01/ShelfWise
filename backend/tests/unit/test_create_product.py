import pytest
from sqlalchemy.orm import Session
from app.application.use_cases.create_product_from_scan import CreateProductFromScan
from app.infrastructure.db.repositories.product_repository import ProductRepository
from app.infrastructure.db.repositories.inventory_repository import InventoryRepository

def test_generates_sku_from_name_and_category(db_session: Session):
    uc = CreateProductFromScan(
        product_repo=ProductRepository(db_session),
        inventory_repo=InventoryRepository(db_session),
    )
    result = uc.execute(name="Harissa du Cap Bon", category="Food")
    assert result.is_new
    assert result.sku.startswith("FOOD-")
    assert "HARISSA" in result.sku

def test_custom_sku_is_used_when_provided(db_session: Session):
    uc = CreateProductFromScan(
        product_repo=ProductRepository(db_session),
        inventory_repo=InventoryRepository(db_session),
    )
    result = uc.execute(name="Test Product", category="Other", suggested_sku="CUSTOM-SKU-01")
    assert result.sku == "CUSTOM-SKU-01"

def test_duplicate_sku_returns_existing(db_session: Session):
    uc = CreateProductFromScan(
        product_repo=ProductRepository(db_session),
        inventory_repo=InventoryRepository(db_session),
    )
    r1 = uc.execute(name="Test", category="Other", suggested_sku="TEST-01")
    r2 = uc.execute(name="Test", category="Other", suggested_sku="TEST-01")
    assert r1.product.id == r2.product.id
    assert not r2.is_new

def test_product_is_persisted(db_session: Session):
    uc = CreateProductFromScan(
        product_repo=ProductRepository(db_session),
        inventory_repo=InventoryRepository(db_session),
    )
    result = uc.execute(name="New Item", category="Electronics")
    found = ProductRepository(db_session).get_by_sku(result.sku)
    assert found is not None
    assert found.name == "New Item"