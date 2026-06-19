import io
from PIL import Image
from app.infrastructure.ai.image_preprocessor import ImagePreprocessor

def make_jpeg(w=2000, h=1500) -> bytes:
    img = Image.new("RGB", (w, h), color=(120, 80, 60))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()

def test_large_image_is_resized():
    pre = ImagePreprocessor(max_dim=1024)
    result = pre.process(make_jpeg(2000, 1500))
    assert result.was_resized
    assert max(result.final_size) <= 1024

def test_small_image_not_resized():
    pre = ImagePreprocessor(max_dim=1024)
    result = pre.process(make_jpeg(400, 300))
    assert not result.was_resized

def test_hash_is_consistent():
    pre = ImagePreprocessor()
    raw = make_jpeg()
    r1 = pre.process(raw)
    r2 = pre.process(raw)
    assert r1.image_hash == r2.image_hash

def test_returns_bytes():
    pre = ImagePreprocessor()
    result = pre.process(make_jpeg())
    assert isinstance(result.image_bytes, bytes)
    assert len(result.image_bytes) > 0