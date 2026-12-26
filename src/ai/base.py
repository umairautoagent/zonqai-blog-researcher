"""Base AI provider interface and safe JSON extraction utilities."""

from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from typing import Any


def extract_json_object(text: str) -> dict[str, Any] | None:
    """Safely extract the first JSON object from an LLM response."""
    if not text:
        return None
    cleaned = text.strip()
    # Strip markdown fences if present
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None


class BaseAIProvider(ABC):
    """Abstract base class for pluggable AI providers."""

    provider_id: str = "none"
    model: str = ""

    @property
    def is_available(self) -> bool:
        return False

    @abstractmethod
    def generate_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any] | None:
        """Invoke the model and return a parsed JSON dictionary, or None on fallback."""

    @abstractmethod
    def test_connection(self) -> tuple[bool, str]:
        """Verify provider connectivity without exposing secrets."""
