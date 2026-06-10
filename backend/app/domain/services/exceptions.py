"""
ShelfWise — Domain Exceptions
"""



class ShelfWiseError(Exception):
    """Base class for all ShelfWise domain errors."""
    pass
 
 
# ─── Product / Recognition ───────────────────────────────────────────────────
 
class ProductNotFound(ShelfWiseError):
    """Raised when a product cannot be matched in the database."""
 
    def __init__(self, identifier: str):
        self.identifier = identifier
        super().__init__(f"Product not found: '{identifier}'")
 
 
class RecognitionFailed(ShelfWiseError):
    """Raised when Gemma cannot identify a product with sufficient confidence."""
 
    def __init__(self, reason: str = "Model returned low-confidence or unparseable output"):
        self.reason = reason
        super().__init__(f"Recognition failed: {reason}")
 
 
class AmbiguousRecognition(ShelfWiseError):
    """
    Raised when Gemma identifies a product but the SKU cannot be confirmed.
    Carries suggestions so the API can offer the operator a pick-list.
    """
 
    def __init__(self, product_name: str, suggestions: list[str]):
        self.product_name = product_name
        self.suggestions = suggestions
        super().__init__(
            f"Ambiguous recognition for '{product_name}'. "
            f"Suggestions: {suggestions}"
        )
 
 
# ─── Location ────────────────────────────────────────────────────────────────
 
class LocationNotFound(ShelfWiseError):
    """Raised when a warehouse location_id does not exist in the database."""
 
    def __init__(self, location_id: str | int):
        self.location_id = location_id
        super().__init__(f"Location not found: '{location_id}'")
 
 
# ─── Inventory ───────────────────────────────────────────────────────────────
 
class InvalidQuantity(ShelfWiseError):
    """Raised when a scan produces a negative or nonsensical quantity."""
 
    def __init__(self, quantity: int):
        self.quantity = quantity
        super().__init__(f"Invalid quantity from scan: {quantity}")
 
 
# ─── Infrastructure ──────────────────────────────────────────────────────────
 
class AIServiceUnavailable(ShelfWiseError):
    """Raised when the AI model cannot be reached or times out."""
 
    def __init__(self, service: str, detail: str = ""):
        self.service = service
        super().__init__(f"AI service '{service}' is unavailable. {detail}".strip())
 