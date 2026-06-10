from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class Product:
    id: int | None
    sku: str
    name: str
    category: str
    description: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)

    def is_valid_sku(self) -> bool:
        return bool(self.sku) and self.sku.isupper() and "-" in self.sku

    def __str__(self) -> str:
        return f"{self.name} ({self.sku})"