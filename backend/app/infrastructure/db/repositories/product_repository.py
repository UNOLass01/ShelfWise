from sqlalchemy.orm import Session
from app.infrastructure.db.models import ProductModel
from app.domain.entities.product import Product

class ProductRepository:
    def __init__(self, db: Session):
        self.db = db

    def _to_entity(self, model: ProductModel) -> Product:
        """ORM model → domain entity (infrastructure → domain)"""
        return Product(
            id=model.id,
            sku=model.sku,
            name=model.name,
            category=model.category,
            description=model.description or "",
            created_at=model.created_at,
        )

    def _to_model(self, entity: Product) -> ProductModel:
        """Domain entity → ORM model (domain → infrastructure)"""
        return ProductModel(
            sku=entity.sku,
            name=entity.name,
            category=entity.category,
            description=entity.description,
        )

    def get_by_id(self, product_id: int) -> Product | None:
        model = self.db.query(ProductModel).filter_by(id=product_id).first()
        return self._to_entity(model) if model else None

    def get_by_sku(self, sku: str) -> Product | None:
        model = self.db.query(ProductModel).filter_by(sku=sku).first()
        return self._to_entity(model) if model else None

    def list_all(self) -> list[Product]:
        return [self._to_entity(m) for m in self.db.query(ProductModel).all()]

    def save(self, product: Product) -> Product:
        if product.id is None:
            model = self._to_model(product)
            self.db.add(model)
            self.db.commit()
            self.db.refresh(model)
            return self._to_entity(model)
        else:
            model = self.db.query(ProductModel).filter_by(id=product.id).first()
            model.name = product.name
            model.category = product.category
            model.description = product.description
            self.db.commit()
            return self._to_entity(model)

    def delete(self, product_id: int) -> bool:
        model = self.db.query(ProductModel).filter_by(id=product_id).first()
        if not model:
            return False
        self.db.delete(model)
        self.db.commit()
        return True