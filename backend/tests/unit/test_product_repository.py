import pytest
from sqlalchemy.orm import Session
from app.infrastructure.db.repositories.product_repository import ProductRepository
from app.domain.entities.product import Product


# ── helpers ────────────────────────────────────────────────────────────────

def make_product(**overrides) -> Product:
    """Factory for test products — override only what you care about."""
    defaults = dict(
        id=None,
        sku="BOLT-M8",
        name="M8 Bolt",
        category="Fasteners",
        description="Standard M8 hex bolt",
    )
    return Product(**{**defaults, **overrides})


# ── save / create ──────────────────────────────────────────────────────────

def test_save_new_product_assigns_id(db_session: Session):
    # Arrange
    repo = ProductRepository(db_session)
    product = make_product()

    # Act
    saved = repo.save(product)

    # Assert
    assert saved.id is not None          # DB assigned an id
    assert saved.sku == "BOLT-M8"
    assert saved.name == "M8 Bolt"


def test_save_new_product_persists_to_db(db_session: Session):
    repo = ProductRepository(db_session)
    repo.save(make_product(sku="PIPE-50MM", name="50mm Pipe"))

    result = repo.get_by_sku("PIPE-50MM")

    assert result is not None
    assert result.name == "50mm Pipe"


# ── get_by_sku ─────────────────────────────────────────────────────────────

def test_get_by_sku_returns_correct_product(db_session: Session):
    repo = ProductRepository(db_session)
    repo.save(make_product(sku="BOLT-M8"))
    repo.save(make_product(sku="BOLT-M10", name="M10 Bolt"))

    result = repo.get_by_sku("BOLT-M10")

    assert result is not None
    assert result.name == "M10 Bolt"


def test_get_by_sku_returns_none_when_not_found(db_session: Session):
    repo = ProductRepository(db_session)

    result = repo.get_by_sku("NONEXISTENT-SKU")

    assert result is None


# ── get_by_id ──────────────────────────────────────────────────────────────

def test_get_by_id_returns_product(db_session: Session):
    repo = ProductRepository(db_session)
    saved = repo.save(make_product())

    result = repo.get_by_id(saved.id)

    assert result is not None
    assert result.sku == "BOLT-M8"


def test_get_by_id_returns_none_for_missing_id(db_session: Session):
    repo = ProductRepository(db_session)

    result = repo.get_by_id(9999)

    assert result is None


# ── list_all ───────────────────────────────────────────────────────────────

def test_list_all_returns_empty_list_on_fresh_db(db_session: Session):
    repo = ProductRepository(db_session)

    result = repo.list_all()

    assert result == []


def test_list_all_returns_all_saved_products(db_session: Session):
    repo = ProductRepository(db_session)
    repo.save(make_product(sku="BOLT-M8"))
    repo.save(make_product(sku="BOLT-M10", name="M10 Bolt"))
    repo.save(make_product(sku="PIPE-50MM", name="50mm Pipe"))

    result = repo.list_all()

    assert len(result) == 3
    skus = {p.sku for p in result}
    assert skus == {"BOLT-M8", "BOLT-M10", "PIPE-50MM"}


# ── update ─────────────────────────────────────────────────────────────────

def test_save_existing_product_updates_fields(db_session: Session):
    repo = ProductRepository(db_session)
    saved = repo.save(make_product(name="Old Name"))

    saved.name = "New Name"
    saved.description = "Updated description"
    updated = repo.save(saved)

    assert updated.name == "New Name"
    assert updated.description == "Updated description"
    # Still same record, not a duplicate
    assert len(repo.list_all()) == 1


# ── delete ─────────────────────────────────────────────────────────────────

def test_delete_removes_product(db_session: Session):
    repo = ProductRepository(db_session)
    saved = repo.save(make_product())

    deleted = repo.delete(saved.id)

    assert deleted is True
    assert repo.get_by_id(saved.id) is None


def test_delete_returns_false_for_missing_id(db_session: Session):
    repo = ProductRepository(db_session)

    result = repo.delete(9999)

    assert result is False


# ── domain integrity ───────────────────────────────────────────────────────

def test_saved_product_is_domain_entity_not_orm_model(db_session: Session):
    """The repository must return domain entities, not SQLAlchemy objects."""
    from app.domain.entities.product import Product as ProductEntity
    repo = ProductRepository(db_session)

    saved = repo.save(make_product())

    assert isinstance(saved, ProductEntity)


def test_duplicate_sku_raises_error(db_session: Session):
    """SKUs must be unique — saving two products with same SKU must fail."""
    from sqlalchemy.exc import IntegrityError
    repo = ProductRepository(db_session)
    repo.save(make_product(sku="BOLT-M8"))

    with pytest.raises(IntegrityError):
        repo.save(make_product(sku="BOLT-M8", name="Duplicate"))