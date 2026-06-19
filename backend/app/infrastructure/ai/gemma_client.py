from __future__ import annotations
import re
import logging
from dataclasses import dataclass
from collections.abc import Mapping
from pathlib import Path
from litert_lm import Content, Contents, Engine, interfaces
from app.infrastructure.ai.image_preprocessor import PreprocessResult
from app.domain.exceptions import AIInferenceError

logger = logging.getLogger(__name__)

_UNKNOWN_SENTINELS = frozenset({"UNKNOWN", "N/A", "NONE", "-", "", "NULL", "NA"})
_UNKNOWN_PHRASE_RE = re.compile(
    r'not\s+(available|visible|found|shown|present|legible)|'
    r'^\(.*\)$|^unavailable$|^not\b',
    re.IGNORECASE,
)

_SKU_RE = re.compile(r'\b([A-Z][A-Z0-9]{1,}-[A-Z0-9]+)\b')
_NAME_RE = re.compile(
    r'(?:product is|this is an?|looks like an?|identified as|appears to be)\s+(.+?)(?:[.,]|$)',
    re.IGNORECASE,
)
_CONF_HIGH = re.compile(r'\b(certain|clearly|definitely|sure)\b', re.I)
_CONF_MED = re.compile(r'\b(probably|likely|think|believe|appears?|confident)\b', re.I)

_BASE_PROMPT = (
    "You are a warehouse inventory assistant. "
    "Look at this product image and complete the following exactly:\n"
    "PRODUCT: \n"
    "SKU: \n"
    "# If the SKU barcode or code is not visible, write only the word UNKNOWN\n"
    "CONFIDENCE: "
    "# write a percentage, e.g. 85%\n"
)

@dataclass
class GemmaResult:
    raw_text: str
    product_name: str | None = None
    sku: str | None = None
    confidence: str = "low"

    @property
    def has_sku(self) -> bool:
        return self.sku is not None

    @property
    def is_usable(self) -> bool:
        return self.product_name is not None or self.sku is not None


