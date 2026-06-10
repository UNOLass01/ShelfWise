# ShelfWise Project Advancement

## 1. Purpose
ShelfWise is a warehouse inventory assistant for scanning products in context, identifying them from images, counting visible items, and updating inventory records through a FastAPI backend and a React frontend.

This document is a compact handoff for an LLM. It describes what is already implemented, what is only scaffolded, and where the next work should focus.

## 2. Current State

### Implemented
- FastAPI backend application entrypoint.
- API routes for products and scans.
- SQLAlchemy ORM models for products, locations, stock items, and scan logs.
- Repository layer for products, inventory, and locations.
- Alembic migration environment and a generated initial schema migration.
- Pydantic settings loader backed by backend/.env.
- React + Vite frontend with a basic scan UI.
- Frontend service functions for calling the backend API.
- Dockerized PostgreSQL workflow for local development.

### Partially Implemented or Stubbed
- Application use-case files are currently empty.
- Inventory API route file exists but is empty.
- API routes currently return test/static responses instead of wiring full business logic.
- Architecture, model notes, and OpenAPI spec docs are empty placeholders.

## 3. Backend Overview

### Entry Point
- File: backend/app/main.py
- Creates a FastAPI app named "Warehouse AI API".
- Enables CORS for http://localhost:5173.
- Mounts routes under /api/v1.
- Exposes a /health endpoint.

### API Routes
- Products route: backend/app/interfaces/api/v1/routes_products.py
  - GET /api/v1/products
  - Currently returns a static sample product list.
- Scans route: backend/app/interfaces/api/v1/routes_scans.py
  - POST /api/v1/scans
  - Accepts multipart image upload plus location_id form field.
  - Currently returns a static scan result payload.
- Inventory route: backend/app/interfaces/api/v1/routes_inventory.py
  - Present but empty.

### Domain Layer
- Product entity: backend/app/domain/entities/product.py
  - Fields: id, sku, name, category, description, created_at.
  - Has is_valid_sku() and __str__().
- Location entity: backend/app/domain/entities/location.py
  - Fields: id, code, aisle, shelf, bin, description.
  - Has full_label().
- StockItem entity: backend/app/domain/entities/stock_item.py
  - Present in the tree and used by repositories/tests.

### Application Use Cases
- backend/app/application/use_cases/count_items_in_frame.py
- backend/app/application/use_cases/identify_product_from_image.py
- backend/app/application/use_cases/update_inventory_from_scan.py

These files currently exist but are empty, so the real business flow is not yet implemented.

### Infrastructure Layer

#### Configuration
- backend/app/infrastructure/config/settings.py
- Uses Pydantic BaseSettings.
- Reads DATABASE_URL from backend/.env.
- Default model paths:
  - ./models/gemma-4-E2B-it
  - ./models/yolov8n.pt

#### Database
- backend/app/infrastructure/db/database.py
- Creates SQLAlchemy engine and SessionLocal.
- Exposes get_db() FastAPI dependency.

#### ORM Models
- backend/app/infrastructure/db/models.py
- Tables:
  - products
  - locations
  - stock_items
  - scan_logs
- Product and stock item timestamps use UTC datetime defaults.
- Stock items enforce a unique product_id/location_id pair.

#### Repositories
- backend/app/infrastructure/db/repositories/product_repository.py
- backend/app/infrastructure/db/repositories/inventory_repository.py
- backend/app/infrastructure/db/repositories/location_repository.py

Repository behavior pattern:
- ORM-to-domain mapping helpers.
- get_by_id / list_all style read methods.
- save or upsert for persistence.
- delete for removal where relevant.

### Migrations
- Alembic config: backend/alembic.ini
- Alembic env: backend/app/infrastructure/db/migrations/env.py
- Generated migration file:
  - backend/app/infrastructure/db/migrations/versions/c73d3f6f0815_initial_schema_products_locations_stock_.py

The migration setup currently reads DATABASE_URL from backend/.env and targets the SQLAlchemy metadata.

## 4. Frontend Overview

### Stack
- React 19
- Vite
- ESLint

### Main UI
- File: frontend/src/App.jsx
- Simple scanner screen.
- Lets the user choose an image file.
- Sends the file and a location id to the backend scan endpoint.
- Displays the JSON response.

### API Client
- File: frontend/src/services/api.js
- BASE URL: http://localhost:8000/api/v1
- Functions:
  - scanImage(imageFile, locationId)
  - getProducts()

## 5. Data Flow Today

Current scan flow is mostly a scaffold:
1. Frontend uploads an image and location_id.
2. POST /api/v1/scans returns a static sample response.
3. Repositories and ORM models are in place for real persistence.
4. Use-case files are still empty, so the AI/inventory logic is not yet connected.

## 6. Local Development Notes

### Database Setup
- PostgreSQL runs in Docker as container warehouse-db.
- The container is mapped to host port 5433 because 5432 is occupied by a local PostgreSQL service.
- Current backend/.env DATABASE_URL points to:
  - postgresql://warehouse:warehousepass@127.0.0.1:5433/warehouse_db

### Why 5433 Matters
- Docker and a local PostgreSQL service were both listening on 5432.
- Alembic was hitting the wrong service.
- Moving the app to 5433 keeps the Docker database isolated and reliable.

## 7. Useful Commands

### Backend
- Activate venv:
  - .\.venv\Scripts\Activate.ps1
- Run Alembic migration generation from backend:
  - alembic revision --autogenerate -m "message"
- Apply migrations:
  - alembic upgrade head

### Frontend
- From frontend:
  - npm install
  - npm run dev
  - npm run build

### Docker
- Start database container:
  - docker start warehouse-db
- Inspect running containers:
  - docker ps

## 8. Important Files

- backend/app/main.py
- backend/app/interfaces/api/v1/routes_products.py
- backend/app/interfaces/api/v1/routes_scans.py
- backend/app/interfaces/api/v1/routes_inventory.py
- backend/app/domain/entities/product.py
- backend/app/domain/entities/location.py
- backend/app/domain/entities/stock_item.py
- backend/app/infrastructure/db/models.py
- backend/app/infrastructure/db/database.py
- backend/app/infrastructure/db/repositories/product_repository.py
- backend/app/infrastructure/db/repositories/inventory_repository.py
- backend/app/infrastructure/db/repositories/location_repository.py
- backend/app/infrastructure/config/settings.py
- backend/app/infrastructure/db/migrations/env.py
- backend/app/infrastructure/db/migrations/versions/c73d3f6f0815_initial_schema_products_locations_stock_.py
- frontend/src/App.jsx
- frontend/src/services/api.js

## 9. Known Gaps

- Use-case implementations are missing.
- Inventory routes are not wired.
- Product and scan endpoints return placeholder data.
- No real auth or user management exists yet.
- No tests have been shown for the new location repository.
- Documentation files under docs/ are currently empty.

## 10. Best Next Steps

1. Implement the application use-cases for scan processing and inventory updates.
2. Replace static route responses with real repository-backed flows.
3. Add unit tests for LocationRepository and the scan/inventory use cases.
4. Flesh out the API spec and architecture docs.
5. Add a richer frontend that shows scan history, products, and inventory state.

## 11. LLM Guidance

When continuing this project, prioritize the current layered architecture:
- presentation: FastAPI routes and React UI
- application: use-case orchestration
- domain: entities and validation rules
- infrastructure: SQLAlchemy models, repositories, DB config

Do not flatten everything into the API routes. The missing use-case layer is the main next implementation target.