from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.infrastructure.db.database import get_db
from app.infrastructure.db.repositories.product_repository import ProductRepository
from app.infrastructure.db.repositories.inventory_repository import InventoryRepository
from app.application.use_cases.create_product_from_scan import CreateProductFromScan
from app.interfaces.schemas.product_schemas import ProductOut, CreateProductRequest

router = APIRouter(tags=["products"])


@router.get("/products", response_model=list[ProductOut])
def list_products(db: Session = Depends(get_db)):
    return [
        ProductOut(id=p.id, sku=p.sku, name=p.name, category=p.category)
        for p in ProductRepository(db).list_all()
    ]


@router.get("/products/{sku}", response_model=ProductOut)
def get_product(sku: str, db: Session = Depends(get_db)):
    product = ProductRepository(db).get_by_sku(sku.upper())
    if not product:
        raise HTTPException(status_code=404, detail=f"Product {sku!r} not found")
    return ProductOut(id=product.id, sku=product.sku,
                      name=product.name, category=product.category)


@router.post("/products", response_model=ProductOut, status_code=201)
def create_product(body: CreateProductRequest, db: Session = Depends(get_db)):
    use_case = CreateProductFromScan(
        product_repo=ProductRepository(db),
        inventory_repo=InventoryRepository(db),
    )
    result = use_case.execute(
        name=body.name,
        category=body.category,
        description=body.description or "",
        location_id=body.location_id,
        suggested_sku=body.suggested_sku,
    )
    p = result.product
    return ProductOut(id=p.id, sku=p.sku, name=p.name, category=p.category)