class GemmaClient:
    """
    Wrapper around LiteRT-LM Gemma 4 E2B-it for product classification.
    Instantiate once at application startup via GemmaClient.build().
    """

    def __init__(self, engine: Engine, conversation) -> None:
        self._engine = engine
        self._conversation = conversation

    @classmethod
    def build(cls, model_path: str) -> "GemmaClient":
        """Load the model from disk. Call once at startup — expensive."""
        resolved_path = cls._resolve_model_path(model_path)
        logger.info("Loading Gemma model from %s", resolved_path)
        engine = Engine(
            str(resolved_path),
            vision_backend=interfaces.Backend.CPU(),
        )
        conversation = engine.create_conversation()
        logger.info("Gemma model loaded")
        return cls(engine, conversation)

    def classify_image(
        self,
        image_bytes: bytes | PreprocessResult,
        hint: str = "",
    ) -> GemmaResult:
        raw_image_bytes = self._extract_image_bytes(image_bytes)
        if not raw_image_bytes:
            raise AIInferenceError("image_bytes is empty")

        prompt = self._build_prompt(hint)

        try:
            response = self._conversation.send_message(
                Contents.of(
                    Content.Text(prompt),
                    Content.ImageBytes(raw_image_bytes),
                ),
            )
        except Exception as exc:
            logger.exception("Gemma inference failed")
            raise AIInferenceError(f"Inference failed: {exc}") from exc

        raw = self._extract_text(response)
        logger.debug("Gemma raw output: %r", raw)
        return self._parse(raw)

    # ── private ─────────────────────────────────────────────────────────

    @staticmethod
    def _build_prompt(hint: str) -> str:
        if not hint:
            return _BASE_PROMPT
        return (
            "You are a warehouse inventory assistant. "
            f"Operator hint: {hint}\n"
            "Look at this product image and complete the following exactly:\n"
            "PRODUCT: \n"
            "SKU: \n"
            "# If the SKU barcode or code is not visible, write only the word UNKNOWN\n"
            "CONFIDENCE: "
            "# write a percentage, e.g. 85%\n"
        )

    @staticmethod
    def _extract_image_bytes(image_bytes: bytes | PreprocessResult) -> bytes:
        if isinstance(image_bytes, PreprocessResult):
            return image_bytes.image_bytes
        return image_bytes
    @staticmethod
    def _resolve_model_path(model_path: str) -> Path:
        path = Path(model_path)
        repo_root = Path(__file__).resolve().parents[4]

        search_paths = [path]
        if not path.is_absolute():
            search_paths.extend([
                Path.cwd() / path,
                repo_root / path,
            ])

        for candidate in search_paths:
            if candidate.is_file() and candidate.suffix == ".litertlm":
                return candidate
            if candidate.is_dir():
                candidates = sorted(candidate.glob("*.litertlm"))
                if candidates:
                    return candidates[0]

        if not path.is_absolute():
            fallback = repo_root / "models" / path.name
            if fallback.is_dir():
                candidates = sorted(fallback.glob("*.litertlm"))
                if candidates:
                    return candidates[0]
        raise FileNotFoundError(f"No LiteRT-LM model file found at {model_path}")

    @staticmethod
    def _extract_text(response) -> str:
        """Defensively unpack whatever the LiteRT-LM response looks like."""
        if isinstance(response, Mapping):
            content = response.get("content")
            if isinstance(content, str):
                return content.strip()
            if isinstance(content, list):
                parts = []
                for item in content:
                    if isinstance(item, Mapping):
                        text = item.get("text")
                        if isinstance(text, str):
                            parts.append(text)
                if parts:
                    return "\n".join(parts).strip()
        for attr in ("text", "content"):
            if hasattr(response, attr):
                val = getattr(response, attr)
                if isinstance(val, str):
                    return val.strip()
        try:
            return response.candidates[0].content.parts[0].text.strip()
        except (AttributeError, IndexError):
            pass
        return str(response).strip()

    @staticmethod
    def _parse_confidence(raw: str) -> str:
        val = raw.lower().strip().rstrip(".").split()[0] if raw.strip() else ""
        if val in ("high", "medium", "low"):
            return val
        numeric = val.rstrip("%")
        if numeric.isdigit():
            pct = int(numeric)
            if pct >= 75:
                return "high"
            if pct >= 40:
                return "medium"
            return "low"
        return "low"

    @staticmethod
    def _parse(text: str) -> GemmaResult:
        result = GemmaResult(raw_text=text)
        lines: dict[str, str] = {}
        for line in text.splitlines():
            if ":" in line:
                key, _, val = line.partition(":")
                lines[key.strip().upper()] = val.strip()

        if "PRODUCT" in lines and lines["PRODUCT"]:
            result.product_name = lines["PRODUCT"]

        if "SKU" in lines:
            raw_sku = lines["SKU"].strip()
            norm = raw_sku.upper().strip(".")
            is_sentinel = (
                norm in _UNKNOWN_SENTINELS
                or bool(_UNKNOWN_PHRASE_RE.search(raw_sku))
            )
            if not is_sentinel:
                result.sku = norm

        if "CONFIDENCE" in lines:
            result.confidence = GemmaClient._parse_confidence(lines["CONFIDENCE"])

        if result.product_name and result.has_sku:
            return result

        if not result.has_sku:
            m = _SKU_RE.search(text)
            if m:
                result.sku = m.group(1)

        if not result.product_name:
            m = _NAME_RE.search(text)
            if m:
                result.product_name = m.group(1).strip()

        if result.confidence == "low":
            if _CONF_HIGH.search(text):
                result.confidence = "high"
            elif _CONF_MED.search(text):
                result.confidence = "medium"

        if not result.has_sku:
            tokens = _SKU_RE.findall(text)
            if tokens:
                result.sku = tokens[0]

        return result