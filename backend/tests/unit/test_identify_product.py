import pytest
from unittest.mock import MagicMock
from app.application.use_cases.identify_product_from_image import IdentifyProductFromImage
from app.infrastructure.ai.gemma_client import GemmaResult
from app.domain.entities.product import Product
from app.domain.exceptions import LowConfidenceError

BOLT = Product(id=1, sku="BOLT-M8",   name="M8 Bolt",       category="Fasteners")
PIPE = Product(id=2, sku="PIPE-50MM", name="50mm PVC Pipe",  category="Plumbing")
NUT  = Product(id=3, sku="NUT-M8",   name="M8 Nut",         category="Fasteners")
ALL  = [BOLT, PIPE, NUT]


def gemma(sku=None, name=None, confidence="high"):
    m = MagicMock()
    m.classify_image.return_value = GemmaResult(
        raw_text=f"PRODUCT: {name}\nSKU: {sku or 'UNKNOWN'}\nCONFIDENCE: {confidence}",
        product_name=name, sku=sku, confidence=confidence,
    )
    return m

def repo(products=ALL):
    m = MagicMock()
    m.get_by_sku.side_effect = lambda s: next((p for p in products if p.sku == s), None)
    m.list_all.return_value = products
    return m

def uc(g, r):
    return IdentifyProductFromImage(gemma=g, repo=r)


def test_exact_sku_match():
    result = uc(gemma(sku="BOLT-M8", name="M8 Bolt"), repo()).execute(b"img")
    assert result.matched
    assert result.product.sku == "BOLT-M8"
    assert result.suggestions == ()

def test_fuzzy_name_match_when_no_sku():
    result = uc(gemma(sku=None, name="50mm PVC pipe"), repo()).execute(b"img")
    assert result.matched
    assert result.product.sku == "PIPE-50MM"

def test_no_match_returns_suggestions():
    result = uc(gemma(sku=None, name="mystery object", confidence="low"), repo()).execute(
        b"img", require_min_confidence=False
    )
    assert not result.matched
    assert len(result.suggestions) > 0

def test_low_confidence_no_sku_raises():
    with pytest.raises(LowConfidenceError):
        uc(gemma(sku=None, name="vague thing", confidence="low"), repo()).execute(
            b"img", require_min_confidence=True
        )

def test_low_confidence_with_sku_does_not_raise():
    result = uc(gemma(sku="BOLT-M8", confidence="low"), repo()).execute(
        b"img", require_min_confidence=True
    )
    assert result.matched

def test_result_is_frozen():
    result = uc(gemma(sku="BOLT-M8"), repo()).execute(b"img")
    with pytest.raises((AttributeError, TypeError)):
        result.matched = False  # frozen dataclass

def test_summary_matched():
    result = uc(gemma(sku="BOLT-M8", name="M8 Bolt"), repo()).execute(b"img")
    assert "Matched" in result.summary()

def test_summary_no_match():
    result = uc(gemma(sku=None, name="unknown", confidence="low"), repo()).execute(
        b"img", require_min_confidence=False
    )
    assert "No match" in result.summary()