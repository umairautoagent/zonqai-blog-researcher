# ZonqAI Blog Researcher — Test & Verification Report

**Date:** 2026-12-25  
**Environment:** Python 3.12.16, PySide6, OpenPyXL, Pandas, BeautifulSoup4, SQLite (WAL mode), pytest 9.2.0

---

## 1. Automated Test Suite Results (`pytest -v`)

Command executed:
```bash
QT_QPA_PLATFORM=offscreen PYTHONPATH=. pytest -v
```

| Test Module | Test Case | Result |
|---|---|---|
| `tests/test_engines.py` | `test_topic_deduplication` | **PASSED** |
| `tests/test_engines.py` | `test_full_20_blog_offline_engines_pass_validation` | **PASSED** |
| `tests/test_excel_export.py` | `test_excel_workbook_has_all_8_sheets_20_blogs_charts_and_hyperlinks` | **PASSED** |
| `tests/test_gui_smoke.py` | `test_mainwindow_and_all_10_views_render_cleanly` | **PASSED** |
| `tests/test_models_and_db.py` | `test_secret_redaction_strips_api_keys` | **PASSED** |
| `tests/test_models_and_db.py` | `test_settings_manager_never_stores_secrets_in_json` | **PASSED** |
| `tests/test_models_and_db.py` | `test_sqlite_session_crud_checkpoint_and_backup` | **PASSED** |
| `tests/test_release_features.py` | `test_wordpress_rest_strictly_enforces_draft_status` | **PASSED** |
| `tests/test_release_features.py` | `test_app_icons_and_dashboard_charts_render` | **PASSED** |
| `tests/test_sources.py` | `test_url_validation_and_domain_extraction` | **PASSED** |
| `tests/test_sources.py` | `test_captcha_detection_flags_challenge_pages` | **PASSED** |
| `tests/test_sources.py` | `test_html_extractor_parses_headings_dates_and_metrics` | **PASSED** |

**Summary:** **12 / 12 passed** in `10.93s`. Release bundle verified at `dist/ZonqAI_Blog_Researcher_Full_v1.0.0.zip` (433.2 KB).

### Defects Caught & Fixed During Testing
1. **SQLite WAL Restore Bug (`src/storage/database.py`)**: `restore_database()` initially copied the `.db` file while stale `-wal`/`-shm` sidecars existed. Replaced with atomic `sqlite3.Connection.backup()` so restores are 100% WAL-safe.
2. **HTML Percentage Detection (`src/sources/web_extractor.py`)**: Trailing word boundary `\b` after `%` prevented matching percentages followed by spaces. Fixed regex to `\b\d+(?:\.\d+)?%`.

---

## 2. Live End-to-End 20-Blog Research & Excel Export Verification

Command executed:
```bash
PYTHONPATH=. python3 scripts/run_sample_research.py
```

- **Mode:** Hybrid (`both`) — 2 manual seed topics + 18 automatically discovered topics in niche `Artificial Intelligence` (`United States`, `30 days`).
- **Live Sources Connected:** 7 public sources responded with real evidence; 3 unavailable/rate-limited sources were transparently reported in `SourceHealthRecord` without fabricating metrics.
- **Pre-Export Validation:** **12 / 12 rules PASSED** (exact 20 records, 20 unique topics, titles, primary keywords, main ideas, 10–15 H2 headings per blog, complete SEO & GEO strategies with 3–5 Answer-Engine Q&As, validated source URLs, deduplicated keywords, zero fabricated Google volumes/trends, provisional score disclosure).

### Generated Excel Workbook Verification (`AI_Blog_Research_Report_2026_12_25.xlsx`, 225 KB)

| # | Worksheet Name | Rows | Columns | Native Charts | Excel Tables |
|---|---|---:|---:|---:|---:|
| 1 | `Executive Dashboard` | 40 | 8 | 2 (Bar + Pie) | 0 |
| 2 | `Blog Master Plan` | 21 (20 blogs) | 33 | 0 | 1 |
| 3 | `Keyword Research` | 645 (644 keywords) | 14 | 0 | 1 |
| 4 | `Blog Outlines` | 281 (12 H2s + Intro + FAQs × 20) | 9 | 0 | 1 |
| 5 | `SEO & GEO Strategy` | 21 (20 blogs) | 13 | 0 | 1 |
| 6 | `Competitor Analysis` | 96 (95 competitors) | 14 | 0 | 1 |
| 7 | `Research Sources` | 196 (195 sources) | 11 | 0 | 1 |
| 8 | `Content Calendar` | 21 (20 entries) | 9 | 0 | 1 |

### Additional Artifacts Verified
- **WordPress Drafts JSON (`WordPress_Drafts_Sample.json`, 362 KB):** `auto_publish: false`, 20 draft-only outlines with Yoast SEO & Rank Math fields.
- **SQLite Backup:** Verified consistent timestamped backup under `sample_output/backups/`.

---

## 3. Windows `.exe` Packaging Note

Because this development environment runs Ubuntu Linux (`x86_64`) and PyInstaller generates native binaries for the host OS, the complete Windows packaging toolchain is included and ready for Windows 10/11:
- `zonqai_blog_researcher.spec` (GUI windowed mode, hidden imports, data bundles)
- `scripts/build_windows.bat` & `scripts/build_windows.ps1`
- `.github/workflows/build-windows.yml` (automated `windows-latest` CI workflow producing `ZonqAI_Blog_Researcher_Windows_x64.zip`)
