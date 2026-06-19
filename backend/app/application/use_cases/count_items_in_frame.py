from __future__ import annotations
import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from app.infrastructure.ai.yolo_detector import YOLODetector
from app.infrastructure.ai.image_preprocessor import PreprocessResult

logger = logging.getLogger(__name__)


@dataclass
class CountResult:
    counts: dict[str, int] = field(default_factory=dict)
    raw_labels: dict[str, int] = field(default_factory=dict)

    @property
    def total(self) -> int:
        return sum(self.counts.values())


class CountItemsInFrame:

    def __init__(self, yolo: YOLODetector, label_map_path: str) -> None:
        self._yolo = yolo
        self._label_map: dict[str, str] = self._load_map(label_map_path)

    @staticmethod
    def _load_map(path: str) -> dict[str, str]:
        p = Path(path)
        if not p.exists():
            logger.warning("Label map not found at %s — counts will use raw labels", path)
            return {}
        with p.open() as f:
            return {k.lower(): v for k, v in json.load(f).items()}

    def execute(self, pre: PreprocessResult, conf_threshold: float = 0.4) -> CountResult:
        if self._yolo is None:
            logger.warning("YOLO unavailable — returning empty count")
            return CountResult()
        detection = self._yolo.detect(pre.image_bytes, conf_threshold=conf_threshold)
        raw_labels = detection.count_by_label()

        counts: dict[str, int] = {}
        for label, count in raw_labels.items():
            sku = self._label_map.get(label.lower())
            if sku and sku != "UNKNOWN":
                counts[sku] = counts.get(sku, 0) + count
            else:
                logger.debug("No SKU mapping for YOLO label %r", label)

        logger.info("Count result: %s (raw: %s)", counts, raw_labels)
        return CountResult(counts=counts, raw_labels=raw_labels)