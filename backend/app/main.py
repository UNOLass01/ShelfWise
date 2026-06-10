from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.interfaces.api.v1 import routes_scans, routes_products

app = FastAPI(title="Warehouse AI API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_scans.router, prefix="/api/v1")
app.include_router(routes_products.router, prefix="/api/v1")

@app.get("/health")
def health():
    return {"status": "ok", "version": "0.1.0"}