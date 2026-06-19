from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class ProductOut(BaseModel):
    id: int
    sku: str
    name: str
    category: str

class ScanResponse(BaseModel):
    matched: bool
    confidence: str
    barcode_detected: bool
    product: ProductOut | None = None
    suggestions: list[ProductOut] = []
    raw_gemma_output: str
    image_hash: str
    summary: str
    location_code: str


class ScanPreviewResponse(BaseModel):
	model_config = ConfigDict(from_attributes=True)

	matched: bool
	confidence: str
	product: ProductOut | None = None
	suggestions: list[ProductOut] = []
	raw_gemma_output: str
	summary: str
