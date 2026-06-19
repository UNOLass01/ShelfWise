from dataclasses import dataclass, field
from pathlib import Path
from ultralytics import YOLO
import numpy as np

@dataclass
class DetectedItem:
    label: str
    confidence: float
    box: list[float]   # [x1, y1, x2, y2]

@dataclass
class DetectionResult:
    items: list[DetectedItem] = field(default_factory=list)

    def count_by_label(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for item in self.items:
            counts[item.label] = counts.get(item.label, 0) + 1
        return counts

class YOLODetector:
    def __init__(self, model_path: str = "./models/yolov8n.pt"):
        resolved_model_path = self._resolve_model_path(model_path)
        self.model = YOLO(str(resolved_model_path))

    def _resolve_model_path(self, model_path: str) -> Path:
        path = Path(model_path)
        repo_root = Path(__file__).resolve().parents[4]

        search_paths = [path]
        if not path.is_absolute():
            search_paths.extend([
                Path.cwd() / path,
                repo_root / path,
            ])

        for candidate in search_paths:
            if candidate.is_file():
                return candidate.resolve()
            if candidate.is_dir():
                default_file = candidate / "yolov8n.pt"
                if default_file.is_file():
                    return default_file.resolve()

        # Not found locally — return bare filename so Ultralytics auto-downloads it
        return Path(path.name)

    def detect(self, image_bytes: bytes, conf_threshold: float = 0.4) -> DetectionResult:
        import io
        from PIL import Image
        img = Image.open(io.BytesIO(image_bytes))
        results = self.model(img, conf=conf_threshold)
        items = []
        for r in results:
            for box in r.boxes:
                items.append(DetectedItem(
                    label=r.names[int(box.cls)],
                    confidence=float(box.conf),
                    box=box.xyxy[0].tolist(),
                ))
        return DetectionResult(items=items)