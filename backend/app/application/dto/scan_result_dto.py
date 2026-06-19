from __future__ import annotations
from dataclasses import dataclass, field
from app.domain.entities.product import Product


@dataclass(frozen=True)
class ScanResultDTO:
    product: Product | None
    confidence: str
    raw_gemma_output: str
    image_hash: str
    barcode_detected: bool = False
    suggestions: tuple[Product, ...] = field(default_factory=tuple)

    @property
    def matched(self) -> bool:
        return self.product is not None

    def summary(self) -> str:
        method = "barcode" if self.barcode_detected else "AI"
        if self.matched:
            return f"Matched via {method}: {self.product} (confidence: {self.confidence})"
        n = len(self.suggestions)
        return f"No match. {n} suggestion{'s' if n != 1 else ''} available."

    @classmethod
    def from_match(
        cls,
        product: Product,
        confidence: str,
        raw: str,
        image_hash: str,
        barcode_detected: bool = False,
    ) -> "ScanResultDTO":
        return cls(
            product=product,
            confidence=confidence,
            raw_gemma_output=raw,
            image_hash=image_hash,
            barcode_detected=barcode_detected,
        )

    @classmethod
    def from_no_match(
        cls,
        confidence: str,
        raw: str,
        image_hash: str,
        suggestions: list[Product] | None = None,
    ) -> "ScanResultDTO":
        return cls(
            product=None,
            confidence=confidence,
            raw_gemma_output=raw,
            image_hash=image_hash,
            suggestions=tuple(suggestions or []),
        )