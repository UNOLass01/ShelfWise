from pydantic import BaseModel

class ProductOut(BaseModel):
    id: int
    sku: str
    name: str
    category: str

class CreateProductRequest(BaseModel):
    name: str
    category: str
    description: str | None = None
    location_id: int | None = None
    suggested_sku: str | None = None