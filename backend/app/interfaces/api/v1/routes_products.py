from fastapi import APIRouter

router = APIRouter(tags=["products"])

@router.get("/products")
def list_products():
    return [
        {"id": 1, "sku": "SKU-001", "name": "Test Product", "category": "General"},
    ]