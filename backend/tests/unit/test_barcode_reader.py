from unittest.mock import patch, MagicMock
from app.infrastructure.ai.barcode_reader import BarcodeReader

def test_disabled_reader_returns_not_found():
    reader = BarcodeReader(enabled=False)
    result = reader.read(b"fake")
    assert not result.found
    assert not result.is_usable

def test_no_barcode_returns_not_found():
    reader = BarcodeReader(enabled=True)
    with patch("app.infrastructure.ai.barcode_reader.zbar_decode", return_value=[]):
        with patch("app.infrastructure.ai.barcode_reader._PYZBAR_AVAILABLE", True):
            result = reader.read(b"fake-image")
    assert not result.found

def test_barcode_found_returns_sku():
    mock_code = MagicMock()
    mock_code.data = b"BOLT-M8"
    mock_code.type = "CODE128"
    reader = BarcodeReader(enabled=True)
    with patch("app.infrastructure.ai.barcode_reader._PYZBAR_AVAILABLE", True):
        with patch("app.infrastructure.ai.barcode_reader.zbar_decode", return_value=[mock_code]):
            result = reader.read(b"fake-image")
    assert result.found
    assert result.sku == "BOLT-M8"
    assert result.is_usable