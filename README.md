# ZonqAI Blog Researcher

**AI-Powered Blog Research, SEO, GEO, AEO & Content Planning Desktop Software for Windows 10/11**

ZonqAI Blog Researcher functions as an entire local AI-powered content research department. It discovers timely and evergreen blog opportunities from compliant public and official API sources, analyzes search intent and competitor content gaps, generates 10–15 H2 editorial outlines, prepares SEO + GEO (Generative Engine Optimization) + AEO + WordPress Readiness strategies, calculates transparent 0–100 Opportunity Scores, and exports **20 unique, fully researched blog records into ONE corporate-formatted 8-worksheet MS Excel workbook**.

## Key Capabilities

- **Native Windows 10/11 Desktop GUI (PySide6)** with modern dark/light corporate themes, 10 navigation views, and real-time Pause / Resume / Cancel / Auto-Save controls.
- **3 Research Modes**: Fully Automatic discovery, Manual keyword/topic research, or Hybrid (**Both**, recommended).
- **Evidence-Based, Compliant Research**:
  - Primary & secondary connectors: Google News RSS, Google Autocomplete & Questions, Google Trends RSS, Bing News RSS, Bing Autocomplete, Reddit, Wikipedia/Semantic Entities, Hacker News Algolia API, OpenAlex Scholarly API, YouTube Signals, plus optional official SERP APIs (SerpAPI, Google Custom Search API, Bing Web Search API, YouTube Data API).
  - Strictly respects `robots.txt`, rate limits, and anti-bot boundaries (never bypasses CAPTCHAs or authentication).
  - Never fabricates Google search volumes, keyword difficulty, or Google Trends scores — unavailable metrics are transparently labeled and scores are flagged as **Provisional**.
- **Flexible AI Providers + Non-AI Mode**:
  - Supports **Google Gemini API**, **OpenAI API**, **OpenRouter API**, **Local Ollama**, and a **Non-AI Deterministic Evidence Engine** (works out of the box with zero API keys).
  - API keys are stored securely in **Windows Credential Manager** via `keyring` and automatically redacted from all logs and exports.
- **8-Worksheet Corporate MS Excel Export** (`AI_Blog_Research_Report_YYYY_MM_DD.xlsx`):
  1. `Executive Dashboard` (KPI summary, Top 5 recommendations, distribution tables, native Bar & Pie charts)
  2. `Blog Master Plan` (20 rows, all 30+ required columns, conditional formatting, Excel Table)
  3. `Keyword Research` (Primary, Secondary, Long-tail, Semantic, and Question keywords across all 20 blogs)
  4. `Blog Outlines` (H1, intro concept, 10–15 H2s, H3 subheadings, section notes, conclusion, 5–8 FAQs)
  5. `SEO & GEO Strategy` (On-page SEO checklist, GEO plan + 3–5 Answer-Engine Q&As, AEO, E-E-A-T, Schema, WordPress/Yoast/Rank Math fields)
  6. `Competitor Analysis` (SERP competitor breakdown, strengths/weaknesses, observed depth, clickable URLs, Content Gap Finder)
  7. `Research Sources` (Source verification ledger with clickable hyperlinks, publication/access dates, reliability & verification status)
  8. `Content Calendar` (Prioritized WordPress publishing sequence based on freshness, opportunity score, and cadence)
- **Local SQLite History & Crash Recovery**: Auto-saves after every researched blog, supports resuming interrupted sessions, and includes one-click SQLite database backup.
- **WordPress Readiness (Manual Approval Only)**: Recommends WordPress Post vs Page, categories, tags, permalinks, Yoast SEO & Rank Math fields, and optional local Draft JSON export — never auto-publishes.

## Quick Start

```bash
# 1. Install dependencies (Python 3.12+)
pip install -r requirements.txt

# 2. Launch the desktop application
python main.py

# 3. Run the automated test suite
pytest -v

# 4. Run a headless 20-blog end-to-end sample research + Excel generation
python scripts/run_sample_research.py
```

## Documentation

- [Architecture Overview](docs/ARCHITECTURE.md)
- [Windows Installation & Packaging Guide](docs/INSTALLATION.md)
- [User Guide](docs/USER_GUIDE.md)
- [Test & Verification Report](docs/TEST_REPORT.md)
