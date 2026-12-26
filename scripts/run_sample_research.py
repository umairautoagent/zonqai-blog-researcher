"""Run a full 20-blog research session and generate the 8-sheet Excel workbook for verification."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.core.config import SettingsManager
from src.core.logging_utils import setup_logging
from src.core.models import ResearchConfig
from src.engine.pipeline import ResearchPipeline
from src.engine.validator import ExportValidator
from src.export.excel_exporter import ExcelWorkbookExporter, default_report_filename
from src.export.wordpress_draft import export_wordpress_drafts_json
from src.storage.database import ResearchDatabase


def main() -> int:
    data_dir = ROOT / "sample_output"
    sm = SettingsManager(data_dir=data_dir)
    setup_logging(sm.settings.resolved_log_dir())
    db = ResearchDatabase(sm.settings.resolved_db_path())

    config = ResearchConfig(
        session_name="ZonqAI Sample 20-Blog AI Research",
        mode="both",
        website_name="ZonqAI Blog",
        website_url="https://zonqai.com",
        niche="Artificial Intelligence",
        target_country="United States",
        target_audience="Tech founders, SaaS operators, and digital marketers",
        language="English",
        industry_category="Artificial Intelligence & SaaS",
        content_type="Informational",
        research_period="30 days",
        topic_count=20,
        min_word_count=1600,
        max_word_count=2600,
        seo_difficulty_preference="Low to Medium",
        target_search_intent="Informational",
        publishing_frequency="3 posts per week",
        manual_topics=[
            "AI Agent Workflows for Small Business Operations",
            "Generative Engine Optimization (GEO) Strategy for Blogs",
        ],
        ai_provider="none",
        use_ai=False,
    )

    pipeline = ResearchPipeline(sm, db)
    session = pipeline.create_session(config)
    session = pipeline.run(
        session,
        on_progress=lambda pct, stg, msg: print(f"[{pct:3d}%] {stg}: {msg}"),
    )

    report = ExportValidator().validate(session)
    print("\n=== PRE-EXPORT VALIDATION ===")
    for issue in report.issues:
        tag = "PASS" if issue.passed else "FAIL"
        print(f"  [{tag}] {issue.rule_name}: {issue.details}")

    out_xlsx = default_report_filename(sm.settings.resolved_export_dir())
    saved_xlsx, _ = ExcelWorkbookExporter().export(session, out_xlsx, strict_validate=True)
    db.record_export(session.session_id, str(saved_xlsx), len(session.blogs), "excel")

    wp_json = export_wordpress_drafts_json(
        session, sm.settings.resolved_export_dir() / "WordPress_Drafts_Sample.json"
    )
    backup = db.backup_database(sm.settings.resolved_backup_dir())

    print(f"\nSUCCESS!")
    print(f"  Excel Workbook : {saved_xlsx}")
    print(f"  WP Drafts JSON : {wp_json}")
    print(f"  SQLite Backup  : {backup}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
