from __future__ import annotations
import re
import logging
from dataclasses import dataclass
from app.infrastructure.db.repositories.product_repository import ProductRepository
from app.infrastructure.db.repositories.inventory_repository import InventoryRepository
from app.domain.entities.product import Product
from app.domain.entities.stock_item import StockItem

logger = logging.getLogger(__name__)


@dataclass
class CreateProductResult:
    product: Product
    sku: str
    is_new: bool


class CreateProductFromScan:
    """
    Called when a scan finds no match and the operator
    confirms the product name and category manually.
    Generates a unique SKU and creates the product in DB.
    """

    def __init__(
        self,
        product_repo: ProductRepository,
        inventory_repo: InventoryRepository,
    ) -> None:
        self._product_repo   = product_repo
        self._inventory_repo = inventory_repo

    def execute(
        self,
        name: str,
        category: str,
        description: str = "",
        location_id: int | None = None,
        suggested_sku: str | None = None,
    ) -> CreateProductResult:
        sku = suggested_sku or self._generate_sku(name, category)

        existing = self._product_repo.get_by_sku(sku)
        if existing:
            logger.info("SKU %s already exists — returning existing product", sku)
            return CreateProductResult(product=existing, sku=sku, is_new=False)

        product = self._product_repo.save(
            Product(
                id=None,
                sku=sku,
                name=name,
                category=category,
                description=description,
            )
        )
        logger.info("Created new product: %s (%s)", name, sku)

        if location_id is not None:
            self._inventory_repo.upsert(
                StockItem(
                    id=None,
                    product_id=product.id,
                    location_id=location_id,
                    quantity=0,
                )
            )

        return CreateProductResult(product=product, sku=sku, is_new=True)

    @staticmethod
    def _generate_sku(name: str, category: str) -> str:
        """
        Generates a SKU from category prefix + name words.
        Examples:
          "Harissa du Cap Bon", "Food"  → "FOOD-HARISSA-CAP"
          "M8 Hex Bolt",        "Fasteners" → "FAST-M8-HEX"
        """
        cat_prefix = re.sub(r'[^A-Z]', '', category.upper())[:4]
        words = re.findall(r'[A-Za-z0-9]+', name.upper())
        significant = [w for w in words if len(w) > 1][:3]
        return f"{cat_prefix}-{'-'.join(significant)}"