"""Keyword research & search intent engine (strictly non-fabricating metrics)."""

from __future__ import annotations

import re

from src.core.constants import METRIC_UNAVAILABLE
from src.core.models import KeywordRecord, ResearchConfig, SearchIntentAnalysis, today_iso
from src.engine.discovery import DiscoveredTopicCandidate, normalize_text
from src.sources.base import CollectedItem


def classify_intent(query: str, default_intent: str = "Informational") -> str:
    low = query.lower()
    if any(w in low for w in ("buy", "price", "pricing", "cost", "discount", "download", "template", "hire", "demo", "subscription")):
        return "Transactional"
    if any(w in low for w in ("best", "top ", "vs", "versus", "compare", "comparison", "review", "alternative", "tools", "software", "platform")):
        return "Commercial Investigation"
    if any(w in low for w in ("login", "official site", "documentation", "portal", "homepage")):
        return "Navigational"
    if any(w in low for w in ("how", "what", "why", "guide", "tutorial", "meaning", "explained", "examples", "strategy", "trends", "tips")):
        return "Informational"
    return default_intent


class KeywordResearchEngine:
    """Generates structured Primary, Secondary (5-10), Long-tail (10-15), Semantic, and Question (5+) keywords."""

    def analyze_keywords(
        self,
        blog_id: str,
        candidate: DiscoveredTopicCandidate,
        config: ResearchConfig,
        topic_suggestions: list[str],
        topic_questions: list[str],
        topic_sources: list[CollectedItem],
    ) -> tuple[list[KeywordRecord], SearchIntentAnalysis]:
        primary_kw = candidate.primary_keyword.strip().lower()
        niche = config.effective_niche.lower()
        country = config.target_country
        trend_dir = candidate.trend_direction
        today = today_iso()

        seen_norm: set[str] = set()
        records: list[KeywordRecord] = []

        def add_kw(
            kw_text: str,
            kw_type: str,
            source_note: str,
        ) -> bool:
            cleaned = re.sub(r"\s+", " ", kw_text).strip().lower()
            cleaned = re.sub(r"[^a-z0-9\s\?\-\+]", "", cleaned).strip()
            if len(cleaned) < 3:
                return False
            norm = normalize_text(cleaned)
            if not norm or norm in seen_norm:
                return False
            seen_norm.add(norm)
            records.append(
                KeywordRecord(
                    blog_id=blog_id,
                    keyword=cleaned,
                    keyword_type=kw_type,
                    search_intent=classify_intent(cleaned, config.target_search_intent),
                    search_volume=METRIC_UNAVAILABLE,
                    search_volume_source=source_note,
                    keyword_difficulty=METRIC_UNAVAILABLE,
                    cpc=METRIC_UNAVAILABLE,
                    country=country,
                    trend_direction=trend_dir if kw_type == "Primary" else "Unavailable",
                    data_retrieval_date=today,
                    is_estimated=False,
                    notes="Real query signal; numeric volume/KD/CPC require a verified paid keyword API.",
                )
            )
            return True

        # 1. Primary Keyword (exact 1)
        add_kw(primary_kw, "Primary", "Primary Topic Target (Volume API Not Configured)")

        # 2. Secondary Keywords (target 6-8)
        secondary_pool: list[str] = []
        for s in topic_suggestions:
            if 2 <= len(s.split()) <= 5:
                secondary_pool.append(s)
        secondary_fallbacks = [
            f"{primary_kw} strategy",
            f"{primary_kw} guide",
            f"{primary_kw} trends",
            f"{primary_kw} benefits",
            f"{primary_kw} tools",
            f"{primary_kw} best practices",
            f"{niche} {primary_kw.split()[0]}",
            f"{primary_kw} examples",
        ]
        sec_count = 0
        for s in secondary_pool:
            if sec_count >= 7:
                break
            if add_kw(s, "Secondary", "Google/Bing Autocomplete Signal (Volume Unavailable)"):
                sec_count += 1
        for fb in secondary_fallbacks:
            if sec_count >= 7:
                break
            if add_kw(fb, "Secondary", "Structured Niche Modifier (Volume Unavailable)"):
                sec_count += 1

        # 3. Long-Tail Keywords (target 10-12)
        longtail_pool: list[str] = [s for s in topic_suggestions if len(s.split()) >= 4]
        aud_short = (config.target_audience.split(",")[0].strip().lower() or "businesses")[:32]
        longtail_fallbacks = [
            f"how to implement {primary_kw} step by step",
            f"best {primary_kw} strategies for {aud_short}",
            f"{primary_kw} challenges and solutions in {country.lower()}",
            f"{primary_kw} checklist for beginners and teams",
            f"{primary_kw} roi and performance benchmarks",
            f"how {primary_kw} impacts {niche} growth",
            f"{primary_kw} comparison of leading approaches",
            f"common mistakes when starting {primary_kw}",
            f"{primary_kw} framework and real world examples",
            f"future of {primary_kw} and emerging trends",
            f"{primary_kw} compliance and risk management guide",
            f"complete {primary_kw} roadmap for 2026",
        ]
        lt_count = 0
        for s in longtail_pool:
            if lt_count >= 12:
                break
            if add_kw(s, "Long-tail", "Search Autocomplete Signal (Volume Unavailable)"):
                lt_count += 1
        for fb in longtail_fallbacks:
            if lt_count >= 11:
                break
            if add_kw(fb, "Long-tail", "Long-Tail Topic Expansion (Volume Unavailable)"):
                lt_count += 1

        # 4. Supporting Semantic / Entity Keywords (target 6-8)
        semantic_pool: list[str] = []
        for src in topic_sources:
            if src.source_type == "Authoritative Reference" and src.title:
                semantic_pool.append(src.title)
        # Extract meaningful multi-word terms from evidence titles
        for src in candidate.evidence_items + topic_sources:
            words = [w for w in re.findall(r"[A-Za-z][A-Za-z0-9\-]+", src.title) if len(w) >= 4]
            if len(words) >= 2:
                semantic_pool.append(f"{words[0]} {words[1]}")
        semantic_fallbacks = [
            f"{niche} workflow",
            f"{niche} benchmarks",
            f"{niche} governance",
            f"{niche} analytics",
            f"{niche} adoption",
            f"{niche} optimization",
            f"{niche} use cases",
        ]
        sem_count = 0
        for s in semantic_pool:
            if sem_count >= 7:
                break
            if add_kw(s, "Semantic", "Extracted Entity / Context Term (Volume Unavailable)"):
                sem_count += 1
        for fb in semantic_fallbacks:
            if sem_count >= 6:
                break
            if add_kw(fb, "Semantic", "Contextual Semantic Concept (Volume Unavailable)"):
                sem_count += 1

        # 5. Question-Based Keywords (target 5-7)
        q_count = 0
        for q in topic_questions:
            if q_count >= 7:
                break
            q_fmt = q.strip().rstrip("?") + "?"
            if add_kw(q_fmt, "Question", "Search Question / PAA Signal (Volume Unavailable)"):
                q_count += 1

        question_fallbacks = [
            f"what is {primary_kw} and why does it matter?",
            f"how does {primary_kw} work in practice?",
            f"how to get started with {primary_kw}?",
            f"what are the biggest risks or challenges of {primary_kw}?",
            f"how do you measure success with {primary_kw}?",
            f"what tools or frameworks are best for {primary_kw}?",
        ]
        for qf in question_fallbacks:
            if q_count >= 6:
                break
            if add_kw(qf, "Question", "Audience Question Synthesis (Volume Unavailable)"):
                q_count += 1

        # 6. Search Intent Analysis
        primary_intent = classify_intent(candidate.topic + " " + primary_kw, config.target_search_intent)
        q_list = [k.keyword for k in records if k.keyword_type == "Question"][:6]
        intent_analysis = SearchIntentAnalysis(
            primary_intent=primary_intent,
            search_reason=(
                f"Readers in {country} searching for '{primary_kw}' want trustworthy, up-to-date "
                f"{primary_intent.lower()} guidance grounded in recent {niche} developments."
            ),
            user_main_problem=(
                f"Fragmented, outdated, or overly generic coverage of '{candidate.topic}' makes it hard "
                f"for {config.target_audience} to make confident decisions."
            ),
            user_expectations=(
                "Direct answer-first clarity, real evidence and examples, clear comparison of options, "
                "and actionable next steps without fluff."
            ),
            information_wanted=[
                f"Clear definition and current state of {primary_kw}",
                "Step-by-step implementation or decision framework",
                "Real-world examples, pros/cons, and potential pitfalls",
                "Key metrics, costs, or verification criteria",
            ],
            questions_to_answer=q_list,
            desired_outcome=(
                f"Leave with a clear, practical action plan for applying {primary_kw} effectively "
                f"and knowing what to verify next."
            ),
        )
        return records, intent_analysis
