import os
import sys
from pathlib import Path

# Ensure imports work regardless of where the script is executed from.
BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


from app.infrastructure.ai.yolo_detector import YOLODetector

def main() -> None:
    detector = YOLODetector()
    with open("sicam.jpg", "rb") as f:
        result = detector.detect(f.read())
    print(result.count_by_label())
    # e.g. {'bottle': 4, 'box': 2}

if __name__ == "__main__":
    main()