# ZonqAI Blog Researcher — System Architecture

## High-Level Layers

```
+-------------------------------------------------------------------------+
|                    Windows 10/11 Desktop GUI (PySide6)                  |
|  10 Navigation Views | Global Toolbar (Start/Pause/Resume/Cancel/Export)|
|  QThread ResearchWorker (Non-blocking UI + Live Progress & Logs)        |
+------------------------------------+------------------------------------+
                                     |
+------------------------------------v------------------------------------+
|                  Resumable Research Pipeline (src/engine)               |
|  1. TopicDiscoveryEngine (Auto / Manual / Both + Deduplication + Alerts)|
|  2. KeywordResearchEngine (Primary/Sec/Long-tail/Semantic/Questions)    |
|  3. CompetitorAnalysisEngine + Content Gap Finder                       |
|  4. BlogOutlineEngine (Titles, 10-15 H2s, H3s, 5-8 FAQs, Briefs)        |
|  5. StrategyEngine (SEO, GEO + Answer Q&As, AEO, E-E-A-T, WordPress)    |
|  6. OpportunityScoringEngine (0-100 Weighted + Provisional Disclosure)  |
|  7. ContentCalendarEngine & ExportValidator                             |
+-------------------+------------------------------------+----------------+
                    |                                    |
+-------------------v------------------+  +--------------v----------------+
| Compliant Research Sources           |  | Pluggable AI Providers        |
| (src/sources)                        |  | (src/ai)                      |
| - Google News/Autocomplete/Trends RSS|  | - Google Gemini API           |
| - Bing News/Autocomplete             |  | - OpenAI API                  |
| - Reddit, Wikipedia, HN, OpenAlex    |  | - OpenRouter API              |
| - YouTube, Optional CSE / SerpAPI    |  | - Local Ollama                |
| - RobotsCache + RateLimiter + BS4    |  | - Non-AI Evidence Engine      |
| - Optional Playwright Renderer       |  |   (Zero API key required)     |
+--------------------------------------+  +-------------------------------+
                    |                                    |
+-------------------v------------------------------------v----------------+
|              Persistence, Security & Export (src/storage, src/export)   |
|  - SQLite WAL Database (sessions, blogs, keywords, competitors, sources)|
|  - OS Credential Manager via keyring (Windows Credential Manager)       |
|  - Rotating Log Files with Automatic Secret Redaction                   |
|  - 8-Worksheet Corporate OpenPyXL Workbook + Optional WP Draft JSON     |
+-------------------------------------------------------------------------+
```

## Design Principles

1. **Evidence Integrity & Non-Fabrication**: Numeric metrics (search volume, keyword difficulty, CPC, Google Trends scores) are never invented. When paid search APIs are not configured, cells clearly display `Unavailable (No Verified API Source)` and Opportunity Scores are transparently marked `Provisional`.
2. **Compliance by Construction**: `CompliantHttpClient` enforces per-domain rate limiting, caches and checks `robots.txt`, detects CAPTCHA/bot-challenge gates without bypassing them, and records source availability cleanly in `SourceHealthRecord`.
3. **Crash Resilience**: Every completed blog record (`BLOG-01` .. `BLOG-20`) is immediately committed to SQLite so paused, cancelled, or interrupted sessions can be resumed from the last completed blog.
4. **Secret Hygiene**: API keys live exclusively in Windows Credential Manager (via `keyring`) or an OS-restricted local fallback vault. `SecretRedactingFilter` scrubs keys from all log records, and neither `config.json`, SQLite, nor Excel ever contains credentials.
5. **Publishing Separation**: WordPress Readiness fields and optional Draft JSON exports strictly produce drafts awaiting human review and editorial fact-checking — the application never publishes directly to WordPress.
