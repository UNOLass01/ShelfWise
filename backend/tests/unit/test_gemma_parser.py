import pytest
from app.infrastructure.ai.gemma_client import GemmaClient

parse = lambda text: GemmaClient.__new__(GemmaClient)._parse(text)


def test_layer1_structured_format():
    r = parse("PRODUCT: M8 Bolt\nSKU: BOLT-M8\nCONFIDENCE: high")
    assert r.product_name == "M8 Bolt"
    assert r.sku == "BOLT-M8"
    assert r.confidence == "high"

def test_layer1_rejects_unknown_sentinel():
    r = parse("PRODUCT: M8 Bolt\nSKU: UNKNOWN\nCONFIDENCE: medium")
    assert r.sku is None
    assert r.product_name == "M8 Bolt"
    assert r.confidence == "medium"

def test_layer1_rejects_empty_sku():
    r = parse("PRODUCT: Bolt\nSKU: \nCONFIDENCE: low")
    assert r.sku is None

def test_layer2_sku_from_free_text():
    r = parse("This looks like a bolt, probably SKU BOLT-M8, fairly certain.")
    assert r.sku == "BOLT-M8"

def test_layer2_name_from_narrative():
    r = parse("This appears to be a 50mm PVC pipe fitting.")
    assert r.product_name is not None
    assert "pipe" in r.product_name.lower()

def test_layer2_confidence_from_keywords():
    r = parse("I'm fairly confident this is a bolt.")
    assert r.confidence == "medium"

def test_layer3_fallback_sku_token():
    r = parse("Metal object. Code is PIPE-50MM somewhere on the label.")
    assert r.sku == "PIPE-50MM"

def test_empty_text_returns_empty_result():
    r = parse("")
    assert r.product_name is None
    assert r.sku is None
    assert r.confidence == "low"

def test_is_usable_false_when_both_none():
    r = parse("I cannot identify this object.")
    assert not r.is_usable