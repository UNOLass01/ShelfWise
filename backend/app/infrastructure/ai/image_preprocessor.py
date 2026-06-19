from __future__ import annotations
import hashlib
import io
import logging
from dataclasses import dataclass
from PIL import Image, ImageEnhance, ImageFilter

logger = logging.getLogger(__name__)

_MAX_DIM   = 1024
_SHARPEN   = 1.4
_CONTRAST  = 1.3
_BRIGHTNESS = 1.1


@dataclass
class PreprocessResult:
    image_bytes: bytes
    image_hash: str
    original_size: tuple[int, int]
    final_size: tuple[int, int]
    was_resized: bool


class ImagePreprocessor:

    def __init__(
        self,
        max_dim: int = _MAX_DIM,
        sharpen: float = _SHARPEN,
        contrast: float = _CONTRAST,
        brightness: float = _BRIGHTNESS,
    ) -> None:
        self.max_dim    = max_dim
        self.sharpen    = sharpen
        self.contrast   = contrast
        self.brightness = brightness

    def process(self, raw_bytes: bytes) -> PreprocessResult:
        img = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
        original_size = img.size

        img, was_resized = self._resize(img)
        img = self._enhance(img)

        out = io.BytesIO()
        img.save(out, format="JPEG", quality=90)
        processed = out.getvalue()

        image_hash = hashlib.md5(raw_bytes).hexdigest()
        logger.debug(
            "Preprocessed image %s: %s → %s resized=%s",
            image_hash[:8], original_size, img.size, was_resized,
        )
        return PreprocessResult(
            image_bytes=processed,
            image_hash=image_hash,
            original_size=original_size,
            final_size=img.size,
            was_resized=was_resized,
        )

    def _resize(self, img: Image.Image) -> tuple[Image.Image, bool]:
        w, h = img.size
        if max(w, h) <= self.max_dim:
            return img, False
        ratio = self.max_dim / max(w, h)
        new_size = (int(w * ratio), int(h * ratio))
        return img.resize(new_size, Image.LANCZOS), True

    def _enhance(self, img: Image.Image) -> Image.Image:
        img = ImageEnhance.Sharpness(img).enhance(self.sharpen)
        img = ImageEnhance.Contrast(img).enhance(self.contrast)
        img = ImageEnhance.Brightness(img).enhance(self.brightness)
        return img