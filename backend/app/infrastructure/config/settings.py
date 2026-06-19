from pathlib import Path

from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    gemma_model_path: str = "./models/gemma-4-E2B-it"
    yolo_model_path: str = "./models/yolov8n.pt"
    yolo_label_map_path: str = "app/infrastructure/adapters/yolo_label_map.json"
    debug: bool = False
    enable_barcode: bool    = True
    image_max_dim: int      = 1024
    image_sharpen: float    = 1.4
    image_contrast: float   = 1.3

    class Config:
        env_file = Path(__file__).resolve().parents[3] / ".env"

settings = Settings()