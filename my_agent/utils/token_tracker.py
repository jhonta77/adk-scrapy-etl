from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Callable, Dict, List, Optional

from google.adk.agents.callback_context import CallbackContext
from google.adk.models.llm_response import LlmResponse


def _extract_value(source: object, *candidates: str) -> int:
    """Devuelve el primer atributo disponible en `source` entre `candidates`."""
    for name in candidates:
        value = None
        if hasattr(source, name):
            value = getattr(source, name)
        elif isinstance(source, dict):
            value = source.get(name)
        if value is not None:
            try:
                return int(value)
            except (TypeError, ValueError):
                continue
    return 0


@dataclass
class TokenUsageEntry:
    """Registro individual de uso de tokens."""

    timestamp: str
    agent_name: str
    prompt_tokens: int
    response_tokens: int
    total_tokens: int
    model: Optional[str] = None
    invocation_id: Optional[str] = None


@dataclass
class TokenPricing:
    """Costo estimado por 1K tokens (prompt y respuesta)."""

    prompt_per_1k: float = 0.0
    response_per_1k: float = 0.0


@dataclass
class TokenTracker:
    """Acumula metricas de tokens por interaccion."""

    pricing: TokenPricing = field(default_factory=TokenPricing)
    entries: List[TokenUsageEntry] = field(default_factory=list)

    def log_usage(
        self,
        *,
        ctx: CallbackContext,
        response: LlmResponse,
        model: Optional[str] = None,
    ) -> None:
        """Registra las metricas reportadas por el LLM."""
        usage = response.usage_metadata
        if usage is None:
            return

        prompt_tokens = _extract_value(
            usage, "prompt_token_count", "prompt_tokens", "input_token_count"
        )
        response_tokens = _extract_value(
            usage,
            "response_token_count",
            "candidates_token_count",
            "output_token_count",
        )
        total_tokens = _extract_value(usage, "total_token_count")
        if total_tokens == 0:
            total_tokens = prompt_tokens + response_tokens

        entry = TokenUsageEntry(
            timestamp=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            agent_name=ctx.agent_name,
            prompt_tokens=prompt_tokens,
            response_tokens=response_tokens,
            total_tokens=total_tokens,
            model=model,
            invocation_id=ctx.invocation_id,
        )
        self.entries.append(entry)

    def reset(self) -> None:
        """Limpia el historico almacenado."""
        self.entries.clear()

    def update_pricing(
        self, prompt_per_1k: Optional[float] = None, response_per_1k: Optional[float] = None
    ) -> None:
        """Actualiza el costo aproximado por 1K tokens para prompt y respuestas."""
        if prompt_per_1k is not None:
            self.pricing.prompt_per_1k = float(prompt_per_1k)
        if response_per_1k is not None:
            self.pricing.response_per_1k = float(response_per_1k)

    def _estimate_cost(
        self, prompt_tokens: int, response_tokens: int
    ) -> float:
        prompt_cost = (prompt_tokens / 1000) * self.pricing.prompt_per_1k
        response_cost = (response_tokens / 1000) * self.pricing.response_per_1k
        return round(prompt_cost + response_cost, 6)

    def summary(self) -> Dict[str, object]:
        """Devuelve metricas acumuladas y el detalle por interaccion."""
        total_prompt = sum(entry.prompt_tokens for entry in self.entries)
        total_response = sum(entry.response_tokens for entry in self.entries)
        total_tokens = sum(entry.total_tokens for entry in self.entries)

        return {
            "interacciones": len(self.entries),
            "total_prompt_tokens": total_prompt,
            "total_response_tokens": total_response,
            "total_tokens": total_tokens,
            "costo_estimado": self._estimate_cost(total_prompt, total_response),
            "pricing_actual": asdict(self.pricing),
            "detalle": [asdict(entry) for entry in self.entries],
        }


token_tracker = TokenTracker()


def make_after_model_callback(model_name: str) -> Callable[..., Optional[LlmResponse]]:
    """Crea un callback compatible con distintas firmas de LlmAgent."""

    def _callback(*args, **kwargs) -> Optional[LlmResponse]:
        ctx = kwargs.get("callback_context") or kwargs.get("ctx")
        response = kwargs.get("response")

        if ctx is None and args:
            ctx = args[0]
        if response is None and len(args) >= 2:
            response = args[1]

        if isinstance(ctx, CallbackContext) and isinstance(response, LlmResponse):
            token_tracker.log_usage(ctx=ctx, response=response, model=model_name)

        return None

    return _callback


def get_token_usage_summary() -> Dict[str, object]:
    """Expone las metricas actuales en formato serializable."""
    return token_tracker.summary()


def reset_token_usage() -> Dict[str, str]:
    """Reinicia el acumulador de metricas."""
    token_tracker.reset()
    return {"status": "reset"}


def configure_token_pricing(prompt_per_1k: float, response_per_1k: float) -> Dict[str, object]:
    """Permite ajustar los costos estimados por 1K tokens."""
    token_tracker.update_pricing(prompt_per_1k, response_per_1k)
    return {
        "status": "ok",
        "pricing": asdict(token_tracker.pricing),
    }
