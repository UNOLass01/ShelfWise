import pytest
from sqlalchemy.orm import Session
from app.infrastructure.db.repositories.product_repository import ProductRepository
from app.infrastructure.db.repositories.inventory_repository import InventoryRepository
from app.infrastructure.db.repositories.location_repository import LocationRepository  # noqa: F401
from app.domain.entities.product import Product
from app.domain.entities.location import Location
from app.domain.entities.stock_item import StockItem


# ── fixtures ───────────────────────────────────────────────────────────────

@pytest.fixture
def seeded(db_session: Session):
    """Creates one product and one location, returns their ids."""
    p_repo = ProductRepository(db_session)
    l_repo = LocationRepository(db_session)

    product = p_repo.save(Product(
        id=None, sku="BOLT-M8", name="M8 Bolt", category="Fasteners"
    ))
    location = l_repo.save(Location(
        id=None, code="A-01-A", aisle="A", shelf="01", bin="A"
    ))
    return {"product_id": product.id, "location_id": location.id}


# ── upsert: insert branch ──────────────────────────────────────────────────

def test_upsert_creates_new_stock_item(db_session: Session, seeded):
    repo = InventoryRepository(db_session)

    result = repo.upsert(StockItem(
        id=None,
        product_id=seeded["product_id"],
        location_id=seeded["location_id"],
        quantity=10,
    ))

    assert result.id is not None
    assert result.quantity == 10


# ── upsert: update branch ──────────────────────────────────────────────────

def test_upsert_updates_existing_stock_item(db_session: Session, seeded):
    repo = InventoryRepository(db_session)
    item = StockItem(
        id=None,
        product_id=seeded["product_id"],
        location_id=seeded["location_id"],
        quantity=10,
    )
    repo.upsert(item)

    # Upsert again with new quantity
    updated = repo.upsert(StockItem(
        id=None,
        product_id=seeded["product_id"],
        location_id=seeded["location_id"],
        quantity=25,
    ))

    assert updated.quantity == 25
    # Still only one record (no duplicate)
    all_items = repo.list_all()
    assert len(all_items) == 1


# ── list_by_product ────────────────────────────────────────────────────────

def test_list_by_product_returns_only_that_products_stock(
    db_session: Session, seeded
):
    p_repo = ProductRepository(db_session)
    l_repo = LocationRepository(db_session)
    i_repo = InventoryRepository(db_session)

    # Create a second product and location
    p2 = p_repo.save(Product(
        id=None, sku="PIPE-50MM", name="Pipe", category="Plumbing"
    ))
    l2 = l_repo.save(Location(
        id=None, code="B-02-A", aisle="B", shelf="02", bin="A"
    ))

    i_repo.upsert(StockItem(
        id=None,
        product_id=seeded["product_id"],
        location_id=seeded["location_id"],
        quantity=10,
    ))
    i_repo.upsert(StockItem(
        id=None,
        product_id=p2.id,
        location_id=l2.id,
        quantity=5,
    ))

    result = i_repo.list_by_product(seeded["product_id"])

    assert len(result) == 1
    assert result[0].quantity == 10


# ── domain entity check ────────────────────────────────────────────────────

def test_upsert_returns_domain_entity(db_session: Session, seeded):
    repo = InventoryRepository(db_session)

    result = repo.upsert(StockItem(
        id=None,
        product_id=seeded["product_id"],
        location_id=seeded["location_id"],
        quantity=3,
    ))

    assert isinstance(result, StockItem)