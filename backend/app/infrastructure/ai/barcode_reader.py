from __future__ import annotations
import io
import logging
from dataclasses import dataclass
from PIL import Image

logger = logging.getLogger(__name__)

try:
    from pyzbar.pyzbar import decode as zbar_decode
    _PYZBAR_AVAILABLE = True
except ImportError:
    _PYZBAR_AVAILABLE = False
    logger.warning("pyzbar not installed — barcode reading disabled. Run: pip install pyzbar")


@dataclass
class BarcodeResult:
    found: bool
    raw_value: str | None = None
    sku: str | None = None
    barcode_type: str | None = None

    @property
    def is_usable(self) -> bool:
        return self.found and self.sku is not None


class BarcodeReader:

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled and _PYZBAR_AVAILABLE

    def read(self, image_bytes: bytes) -> BarcodeResult:
        if not self.enabled:
            return BarcodeResult(found=False)

        try:
            img = Image.open(io.BytesIO(image_bytes))
            codes = zbar_decode(img)
        except Exception as exc:
            logger.warning("Barcode decode error: %s", exc)
            return BarcodeResult(found=False)

        if not codes:
            return BarcodeResult(found=False)

        best = codes[0]
        raw = best.data.decode("utf-8", errors="ignore").strip()
        logger.info("Barcode found: type=%s value=%r", best.type, raw)

        return BarcodeResult(
            found=True,
            raw_value=raw,
            sku=self._normalise(raw),
            barcode_type=str(best.type),
        )

    @staticmethod
    def _normalise(raw: str) -> str:
        """
        Convert whatever the barcode contains into a SKU string.
        EAN-13 / UPC-A barcodes often need a mapping table —
        for now we uppercase and strip whitespace.
        Extend this when you know your product barcode format.
        """
        return raw.upper().strip()