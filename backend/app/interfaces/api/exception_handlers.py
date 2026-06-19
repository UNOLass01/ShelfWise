from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.domain.exceptions import (
    ProductNotFoundError,
    LocationNotFoundError,
    AIInferenceError,
    LowConfidenceError,
)


def register_handlers(app: FastAPI) -> None:

    @app.exception_handler(ProductNotFoundError)
    async def product_not_found(_: Request, exc: ProductNotFoundError):
        return JSONResponse(
            status_code=404,
            content={"error": "product_not_found", "detail": str(exc)},
        )

    @app.exception_handler(LocationNotFoundError)
    async def location_not_found(_: Request, exc: LocationNotFoundError):
        return JSONResponse(
            status_code=404,
            content={"error": "location_not_found", "detail": str(exc)},
        )

    @app.exception_handler(AIInferenceError)
    async def ai_error(_: Request, exc: AIInferenceError):
        return JSONResponse(
            status_code=503,
            content={"error": "ai_inference_failed", "detail": str(exc)},
        )

    @app.exception_handler(LowConfidenceError)
    async def low_confidence(_: Request, exc: LowConfidenceError):
        return JSONResponse(
            status_code=422,
            content={
                "error": "low_confidence",
                "detail": str(exc),
                "raw_output": exc.result.raw_text,
            },
        )