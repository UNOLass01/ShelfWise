from fastapi import APIRouter, UploadFile, File, Form

router = APIRouter(tags=["scans"])

@router.post("/scans")
async def create_scan(
    image: UploadFile = File(...),
    location_id: str = Form(...),
):
    # api test
    return {
        "product_name": "Test Product",
        "sku": "SKU-001",
        "count": 3,
        "location_id": location_id,
        "confidence": "high",
    }