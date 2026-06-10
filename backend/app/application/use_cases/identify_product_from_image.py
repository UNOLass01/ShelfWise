"""
ShelfWise — Use Case: Identify Product From Image
Calls Gemma 4 to extract a product name / SKU from an image,
then matches the result against the database.

Layering rules:
  - Receives image bytes + a ProductRepository (injected).
  - Returns an IdentificationResult DTO.
  - Raises only domain exceptions (ProductNotFound, RecognitionFailed, …).
  - Has zero knowledge of FastAPI, HTTP, or SQLAlchemy.
"""

import logging

from ..dto.scan_result_dto import IdentificationResult
from ...domain.services.exceptions import (
    AmbiguousRecognition,
    ProductNotFound,
    RecognitionFailed,
)
from app.infrastructure.ai.gemma_client import GemmaClient
from app.infrastructure.db.repositories.product_repository import ProductRepository

logger = logging.getLogger(__name__)

# How confident Gemma must be before we skip fuzzy-matching and trust the SKU.
_TRUSTED_CONFIDENCES = {"high"}


class IdentifyProductFromImage:
    """
    Identifies the product visible in a warehouse image.

    Workflow
    --------
    1. Send image bytes to Gemma 4 → get raw text + parsed SKU/name.
    2. If Gemma confidence is high AND an SKU was extracted → look up by SKU.
    3. Otherwise fall back to fuzzy name search across all products.
    4. If nothing matches → raise ProductNotFound or RecognitionFailed.
    """

    def __init__(
        self,
        gemma_client: GemmaClient,
        product_repo: ProductRepository,
    ) -> None:
        self._gemma = gemma_client
        self._products = product_repo

    # ─── Public API ──────────────────────────────────────────────────────────

    def execute(
        self,
        image_bytes: bytes,
        operator_hint: str = "",
    ) -> IdentificationResult:
        """
        Parameters
        ----------
        image_bytes : raw bytes of the uploaded image.
        operator_hint : optional free-text from the operator (e.g. "aisle A bolts").

        Returns
        -------
        IdentificationResult with product details and confidence level.

        Raises
        ------
        RecognitionFailed   — model could not parse a usable product name/SKU.
        ProductNotFound     — model identified something but it's not in the DB.
        AmbiguousRecognition — name matched multiple products; carries suggestions.
        AIServiceUnavailable — Gemma timed out or threw an unexpected error.
        """
        logger.info("identify_product_from_image: calling Gemma")
        gemma_result = self._gemma.classify_image(image_bytes, hint=operator_hint)

        if not gemma_result.product_name:
            raise RecognitionFailed(
                f"Gemma returned no product name. Raw output: {gemma_result.raw_text!r}"
            )

        logger.info(
            "Gemma result — product=%r  sku=%r  confidence=%s",
            gemma_result.product_name,
            gemma_result.sku,
            gemma_result.confidence,
        )

        # ── Path 1: high confidence + explicit SKU ────────────────────────
        if (
            gemma_result.confidence in _TRUSTED_CONFIDENCES
            and gemma_result.sku
            and gemma_result.sku.upper() != "UNKNOWN"
        ):
            product = self._products.get_by_sku(gemma_result.sku.upper())
            if product:
                logger.info("Matched by SKU: %s", product.sku)
                return IdentificationResult(
                    product_id=product.id,
                    sku=product.sku,
                    product_name=product.name,
                    confidence=gemma_result.confidence,
                    raw_model_output=gemma_result.raw_text,
                )

        # ── Path 2: fuzzy name search ─────────────────────────────────────
        matches = self._products.search_by_name(gemma_result.product_name)

        if not matches:
            raise ProductNotFound(gemma_result.product_name)

        if len(matches) > 1:
            suggestions = [p.sku for p in matches[:5]]
            raise AmbiguousRecognition(
                product_name=gemma_result.product_name,
                suggestions=suggestions,
            )

        product = matches[0]
        logger.info("Matched by name fuzzy search: %s", product.sku)
        return IdentificationResult(
            product_id=product.id,
            sku=product.sku,
            product_name=product.name,
            confidence=gemma_result.confidence,
            raw_model_output=gemma_result.raw_text,
        )