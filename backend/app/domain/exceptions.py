class WarehouseBaseError(Exception):
    """Root for all domain exceptions."""

class ProductNotFoundError(WarehouseBaseError):
    def __init__(self, identifier: str) -> None:
        self.identifier = identifier
        super().__init__(f"Product not found: {identifier!r}")

class LocationNotFoundError(WarehouseBaseError):
    def __init__(self, identifier: str) -> None:
        self.identifier = identifier
        super().__init__(f"Location not found: {identifier!r}")

class InsufficientStockError(WarehouseBaseError):
    def __init__(self, product_id: int, requested: int, available: int) -> None:
        self.product_id = product_id
        super().__init__(
            f"Insufficient stock for product {product_id}: "
            f"requested {requested}, available {available}"
        )

class AIInferenceError(WarehouseBaseError):
    """Raised when the Gemma model fails to produce a usable result."""

class LowConfidenceError(WarehouseBaseError):
    """Raised when AI confidence is too low to act automatically."""
    def __init__(self, result) -> None:
        self.result = result
        super().__init__(f"Confidence too low to auto-match: {result.confidence}")