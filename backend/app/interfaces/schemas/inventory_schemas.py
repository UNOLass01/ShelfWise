from pydantic import BaseModel

class InventoryItemOut(BaseModel):
    product_id: int
    sku: str
    name: str
    category: str
    location_id: int
    quantity: int
    last_updated: str

class ScanLogOut(BaseModel):
    id: int
    recognized_sku: str | None
    confidence: str
    scanned_count: int
    barcode_detected: bool
    image_hash: str | None
    created_at: str