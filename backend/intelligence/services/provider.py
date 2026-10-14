import json
import time

from django.conf import settings
from pydantic import BaseModel, ValidationError

from intelligence.exceptions import AIUnavailable
from intelligence.models import AIInteraction
from intelligence.prompts import PROMPT_VERSIONS

from .mock import MockProvider
from .ollama import OllamaProvider


def get_provider():
    if not settings.AI_ENABLED and not settings.AI_MOCK_MODE:
        return DisabledProvider()
    if settings.AI_MOCK_MODE:
        return MockProvider()
    return OllamaProvider()


class DisabledProvider:
    name = "disabled"

    def generate(self, messages, *, operation="generate"):
        raise AIUnavailable()

    def embed(self, text):
        raise AIUnavailable()

    def generate_structured(self, schema, messages, *, operation="structured", user=None, attempt=None):
        raise AIUnavailable()


def log_interaction(*, operation, success, validation_status, latency_ms, error="", user=None, attempt=None, model=""):
    version = PROMPT_VERSIONS.get(operation, operation)
    AIInteraction.objects.create(
        provider="mock" if settings.AI_MOCK_MODE else "ollama",
        model=model or settings.OLLAMA_MODEL,
        operation=operation,
        prompt_version=version,
        user=user,
        attempt=attempt,
        latency_ms=latency_ms,
        success=success,
        validation_status=validation_status,
        error=(error or "")[:240],
    )


def parse_json(raw):
    text = (raw or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        text = text[start:end + 1]
    return json.loads(text)


def generate_structured(schema: type[BaseModel], messages, *, operation, user=None, attempt=None):
    """Valide la réponse. Un seul nouvel essai, puis secours explicite."""
    provider = get_provider()
    started = time.perf_counter()
    last_error = ""
    for attempt_no in range(2):
        try:
            raw = provider.generate(messages, operation=operation)
            payload = parse_json(raw)
            result = schema.model_validate(payload)
        except (AIUnavailable, json.JSONDecodeError, ValidationError, TypeError, ValueError) as exc:
            last_error = str(exc)
            if isinstance(exc, AIUnavailable):
                log_interaction(
                    operation=operation, success=False, validation_status="failed",
                    latency_ms=int((time.perf_counter() - started) * 1000),
                    error=last_error, user=user, attempt=attempt,
                )
                raise
            if attempt_no == 0:
                messages = list(messages) + [{
                    "role": "user",
                    "content": f"La réponse précédente n'est pas un JSON valide ({last_error}). Renvoie uniquement le JSON du schéma.",
                }]
                continue
            log_interaction(
                operation=operation, success=False, validation_status="failed",
                latency_ms=int((time.perf_counter() - started) * 1000),
                error=last_error, user=user, attempt=attempt,
            )
            raise AIUnavailable() from exc
        else:
            log_interaction(
                operation=operation, success=True,
                validation_status="retried" if attempt_no else "ok",
                latency_ms=int((time.perf_counter() - started) * 1000),
                user=user, attempt=attempt,
            )
            return result
    raise AIUnavailable(last_error)
