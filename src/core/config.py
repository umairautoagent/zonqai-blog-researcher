"""Application settings persistence and secure credential management via OS keyring."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import platform
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from src.core.constants import APP_NAME, KEYRING_SERVICE_NAME
from src.core.logging_utils import get_logger, register_secret_for_redaction
from src.core.models import ResearchConfig

logger = get_logger("config")


def default_app_data_dir() -> Path:
    """Return a Windows-friendly (AppData\\Local) or cross-platform data directory."""
    override = os.environ.get("ZONQAI_DATA_DIR")
    if override:
        return Path(override).expanduser().resolve()

    if platform.system() == "Windows":
        local_app_data = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(local_app_data) / "ZonqAI" / "BlogResearcher"
    return Path.home() / ".local" / "share" / "zonqai-blog-researcher"


def default_export_dir(data_dir: Path | None = None) -> Path:
    base = data_dir or default_app_data_dir()
    return base / "exports"


class AISettings(BaseModel):
    provider: str = "gemini"  # gemini | openai | openrouter | ollama | none
    model: str = "gemini-2.5-flash"
    ollama_base_url: str = "http://localhost:11434"
    temperature: float = 0.3
    timeout_seconds: int = 60
    enable_ai_analysis: bool = True


class SourceSettings(BaseModel):
    respect_robots_txt: bool = True
    use_playwright_fallback: bool = False
    request_delay_seconds: float = 0.6
    request_timeout_seconds: int = 15
    max_retries: int = 2
    enabled_sources: list[str] = Field(
        default_factory=lambda: [
            "google_news",
            "google_autocomplete",
            "google_trends",
            "bing_news",
            "bing_autocomplete",
            "reddit",
            "wikipedia",
            "youtube",
            "hackernews",
            "openalex",
            "web_serp",
        ]
    )


class StorageSettings(BaseModel):
    data_dir: str = ""
    export_dir: str = ""
    auto_backup_on_export: bool = True


class UISettings(BaseModel):
    theme: str = "dark"  # dark | light


class WordPressSettings(BaseModel):
    """Non-secret WordPress draft-only REST config (Application Password lives in keyring)."""

    site_url: str = ""
    username: str = ""


class AppSettings(BaseModel):
    app_name: str = APP_NAME
    version: str = "1.0.0"
    ai: AISettings = Field(default_factory=AISettings)
    research_defaults: ResearchConfig = Field(default_factory=ResearchConfig)
    sources: SourceSettings = Field(default_factory=SourceSettings)
    storage: StorageSettings = Field(default_factory=StorageSettings)
    ui: UISettings = Field(default_factory=UISettings)
    wordpress: WordPressSettings = Field(default_factory=WordPressSettings)

    def resolved_data_dir(self) -> Path:
        if self.storage.data_dir:
            return Path(self.storage.data_dir).expanduser().resolve()
        return default_app_data_dir()

    def resolved_export_dir(self) -> Path:
        if self.storage.export_dir:
            return Path(self.storage.export_dir).expanduser().resolve()
        return default_export_dir(self.resolved_data_dir())

    def resolved_db_path(self) -> Path:
        return self.resolved_data_dir() / "zonqai_research.db"

    def resolved_backup_dir(self) -> Path:
        return self.resolved_data_dir() / "backups"

    def resolved_log_dir(self) -> Path:
        return self.resolved_data_dir() / "logs"


class SecureSecretStore:
    """Stores API keys in Windows Credential Manager (via keyring) with safe fallback.

    Never writes plain API keys to config.json, logs, SQLite, or Excel exports.
    """

    def __init__(self, fallback_dir: Path) -> None:
        self._fallback_file = fallback_dir / ".secrets.vault"
        self._keyring_available = False
        try:
            import keyring
            from keyring.backends import fail

            backend = keyring.get_keyring()
            if not isinstance(backend, fail.Keyring):
                self._keyring = keyring
                self._keyring_available = True
            else:
                self._keyring = None
        except Exception:
            self._keyring = None

    @property
    def backend_description(self) -> str:
        if self._keyring_available and self._keyring is not None:
            return f"OS Keyring ({type(self._keyring.get_keyring()).__name__})"
        return "Local Obfuscated Vault (OS Keyring unavailable in headless environment)"

    def _machine_key(self) -> bytes:
        seed = f"{KEYRING_SERVICE_NAME}:{os.path.expanduser('~')}:{platform.node()}".encode("utf-8")
        return hashlib.sha256(seed).digest()

    def _xor_transform(self, raw: bytes) -> bytes:
        key = self._machine_key()
        return bytes(b ^ key[i % len(key)] for i, b in enumerate(raw))

    def _read_fallback_dict(self) -> dict[str, str]:
        if not self._fallback_file.exists():
            return {}
        try:
            encoded = self._fallback_file.read_bytes()
            decrypted = self._xor_transform(base64.urlsafe_b64decode(encoded))
            return json.loads(decrypted.decode("utf-8"))
        except Exception:
            return {}

    def _write_fallback_dict(self, data: dict[str, str]) -> None:
        self._fallback_file.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(data).encode("utf-8")
        encoded = base64.urlsafe_b64encode(self._xor_transform(payload))
        self._fallback_file.write_bytes(encoded)
        try:
            os.chmod(self._fallback_file, 0o600)
        except OSError:
            pass

    def get_secret(self, key_name: str) -> str:
        # Environment variable override (useful for CI/testing without hardcoding)
        env_var = f"ZONQAI_{key_name.upper()}"
        env_val = os.environ.get(env_var, "").strip()
        if env_val:
            register_secret_for_redaction(env_val)
            return env_val

        if self._keyring_available and self._keyring is not None:
            try:
                val = self._keyring.get_password(KEYRING_SERVICE_NAME, key_name)
                if val:
                    register_secret_for_redaction(val)
                    return val
            except Exception as exc:
                logger.warning("Keyring read failed for %s (%s); using local vault", key_name, exc)

        data = self._read_fallback_dict()
        val = data.get(key_name, "")
        if val:
            register_secret_for_redaction(val)
        return val

    def set_secret(self, key_name: str, secret_value: str) -> None:
        cleaned = secret_value.strip()
        if cleaned:
            register_secret_for_redaction(cleaned)

        if self._keyring_available and self._keyring is not None:
            try:
                if cleaned:
                    self._keyring.set_password(KEYRING_SERVICE_NAME, key_name, cleaned)
                else:
                    try:
                        self._keyring.delete_password(KEYRING_SERVICE_NAME, key_name)
                    except Exception:
                        pass
                return
            except Exception as exc:
                logger.warning("Keyring write failed for %s (%s); using local vault", key_name, exc)

        data = self._read_fallback_dict()
        if cleaned:
            data[key_name] = cleaned
        else:
            data.pop(key_name, None)
        self._write_fallback_dict(data)

    def has_secret(self, key_name: str) -> bool:
        return bool(self.get_secret(key_name))


class SettingsManager:
    """Loads and saves non-secret JSON settings plus delegates secrets to SecureSecretStore."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or default_app_data_dir()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.config_path = self.data_dir / "config.json"
        self.secrets = SecureSecretStore(self.data_dir)
        self.settings = self.load()

    def load(self) -> AppSettings:
        if self.config_path.exists():
            try:
                raw: dict[str, Any] = json.loads(self.config_path.read_text(encoding="utf-8"))
                loaded = AppSettings.model_validate(raw)
                return loaded
            except Exception as exc:
                logger.warning("Could not parse %s (%s); falling back to defaults.", self.config_path, exc)
        settings = AppSettings()
        settings.storage.data_dir = str(self.data_dir)
        settings.storage.export_dir = str(default_export_dir(self.data_dir))
        self.save(settings)
        return settings

    def save(self, settings: AppSettings | None = None) -> None:
        if settings is not None:
            self.settings = settings
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        # Never persist secrets in config.json
        self.config_path.write_text(
            self.settings.model_dump_json(indent=2),
            encoding="utf-8",
        )
