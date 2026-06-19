import io, pytest
from PIL import Image
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch
from app.main import app
from app.infrastructure.db.models import Base
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.infrastructure.db.database import get_db
from app.infrastructure.db.models import ProductModel, LocationModel

@pytest.fixture(scope="module")
def client():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)

    def override_db():
        db = Session()
        try:
            db.add(ProductModel(sku="BOLT-M8", name="M8 Bolt", category="Fasteners"))
            db.add(LocationModel(code="A-01-A", aisle="A", shelf="01", bin="A"))
            db.commit()
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db

    mock_gemma = MagicMock()
    mock_gemma.classify_image.return_value = MagicMock(
        product_name="M8 Bolt", sku="BOLT-M8",
        confidence="high", is_usable=True, has_sku=True, raw_text="PRODUCT: M8 Bolt\nSKU: BOLT-M8\nCONFIDENCE: high"
    )
    mock_yolo = MagicMock()
    mock_yolo.detect.return_value.count_by_label.return_value = {"bottle": 2}
    mock_barcode = MagicMock()
    mock_barcode.read.return_value = MagicMock(is_usable=False)

    app.state.gemma        = mock_gemma
    app.state.yolo         = mock_yolo
    app.state.barcode      = mock_barcode
    app.state.preprocessor = MagicMock()
    app.state.preprocessor.process.return_value = MagicMock(
        image_bytes=b"img", image_hash="testhash123",
        original_size=(640,480), final_size=(640,480), was_resized=False
    )
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()

def make_image_bytes() -> bytes:
    img = Image.new("RGB", (100, 100), color=(200, 100, 50))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()

def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_scan_returns_matched_product(client):
    r = client.post("/api/v1/scans", data={
        "location_code": "A-01-A", "hint": "", "override_confidence": False
    }, files={"image": ("test.jpg", make_image_bytes(), "image/jpeg")})
    assert r.status_code == 200
    body = r.json()
    assert body["matched"] is True
    assert body["product"]["sku"] == "BOLT-M8"

def test_scan_empty_image_returns_422(client):
    r = client.post("/api/v1/scans", data={"location_code": "A-01-A"},
        files={"image": ("empty.jpg", b"", "image/jpeg")})
    assert r.status_code == 422

def test_get_products(client):
    r = client.get("/api/v1/products")
    assert r.status_code == 200
    assert any(p["sku"] == "BOLT-M8" for p in r.json())

def test_get_inventory(client):
    r = client.get("/api/v1/inventory")
    assert r.status_code == 200
    assert isinstance(r.json(), list)