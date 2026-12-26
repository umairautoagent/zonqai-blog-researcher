"""Tests for Pydantic models, secret redaction, keyring/vault config, and SQLite persistence."""

from __future__ import annotations

from pathlib import Path

from src.core.config import SettingsManager
from src.core.logging_utils import SecretRedactingFilter
from src.core.models import (
    BlogResearchRecord,
    KeywordRecord,
    ResearchConfig,
    ResearchSession,
    SourceEvidence,
)
from src.storage.database import ResearchDatabase


def test_secret_redaction_strips_api_keys() -> None:
    flt = SecretRedactingFilter(secrets=["my-super-secret-value-12345"])
    sample = "Request failed with AIzaSyAbCdEfGhIjKlMnOpQrStUvWxYz123 and sk-1234567890abcdef1234 and my-super-secret-value-12345"
    cleaned = flt.redact(sample)
    assert "AIzaSy" not in cleaned
    assert "sk-123456" not in cleaned
    assert "my-super-secret-value-12345" not in cleaned
    assert "[REDACTED]" in cleaned


def test_settings_manager_never_stores_secrets_in_json(tmp_path: Path) -> None:
    sm = SettingsManager(data_dir=tmp_path)
    sm.secrets.set_secret("gemini_api_key", "AIzaTestFakeKeyValue999999999")
    sm.save()

    config_text = (tmp_path / "config.json").read_text(encoding="utf-8")
    assert "AIzaTestFakeKeyValue999999999" not in config_text
    assert sm.secrets.get_secret("gemini_api_key") == "AIzaTestFakeKeyValue999999999"


def test_sqlite_session_crud_checkpoint_and_backup(tmp_path: Path) -> None:
    db = ResearchDatabase(tmp_path / "test.db")
    cfg = ResearchConfig(niche="Healthcare", target_country="United States", topic_count=20)
    session = ResearchSession(session_id="sess_test_001", name="Healthcare Test", config=cfg)

    blog = BlogResearchRecord(
        blog_id="BLOG-01",
        topic="AI Diagnostics in Primary Care",
        recommended_title="AI Diagnostics in Primary Care: 2026 Clinical Guide",
        primary_keyword="ai diagnostics primary care",
        blog_category="Healthcare",
        keywords=[KeywordRecord(blog_id="BLOG-01", keyword="ai diagnostics primary care", keyword_type="Primary")],
        sources=[SourceEvidence(blog_id="BLOG-01", source_name="NIH", source_url="https://www.nih.gov/research")],
    )
    session.blogs.append(blog)
    db.save_session(session)

    loaded = db.load_session("sess_test_001")
    assert loaded is not None
    assert loaded.name == "Healthcare Test"
    assert len(loaded.blogs) == 1
    assert loaded.blogs[0].blog_id == "BLOG-01"
    assert len(loaded.blogs[0].keywords) == 1
    assert len(loaded.blogs[0].sources) == 1

    # Export record & dashboard stats
    db.record_export("sess_test_001", str(tmp_path / "report.xlsx"), 1, "excel")
    stats = db.get_dashboard_stats()
    assert stats["total_sessions"] == 1
    assert stats["total_blogs"] == 1
    assert stats["total_exports"] == 1

    # Backup & delete
    backup_file = db.backup_database(tmp_path / "backups")
    assert backup_file.exists()
    db.delete_session("sess_test_001")
    assert db.load_session("sess_test_001") is None

    # Restore backup
    db.restore_database(backup_file)
    restored = db.load_session("sess_test_001")
    assert restored is not None
    assert len(restored.blogs) == 1
