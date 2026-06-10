from dataclasses import dataclass, field
from datetime import datetime, timezone
 
 
# ─── Inputs ──────────────────────────────────────────────────────────────────
 
@dataclass(frozen=True)
class ScanRequest:
    """Everything the scan use-case needs to do its job."""
    image_bytes: bytes          # Raw image data from the upload
    location_id: int            # Warehouse location being scanned
    operator_hint: str = ""     # Optional free-text hint from the operator
 
 
# ─── Use-case outputs ────────────────────────────────────────────────────────
 
@dataclass
class IdentificationResult:
    """Output of identify_product_from_image."""
    product_id: int
    sku: str
    product_name: str
    confidence: str             # "high" | "medium" | "low"
    raw_model_output: str       # Full text from Gemma, for debugging
 
 
@dataclass
class CountResult:
    """Output of count_items_in_frame."""
    count: int
    label_counts: dict[str, int] = field(default_factory=dict)  # {"bottle": 3, …}
    matched_sku: str | None = None
 
 
@dataclass
class ScanResult:
    """
    Final output of update_inventory_from_scan.
    This is what the API route returns as JSON.
    """
    scan_log_id: int
    product_id: int
    sku: str
    product_name: str
    location_id: int
    location_code: str
    quantity_detected: int
    recognition_confidence: str
    inventory_updated: bool
    scanned_at: datetime = field(default_factory=datetime.now(timezone.utc))
 
    # Present only when recognition was ambiguous (suggestions for operator)
    suggestions: list[str] = field(default_factory=list)