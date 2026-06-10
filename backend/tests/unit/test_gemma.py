import os
import sys
from pathlib import Path

# Ensure imports work regardless of where the script is executed from.
BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.infrastructure.ai.gemma_client import GemmaClient


def main() -> None:
    client = GemmaClient(os.getenv("GEMMA_MODEL_PATH", "./models/gemma-4-E2B-it"))
    with open("sicam.jpg", "rb") as f:
        result = client.classify_image(f.read())
    print(result)


if __name__ == "__main__":
    main()