from pathlib import Path

from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    gemma_model_path: str = "./models/gemma-4-E2B-it"
    yolo_model_path: str = "./models/yolov8n.pt"
    debug: bool = False

    class Config:
        env_file = Path(__file__).resolve().parents[3] / ".env"

settings = Settings()