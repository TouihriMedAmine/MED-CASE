import json
import urllib.error
import urllib.request

from django.conf import settings

from intelligence.exceptions import AIUnavailable
from intelligence.prompts import SAFETY


class OllamaProvider:
    name = "ollama"

    def _post(self, path, payload):
        request = urllib.request.Request(
            settings.OLLAMA_BASE_URL.rstrip("/") + path,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=settings.AI_TIMEOUT_SECONDS) as response:
                return json.loads(response.read().decode())
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise AIUnavailable() from exc

    def tags(self):
        request = urllib.request.Request(settings.OLLAMA_BASE_URL.rstrip("/") + "/api/tags")
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return json.loads(response.read().decode())
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise AIUnavailable() from exc

    def generate(self, messages, *, operation="generate"):
        prepared = [{"role": "system", "content": SAFETY}]
        prepared.extend(messages)
        data = self._post("/api/chat", {
            "model": settings.OLLAMA_MODEL,
            "messages": prepared,
            "stream": False,
            "format": "json",
            "think": False,
            "options": {"temperature": settings.AI_TEMPERATURE},
        })
        message = (data.get("message") or {}).get("content") or ""
        if not message:
            raise AIUnavailable()
        return message

    def embed(self, text):
        try:
            data = self._post("/api/embed", {
                "model": settings.OLLAMA_EMBED_MODEL,
                "input": text,
            })
            vectors = data.get("embeddings") or []
            if vectors and isinstance(vectors[0], list):
                return vectors[0]
        except AIUnavailable:
            data = {}
        legacy = self._post("/api/embeddings", {
            "model": settings.OLLAMA_EMBED_MODEL,
            "prompt": text,
        })
        vector = legacy.get("embedding") or []
        if not vector:
            raise AIUnavailable()
        return vector
