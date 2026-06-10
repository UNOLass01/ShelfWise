"""
ShelfWise — Use Case: Count Items In Frame
Runs YOLOv8 detection on an image and maps detected class labels
to a known product SKU.
"""

import logging

from ..dto.scan_result_dto import CountResult
from ...domain.services.exceptions import RecognitionFailed
from app.infrastructure.ai.yolo_detector import YOLODetector

logger = logging.getLogger(__name__)

# Minimum YOLO confidence for a detection to be counted.
_MIN_CONFIDENCE = 0.40

# Mapping from YOLO generic class labels → your warehouse product SKU prefixes.
# Extend this as you add custom-trained models or more product categories.
# Format: yolo_label (lowercase) → sku_keyword (partial, used for DB search)
YOLO_LABEL_TO_SKU_HINT: dict[str, str] = {
    # ── defaults from yolov8n (80 COCO classes) ──
    "bottle":     "BOTTLE",
    "box":        "BOX",
    "cup":        "CUP",
    "book":       "BOOK",
    "scissors":   "SCISSORS",
    "backpack":   "BAG",
    "suitcase":   "CASE",
    "cell phone": "PHONE",
    # ── add your warehouse-specific mappings here ──
    # "bolt":     "BOLT",
    # "pipe":     "PIPE",
}


class CountItemsInFrame:
    """
    Counts the number of items in an image using YOLOv8.

    Workflow
    --------
    1. Run YOLO detection on the image.
    2. Filter results by confidence threshold.
    3. Find the dominant detected class (most frequent).
    4. Translate that class to a warehouse SKU hint via YOLO_LABEL_TO_SKU_HINT.
    5. Return a CountResult with the total count and per-label breakdown.
    """

    def __init__(self, yolo_detector: YOLODetector) -> None:
        self._yolo = yolo_detector

    # ─── Public API ──────────────────────────────────────────────────────────

    def execute(
        self,
        image_bytes: bytes,
        expected_sku: str | None = None,
    ) -> CountResult:
        """
        Parameters
        ----------
        image_bytes  : raw bytes of the uploaded image.
        expected_sku : if already known (from identification step), used to filter
                       YOLO labels to count only that product type.

        Returns
        -------
        CountResult with count, per-label dict, and optional matched_sku hint.

        Raises
        ------
        RecognitionFailed — YOLO detected nothing above the confidence threshold.
        """
        logger.info("count_items_in_frame: running YOLO detection")
        detection = self._yolo.detect(image_bytes, conf_threshold=_MIN_CONFIDENCE)

        if not detection.items:
            logger.warning("YOLO detected no items above confidence %.2f", _MIN_CONFIDENCE)
            # Return zero count rather than raising — a legitimate empty shelf is valid.
            return CountResult(count=0, label_counts={}, matched_sku=expected_sku)

        label_counts = detection.count_by_label()
        logger.info("YOLO label counts: %s", label_counts)

        # ── If we already know the SKU, try to find the matching YOLO label ──
        if expected_sku:
            sku_upper = expected_sku.upper()
            # Check if any label maps to this SKU
            for label, count in sorted(label_counts.items(), key=lambda x: -x[1]):
                hint = YOLO_LABEL_TO_SKU_HINT.get(label.lower(), "").upper()
                if hint and hint in sku_upper:
                    logger.info(
                        "Counting label '%s' (maps to %s) → %d items",
                        label, hint, count,
                    )
                    return CountResult(
                        count=count,
                        label_counts=label_counts,
                        matched_sku=expected_sku,
                    )

            # SKU known but no matching YOLO label found — count the dominant label
            dominant_label, dominant_count = max(label_counts.items(), key=lambda x: x[1])
            logger.info(
                "SKU '%s' not in label map — using dominant label '%s' count: %d",
                expected_sku, dominant_label, dominant_count,
            )
            return CountResult(
                count=dominant_count,
                label_counts=label_counts,
                matched_sku=expected_sku,
            )

        # ── No SKU hint: use the dominant detected class ──────────────────
        dominant_label, dominant_count = max(label_counts.items(), key=lambda x: x[1])
        sku_hint = YOLO_LABEL_TO_SKU_HINT.get(dominant_label.lower())

        logger.info(
            "Dominant label: '%s' → %d items (SKU hint: %s)",
            dominant_label, dominant_count, sku_hint,
        )

        return CountResult(
            count=dominant_count,
            label_counts=label_counts,
            matched_sku=sku_hint,
        )