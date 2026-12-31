import hashlib
import json
import time

from typing import Any


class ResponseCache:

    def __init__(self, ttl_seconds: int = 300):

        self.ttl_seconds = ttl_seconds
        self.cache: dict[str, dict[str, Any]] = {}

    def _generate_key(
        self,
        model: str,
        messages: list[dict],
        tools: list[dict] | None = None,
        response_format: dict | None = None
    ) -> str:

        payload = {
            "model": model,
            "messages": messages,
            "tools": tools,
            "response_format": response_format
        }

        serialized = json.dumps(
            payload,
            sort_keys=True,
            default=str
        )

        return hashlib.sha256(
            serialized.encode()
        ).hexdigest()

    def get(
        self,
        model: str,
        messages: list[dict],
        tools: list[dict] | None = None,
        response_format: dict | None = None
    ) -> dict | None:

        key = self._generate_key(
            model,
            messages,
            tools,
            response_format
        )

        entry = self.cache.get(key)

        if entry is None:
            return None

        if time.monotonic() >= entry["expires_at"]:
            del self.cache[key]
            return None

        return entry["response"]

    def set(
        self,
        model: str,
        messages: list[dict],
        response: dict,
        tools: list[dict] | None = None,
        response_format: dict | None = None
    ):

        key = self._generate_key(
            model,
            messages,
            tools,
            response_format
        )

        self.cache[key] = {
            "response": response,
            "expires_at": time.monotonic() + self.ttl_seconds
        }

    def clear(self):
        self.cache.clear()