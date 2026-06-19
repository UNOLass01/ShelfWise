from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.infrastructure.ai.gemma_client import GemmaClient
from app.infrastructure.ai.yolo_detector import YOLODetector
from app.infrastructure.ai.image_preprocessor import ImagePreprocessor
from app.infrastructure.ai.barcode_reader import BarcodeReader
from app.infrastructure.config.settings import settings
from app.interfaces.api.v1 import routes_scans, routes_products, routes_inventory
from app.interfaces.api.exception_handlers import register_handlers


import logging as _logging
_log = _logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        app.state.gemma = GemmaClient.build(settings.gemma_model_path)
    except FileNotFoundError:
        _log.warning(
            "Gemma model not found at %s — AI classification disabled. "
            "Place a .litertlm file there to enable it.",
            settings.gemma_model_path,
        )
        app.state.gemma = None

    try:
        app.state.yolo = YOLODetector(settings.yolo_model_path)
    except Exception:
        _log.warning(
            "YOLO model could not be loaded from %s — item counting disabled.",
            settings.yolo_model_path,
            exc_info=True,
        )
        app.state.yolo = None

    app.state.preprocessor = ImagePreprocessor(
        max_dim=settings.image_max_dim,
        sharpen=settings.image_sharpen,
        contrast=settings.image_contrast,
    )
    app.state.barcode = BarcodeReader(enabled=settings.enable_barcode)
    yield


app = FastAPI(title="Warehouse AI API", version="0.4.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

register_handlers(app)
app.include_router(routes_scans.router,     prefix="/api/v1")
app.include_router(routes_products.router,  prefix="/api/v1")
app.include_router(routes_inventory.router, prefix="/api/v1")

@app.get("/health", tags=["meta"])
def health():
    return {
        "status": "ok",
        "version": app.version,
        "barcode_enabled": settings.enable_barcode,
    }