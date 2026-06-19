from __future__ import annotations
import logging
from app.infrastructure.ai.gemma_client import GemmaClient, GemmaResult
from app.infrastructure.ai.image_preprocessor import ImagePreprocessor
from app.infrastructure.ai.barcode_reader import BarcodeReader
from app.infrastructure.db.repositories.product_repository import ProductRepository
from app.application.dto.scan_result_dto import ScanResultDTO
from app.domain.entities.product import Product
from app.domain.exceptions import LowConfidenceError

logger = logging.getLogger(__name__)

_CONFIDENCE_RANK = {"high": 3, "medium": 2, "low": 1}
_MIN_CONFIDENCE  = "medium"


class IdentifyProductFromImage:

    def __init__(
        self,
        gemma: GemmaClient,
        repo: ProductRepository,
        preprocessor: ImagePreprocessor,
        barcode_reader: BarcodeReader,
    ) -> None:
        self._gemma      = gemma
        self._repo       = repo
        self._pre        = preprocessor
        self._barcode    = barcode_reader

    def execute(
        self,
        raw_image_bytes: bytes,
        hint: str = "",
        require_min_confidence: bool = True,
    ) -> ScanResultDTO:

        pre = self._pre.process(raw_image_bytes)

        barcode = self._barcode.read(pre.image_bytes)
        if barcode.is_usable:
            product = self._repo.get_by_sku(barcode.sku)
            if product:
                logger.info("Barcode hit: %s → %s", barcode.sku, product.name)
                return ScanResultDTO.from_match(
                    product=product,
                    confidence="high",
                    raw=f"BARCODE: {barcode.raw_value}",
                    barcode_detected=True,
                    image_hash=pre.image_hash,
                )

        if self._gemma is None:
            return ScanResultDTO.from_no_match(
                confidence="low",
                raw="Gemma model unavailable",
                suggestions=self._repo.list_all()[:5],
                image_hash=pre.image_hash,
            )

        gemma_result: GemmaResult = self._gemma.classify_image(pre, hint=hint)
        logger.info(
            "Gemma result — sku=%r name=%r confidence=%s hash=%s",
            gemma_result.sku, gemma_result.product_name,
            gemma_result.confidence, pre.image_hash[:8],
        )

        if not gemma_result.is_usable:
            return ScanResultDTO.from_no_match(
                confidence=gemma_result.confidence,
                raw=gemma_result.raw_text,
                suggestions=self._repo.list_all()[:5],
                image_hash=pre.image_hash,
            )

        if require_min_confidence:
            rank    = _CONFIDENCE_RANK.get(gemma_result.confidence, 0)
            min_rank = _CONFIDENCE_RANK[_MIN_CONFIDENCE]
            if rank < min_rank and not gemma_result.has_sku:
                raise LowConfidenceError(gemma_result)

        product = self._match(gemma_result)

        if product:
            return ScanResultDTO.from_match(
                product=product,
                confidence=gemma_result.confidence,
                raw=gemma_result.raw_text,
                barcode_detected=False,
                image_hash=pre.image_hash,
            )

        return ScanResultDTO.from_no_match(
            confidence=gemma_result.confidence,
            raw=gemma_result.raw_text,
            suggestions=self._rank_suggestions(gemma_result),
            image_hash=pre.image_hash,
        )

    def _match(self, result: GemmaResult) -> Product | None:
        if result.has_sku:
            product = self._repo.get_by_sku(result.sku)
            if product:
                return product

        if result.product_name:
            candidates = self._repo.search_by_name(result.product_name, limit=1)
            if candidates:
                return candidates[0]

        if result.product_name:
            return self._fuzzy_match(result.product_name)

        return None

    def _fuzzy_match(self, name: str) -> Product | None:
        query_words = set(name.lower().split())
        best: tuple[int, Product | None] = (0, None)
        for product in self._repo.list_all():
            overlap = len(query_words & set(product.name.lower().split()))
            if overlap > best[0]:
                best = (overlap, product)
        score, product = best
        return product if score >= 1 else None

    def _rank_suggestions(self, result: GemmaResult) -> list[Product]:
        all_products = self._repo.list_all()
        if not result.product_name:
            return all_products[:5]
        query_words = set(result.product_name.lower().split())
        scored = sorted(
            all_products,
            key=lambda p: len(query_words & set(p.name.lower().split())),
            reverse=True,
        )
        return scored[:5]