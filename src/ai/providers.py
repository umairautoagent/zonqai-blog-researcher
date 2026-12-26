"""AI provider implementations: Gemini, OpenAI, OpenRouter, Ollama, and Non-AI fallback."""

from __future__ import annotations

from typing import Any

import httpx

from src.ai.base import BaseAIProvider, extract_json_object
from src.core.config import SettingsManager
from src.core.logging_utils import get_logger

logger = get_logger("ai.providers")


class NoAIProvider(BaseAIProvider):
    """Non-AI mode: signals pipeline to run purely deterministic evidence-based synthesis."""

    provider_id = "none"
    model = "deterministic-evidence-v1"

    @property
    def is_available(self) -> bool:
        return False

    def generate_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any] | None:
        return None

    def test_connection(self) -> tuple[bool, str]:
        return True, "Non-AI Evidence Engine active (no external API required)."


class GeminiProvider(BaseAIProvider):
    """Google Gemini API provider over HTTPS REST (no hardcoded keys)."""

    provider_id = "gemini"

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-2.5-flash",
        temperature: float = 0.3,
        timeout: int = 60,
    ) -> None:
        self._api_key = api_key.strip()
        self.model = model.strip() or "gemini-2.5-flash"
        self.temperature = temperature
        self.timeout = timeout

    @property
    def is_available(self) -> bool:
        return bool(self._api_key)

    def generate_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any] | None:
        if not self._api_key:
            return None
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": self.temperature,
                "responseMimeType": "application/json",
            },
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(
                    url,
                    headers={
                        "x-goog-api-key": self._api_key,
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                if resp.status_code != 200:
                    logger.warning("Gemini API returned HTTP %s", resp.status_code)
                    return None
                data = resp.json()
                candidates = data.get("candidates", [])
                if not candidates:
                    return None
                parts = candidates[0].get("content", {}).get("parts", [])
                text = "".join(str(p.get("text", "")) for p in parts)
                return extract_json_object(text)
        except Exception as exc:
            logger.warning("Gemini request failed: %s", exc)
            return None

    def test_connection(self) -> tuple[bool, str]:
        if not self._api_key:
            return False, "Gemini API key is not configured."
        res = self.generate_json("Return JSON only.", '{"status": "ok"} -> reply with {"status": "ok"}')
        if res is not None:
            return True, f"Connected to Google Gemini ({self.model})."
        return False, "Could not verify Gemini API key or model."


class OpenAICompatibleProvider(BaseAIProvider):
    """Supports OpenAI API and OpenRouter API via standard chat completions."""

    def __init__(
        self,
        provider_id: str,
        base_url: str,
        api_key: str,
        model: str,
        temperature: float = 0.3,
        timeout: int = 60,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        self.provider_id = provider_id
        self.base_url = base_url.rstrip("/")
        self._api_key = api_key.strip()
        self.model = model.strip()
        self.temperature = temperature
        self.timeout = timeout
        self.extra_headers = extra_headers or {}

    @property
    def is_available(self) -> bool:
        return bool(self._api_key)

    def generate_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any] | None:
        if not self._api_key:
            return None
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            **self.extra_headers,
        }
        payload: dict[str, Any] = {
            "model": self.model,
            "temperature": self.temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        if self.provider_id == "openai":
            payload["response_format"] = {"type": "json_object"}
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                if resp.status_code != 200:
                    logger.warning("%s API returned HTTP %s", self.provider_id, resp.status_code)
                    return None
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
                return extract_json_object(content)
        except Exception as exc:
            logger.warning("%s request failed: %s", self.provider_id, exc)
            return None

    def test_connection(self) -> tuple[bool, str]:
        if not self._api_key:
            return False, f"{self.provider_id} API key is not configured."
        res = self.generate_json("Return JSON only.", 'Reply with {"status": "ok"}')
        if res is not None:
            return True, f"Connected to {self.provider_id} ({self.model})."
        return False, f"Could not verify {self.provider_id} API key or model."


class OllamaProvider(BaseAIProvider):
    """Local Ollama provider for private, offline AI synthesis."""

    provider_id = "ollama"

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "llama3.2",
        temperature: float = 0.3,
        timeout: int = 90,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model.strip() or "llama3.2"
        self.temperature = temperature
        self.timeout = timeout

    @property
    def is_available(self) -> bool:
        ok, _ = self.test_connection()
        return ok

    def generate_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any] | None:
        payload = {
            "model": self.model,
            "stream": False,
            "format": "json",
            "options": {"temperature": self.temperature},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(f"{self.base_url}/api/chat", json=payload)
                if resp.status_code != 200:
                    return None
                data = resp.json()
                content = data.get("message", {}).get("content", "")
                return extract_json_object(content)
        except Exception as exc:
            logger.warning("Ollama request failed: %s", exc)
            return None

    def test_connection(self) -> tuple[bool, str]:
        try:
            with httpx.Client(timeout=5.0) as client:
                resp = client.get(f"{self.base_url}/api/tags")
                if resp.status_code == 200:
                    models = [m.get("name", "") for m in resp.json().get("models", [])]
                    return True, f"Ollama reachable ({len(models)} local models installed)."
                return False, f"Ollama returned HTTP {resp.status_code}"
        except Exception as exc:
            return False, f"Ollama not reachable at {self.base_url}: {exc}"


def build_ai_provider(
    settings_manager: SettingsManager,
    provider_override: str | None = None,
    model_override: str | None = None,
    use_ai: bool = True,
) -> BaseAIProvider:
    """Factory that constructs the configured AI provider using secure keyring secrets."""
    ai_cfg = settings_manager.settings.ai
    if not use_ai or not ai_cfg.enable_ai_analysis:
        return NoAIProvider()

    provider = (provider_override or ai_cfg.provider or "none").lower()
    model = model_override or ai_cfg.model

    if provider == "gemini":
        key = settings_manager.secrets.get_secret("gemini_api_key")
        return GeminiProvider(key, model=model, temperature=ai_cfg.temperature, timeout=ai_cfg.timeout_seconds)
    if provider == "openai":
        key = settings_manager.secrets.get_secret("openai_api_key")
        return OpenAICompatibleProvider(
            provider_id="openai",
            base_url="https://api.openai.com/v1",
            api_key=key,
            model=model,
            temperature=ai_cfg.temperature,
            timeout=ai_cfg.timeout_seconds,
        )
    if provider == "openrouter":
        key = settings_manager.secrets.get_secret("openrouter_api_key")
        return OpenAICompatibleProvider(
            provider_id="openrouter",
            base_url="https://openrouter.ai/api/v1",
            api_key=key,
            model=model,
            temperature=ai_cfg.temperature,
            timeout=ai_cfg.timeout_seconds,
            extra_headers={"HTTP-Referer": "https://zonqai.local", "X-Title": "ZonqAI Blog Researcher"},
        )
    if provider == "ollama":
        return OllamaProvider(
            base_url=ai_cfg.ollama_base_url,
            model=model,
            temperature=ai_cfg.temperature,
            timeout=max(60, ai_cfg.timeout_seconds),
        )
    return NoAIProvider()
