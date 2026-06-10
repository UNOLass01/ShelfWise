from dataclasses import dataclass
import os
from pathlib import Path
from litert_lm import Backend, Content, Contents, Engine

@dataclass
class GemmaResult:
    raw_text: str
    product_name: str | None = None
    sku: str | None = None
    confidence: str = "low"

class GemmaClient:
    def __init__(self, model_path: str):
        resolved_model = self._resolve_model_path(model_path)
        text_backend = self._backend_from_name(os.getenv("GEMMA_BACKEND", "cpu"))
        vision_backend = self._backend_from_name(
            os.getenv("GEMMA_VISION_BACKEND", "gpu")
        )

        self.engine = Engine(
            model_path=resolved_model,
            backend=text_backend,
            vision_backend=vision_backend,
        )
        self.conversation = self.engine.create_conversation()

    def _resolve_model_path(self, model_path: str) -> str:
        path = Path(model_path)
        if path.is_file() and path.suffix == ".litertlm":
            return str(path)

        if path.is_dir():
            candidates = sorted(path.glob("*.litertlm"))
            if candidates:
                return str(candidates[0])

        raise FileNotFoundError(
            f"Could not find a .litertlm model file from path: {model_path}"
        )

    def _backend_from_name(self, name: str):
        normalized = name.strip().lower()
        if normalized == "cpu":
            return Backend.CPU()
        if normalized == "gpu":
            return Backend.GPU()
        if normalized == "npu":
            return Backend.NPU()
        raise ValueError(f"Unsupported backend: {name}")

    def classify_image(self, image_bytes: bytes, hint: str = "") -> GemmaResult:
        prompt = (
            "You are a warehouse inventory assistant. "
            "Look at this product image and respond ONLY with:\n"
            "PRODUCT: \n"
            "SKU: \n"
            "CONFIDENCE: high|medium|low\n"
        )
        if hint:
            prompt += f"Additional context: {hint}"

        response = self.conversation.send_message(
            Contents.of(
                Content.Text(prompt),
                Content.ImageBytes(image_bytes),
            )
        )
        return self._parse(self._extract_text(response))

    def _extract_text(self, response: dict) -> str:
        content = response.get("content", [])
        texts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                texts.append(item.get("text", ""))
        return "\n".join(part for part in texts if part)

    def _parse(self, text: str) -> GemmaResult:
        lines = {l.split(":")[0].strip(): l.split(":", 1)[-1].strip()
                 for l in text.splitlines() if ":" in l}
        return GemmaResult(
            raw_text=text,
            product_name=lines.get("PRODUCT"),
            sku=lines.get("SKU"),
            confidence=lines.get("CONFIDENCE", "low").lower(),
        )