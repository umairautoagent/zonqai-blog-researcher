# ZonqAI Blog Researcher — User Guide

## Workflow Overview

1. **Configure Settings (Optional — First Run)**
   - Open **Settings** from the left sidebar.
   - Choose your preferred AI provider (**Google Gemini API**, **OpenAI API**, **OpenRouter API**, **Local Ollama**, or **Non-AI Evidence Engine**).
   - Enter your API key(s) and click **Save Settings** (keys are saved securely in Windows Credential Manager and never written to `config.json`, logs, or Excel).
   - Optionally add official Search API keys (SerpAPI, Google Custom Search, Bing Web Search, YouTube Data API) if you want live Google SERP/PAA/Trends time-series enrichment.
   - Click **Test AI Connection** to verify connectivity.

2. **Configure a New Research Session**
   - Open **New Research**.
   - Pick your **Research Mode**:
     - **Both (Recommended)**: Researches your manual seed topics first, then automatically discovers remaining high-opportunity topics up to 20.
     - **Fully Automatic**: Discovers all 20 unique topics automatically for your niche & country.
     - **Manual**: Researches the specific topics/keywords you paste (one per line).
   - Fill in Website Name, URL, Niche (14 presets or Custom Niche), Target Country, Optional Region, Audience, Content Type, Research Period (`Last 24 hours` to `12 months`), Word Count range, Intent, and Publishing Frequency.
   - Click **Start 20-Blog Research**.

3. **Monitor Progress & Control Execution**
   - The app automatically switches to **Dashboard**, displaying live progress percentage, stage updates, source availability health, and activity logs.
   - Use **Pause Research**, **Resume Research**, or **Cancel Research** in the top toolbar at any time. Completed blog records are checkpointed to SQLite automatically.
   - If a run is interrupted, open **Research History**, select the session, and click **Resume Interrupted Session**.

4. **Inspect Research Intelligence Inside the Desktop App**
   - **Trending Topics**: Filter by classification or view **Trending Alerts Only**, plus full Opportunity Score methodology breakdowns.
   - **Keyword Research**: Filter all mined Primary, Secondary, Long-tail, Semantic, and Question keywords by Blog ID or type, and review the Search Intent Analysis.
   - **Competitor Analysis**: Review observed SERP competitors, strengths/weaknesses, and the **Competitor Content Gap Finder**.
   - **Blog Outlines**: Review evaluated titles, 50–60 char meta title, 140–160 char meta description, complete 10–15 H2 / H3 outline, 5–8 FAQs, and **Human Verification Required** checkpoints.
   - **SEO & GEO Analysis**: Inspect on-page SEO checklists, GEO Answer-Engine Q&As (for Google AI Overviews, ChatGPT Search, Perplexity, Copilot, Gemini), AEO snippet opportunities, E-E-A-T, WordPress Readiness (Post vs Page, Yoast/Rank Math fields), and the **Source Verification System**.

5. **Validate & Export the 8-Worksheet Excel Workbook**
   - Open **Export to Excel** (or click **Export Excel** in the top toolbar).
   - Review the **Pre-Export Validation** checklist (verifies 20 unique blogs, titles, primary keywords, main ideas, 10–15 H2s, SEO & GEO strategies, validated sources, and zero fabricated metrics).
   - Review the sequenced **WordPress Content Calendar Preview**.
   - Click **Export 8-Sheet Excel Workbook (.xlsx)** to save `AI_Blog_Research_Report_YYYY_MM_DD.xlsx`.
   - Click **Open Export Folder** to open Windows Explorer directly to your exported report.
   - Optionally click **Export WordPress Drafts JSON** to export draft-only outlines for manual editorial review (never auto-publishes).
