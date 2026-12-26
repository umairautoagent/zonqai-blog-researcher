"""Trending topic discovery, deduplication, classification, and Trending Topic Alerts."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from src.core.models import ResearchConfig, SourceEvidence, today_iso
from src.sources.aggregator import DiscoveryBundle
from src.sources.base import CollectedItem, validate_url


STOPWORDS = {
    "the", "a", "an", "and", "or", "for", "of", "to", "in", "on", "with", "at",
    "by", "from", "is", "are", "was", "were", "be", "this", "that", "how",
    "what", "why", "your", "you", "new", "best", "top", "guide", "2025", "2026",
}


@dataclass
class DiscoveredTopicCandidate:
    """Normalized, deduplicated topic candidate ready for deep research."""

    topic: str
    primary_keyword: str
    category: str
    trend_classification: str
    trend_direction: str
    trend_alert: bool = False
    trend_alert_reason: str = ""
    relevance_score: float = 0.0
    discovery_date: str = field(default_factory=today_iso)
    supporting_evidence: str = ""
    evidence_items: list[CollectedItem] = field(default_factory=list)
    initial_sources: list[SourceEvidence] = field(default_factory=list)
    is_manual_seed: bool = False


def normalize_text(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def token_set(text: str) -> set[str]:
    return {t for t in normalize_text(text).split() if len(t) > 2 and t not in STOPWORDS}


def is_similar_topic(a: str, b: str, threshold: float = 0.58) -> bool:
    na, nb = normalize_text(a), normalize_text(b)
    if not na or not nb:
        return False
    if na == nb or na in nb or nb in na:
        return True
    ta, tb = token_set(na), token_set(nb)
    if not ta or not tb:
        return False
    overlap = len(ta & tb) / max(1, min(len(ta), len(tb)))
    jaccard = len(ta & tb) / max(1, len(ta | tb))
    return overlap >= 0.75 or jaccard >= threshold


def clean_topic_phrase(raw: str) -> str:
    txt = re.sub(r"\s+", " ", raw).strip()
    txt = re.sub(r"^[\-\*\d\.\)\s]+", "", txt)
    txt = re.sub(r"\s*[\|\-–—]\s*[A-Za-z0-9\s\.]{2,35}$", "", txt).strip()
    if len(txt) > 95:
        txt = txt[:95].rsplit(" ", 1)[0].strip()
    return txt


def extract_primary_keyword(topic: str, niche: str) -> str:
    """Derive a clean, focused 3-6 word primary keyword from the topic."""
    words = re.findall(r"[A-Za-z0-9\+\-]+", topic)
    filtered = [w.lower() for w in words if len(w) > 1]
    if len(filtered) <= 5:
        kw = " ".join(filtered)
    else:
        # Keep most informative first 5 non-filler words
        core = [w for w in filtered if w not in {"the", "a", "an", "that", "which", "into", "about", "really"}]
        kw = " ".join(core[:5])
    kw = kw.strip()
    if len(kw) < 4:
        kw = f"{niche.lower()} {kw}".strip()
    return kw


def classify_topic(
    topic: str,
    source_types: set[str],
    in_trends_rss: bool,
    news_count: int,
    academic_count: int,
) -> tuple[str, str, bool, str]:
    """Classify topic type, observed trend direction, and Trending Topic Alert flag.

    Never fabricates numeric trend scores; bases direction only on observed evidence signals.
    """
    low = topic.lower()
    if any(w in low for w in ("q1", "q2", "q3", "q4", "holiday", "summer", "winter", "tax season", "black friday", "annual")):
        return "Seasonal Topic", "Stable" if news_count > 0 else "Unavailable", False, ""

    if in_trends_rss or (news_count >= 2 and any(w in low for w in ("launch", "release", "announces", "update", "new ", "2026", "ban", "law", "regulation"))):
        return (
            "Breaking News" if in_trends_rss else "Trending Topic",
            "Increasing",
            True,
            "High recent news/trend signal velocity detected in research period.",
        )

    if news_count >= 1 and ("Forum" in source_types or "Industry Community" in source_types):
        return (
            "Emerging Topic",
            "Increasing",
            True,
            "Active community discussion combined with recent news coverage suggests an emerging low-saturation opportunity.",
        )

    if any(w in low for w in ("how to", "guide", "what is", "framework", "checklist", "best practices", "fundamentals", "explained")):
        return (
            "Evergreen Content",
            "Stable" if (news_count > 0 or academic_count > 0) else "Unavailable",
            False,
            "",
        )

    if "News" in source_types:
        return "Industry Update", "Increasing" if news_count >= 2 else "Stable", False, ""

    if academic_count > 0:
        return "Emerging Topic", "Stable", False, ""

    return "Evergreen Content", "Unavailable", False, ""


def _build_angle_expansions(niche: str, config: ResearchConfig) -> list[tuple[str, str]]:
    """Structured editorial angles used only if live feeds return fewer than target unique topics."""
    aud = config.target_audience.split(",")[0].strip() or "professionals"
    region = f" in {config.target_country}" if config.target_country != "Global" else ""
    return [
        (f"{niche} Implementation Roadmap for {aud}", "Evergreen Content"),
        (f"Common {niche} Mistakes and How to Avoid Them", "Evergreen Content"),
        (f"{niche} Cost Breakdown and ROI Calculator Framework", "Evergreen Content"),
        (f"Top {niche} Tools and Platforms Compared", "Trending Topic"),
        (f"How {niche} Is Transforming Operations{region}", "Industry Update"),
        (f"{niche} Security, Privacy, and Compliance Checklist", "Evergreen Content"),
        (f"{niche} Metrics and KPIs That Actually Matter", "Evergreen Content"),
        (f"Beginner to Advanced {niche} Workflow Guide", "Evergreen Content"),
        (f"{niche} Adoption Challenges for Growing Teams", "Emerging Topic"),
        (f"Future of {niche}: Key Shifts to Prepare For", "Trending Topic"),
        (f"Evaluating {niche} Vendors: Buyer Checklist", "Evergreen Content"),
        (f"{niche} Automation Playbook for Higher Efficiency", "Trending Topic"),
        (f"Data Quality and Governance in {niche}", "Industry Update"),
        (f"{niche} Case Studies and Practical Lessons Learned", "Evergreen Content"),
        (f"Building an In-House vs Outsourced {niche} Strategy", "Evergreen Content"),
        (f"{niche} Benchmarks and Performance Standards", "Industry Update"),
        (f"Integrating {niche} Into Existing Tech Stacks", "Evergreen Content"),
        (f"Training Teams for Successful {niche} Rollouts", "Evergreen Content"),
        (f"Measuring Long-Term Value from {niche} Investments", "Evergreen Content"),
        (f"Essential {niche} Glossary and Core Concepts Explained", "Evergreen Content"),
    ]


class TopicDiscoveryEngine:
    """Discovers, deduplicates, ranks, and classifies unique blog topics."""

    def discover(
        self, config: ResearchConfig, bundle: DiscoveryBundle
    ) -> list[DiscoveredTopicCandidate]:
        target = config.topic_count
        niche = config.effective_niche
        niche_tokens = token_set(niche)
        candidates: list[DiscoveredTopicCandidate] = []

        trends_titles = {normalize_text(t.title) for t in bundle.trend_items}

        def add_candidate(
            raw_title: str,
            evidence: list[CollectedItem],
            *,
            is_manual: bool = False,
            forced_classification: str | None = None,
            provenance_note: str = "",
        ) -> bool:
            cleaned = clean_topic_phrase(raw_title)
            if len(cleaned) < 6:
                return False
            for existing in candidates:
                if is_similar_topic(existing.topic, cleaned):
                    # Attach extra evidence to existing candidate instead of duplicating
                    existing.evidence_items.extend(evidence[:2])
                    return False

            source_types = {e.source_type for e in evidence}
            news_cnt = sum(1 for e in evidence if e.source_type == "News")
            acad_cnt = sum(1 for e in evidence if e.source_type == "Academic Publication")
            in_trends = any(
                is_similar_topic(cleaned, t_title, threshold=0.5) for t_title in trends_titles
            )

            t_class, t_dir, t_alert, t_reason = classify_topic(
                cleaned, source_types, in_trends, news_cnt, acad_cnt
            )
            if forced_classification:
                t_class = forced_classification

            # Compute evidence-based relevance score (0-100)
            cand_tokens = token_set(cleaned)
            niche_match = 1.0 if (niche_tokens & cand_tokens) else 0.55
            evidence_bonus = min(30.0, len(evidence) * 10.0)
            manual_bonus = 20.0 if is_manual else 0.0
            rel_score = round(min(98.0, (48.0 * niche_match) + evidence_bonus + manual_bonus), 1)

            primary_kw = extract_primary_keyword(cleaned, niche)
            evidence_summary = provenance_note or "; ".join(
                f"{e.source_name}: {e.title[:90]}" for e in evidence[:3]
            ) or f"Derived from configured niche '{niche}' (limited live feed coverage)."

            init_sources: list[SourceEvidence] = []
            seen_urls: set[str] = set()
            for item in evidence[:5]:
                if validate_url(item.url) and item.url not in seen_urls:
                    seen_urls.add(item.url)
                    init_sources.append(
                        SourceEvidence(
                            source_name=item.source_name or item.domain,
                            source_url=item.url,
                            source_type=item.source_type,
                            publication_date=item.published_at,
                            access_date=item.access_date,
                            relevant_findings=item.snippet[:280] or item.title,
                            evidence_quote=item.title,
                            reliability_assessment=(
                                "High"
                                if item.source_type in ("Academic Publication", "Authoritative Reference")
                                else "Medium"
                            ),
                        )
                    )

            candidates.append(
                DiscoveredTopicCandidate(
                    topic=cleaned,
                    primary_keyword=primary_kw,
                    category=config.industry_category or niche,
                    trend_classification=t_class,
                    trend_direction=t_dir,
                    trend_alert=t_alert,
                    trend_alert_reason=t_reason,
                    relevance_score=rel_score,
                    supporting_evidence=evidence_summary,
                    evidence_items=list(evidence),
                    initial_sources=init_sources,
                    is_manual_seed=is_manual,
                )
            )
            return True

        # 1. Manual seed topics first (for 'manual' and 'both' modes)
        if config.mode in ("manual", "both") and config.manual_topics:
            all_pool = bundle.news_items + bundle.forum_items + bundle.academic_items + bundle.wiki_items + bundle.serp_items
            for seed in config.manual_topics:
                seed_clean = seed.strip()
                if not seed_clean:
                    continue
                matched = [item for item in all_pool if token_set(seed_clean) & token_set(item.title)]
                add_candidate(
                    seed_clean,
                    matched[:4],
                    is_manual=True,
                    provenance_note=f"User-specified manual topic/keyword with {len(matched)} matching live signals.",
                )

        # 2. Automatic discovery from live collected signals (for 'automatic', 'both', or to top-up to target)
        if config.mode in ("automatic", "both") or len(candidates) < target:
            # News items (highest freshness)
            for item in bundle.news_items:
                if len(candidates) >= target + 8:
                    break
                add_candidate(item.title, [item])

            # Forum & industry discussions (high audience demand)
            for item in bundle.forum_items:
                if len(candidates) >= target + 12:
                    break
                add_candidate(item.title, [item])

            # Official SERP & Academic items
            for item in bundle.serp_items + bundle.academic_items:
                if len(candidates) >= target + 15:
                    break
                add_candidate(item.title, [item])

            # Real Autocomplete & Question suggestions (exact user search queries!)
            for q in bundle.question_suggestions + bundle.autocomplete_suggestions:
                if len(candidates) >= target + 18:
                    break
                q_clean = q.strip()
                if len(q_clean.split()) >= 3:
                    ev = CollectedItem(
                        title=q_clean.title(),
                        url=f"https://www.google.com/search?q={q_clean.replace(' ', '+')}",
                        snippet=f"Observed search suggestion query for '{niche}'.",
                        source_name="Search Autocomplete Suggestion",
                        source_type="Search Suggest",
                    )
                    add_candidate(q_clean.title(), [ev])

            # Relevant Google Trends RSS items matching niche
            for item in bundle.trend_items:
                if len(candidates) >= target + 20:
                    break
                if token_set(item.title) & niche_tokens:
                    add_candidate(f"{item.title}: {niche} Impact and Analysis", [item])

            # Authoritative Wikipedia entities
            for item in bundle.wiki_items:
                if len(candidates) >= target + 22:
                    break
                add_candidate(f"{item.title}: Complete Guide for {config.target_audience.split(',')[0].strip() or 'Readers'}", [item])

        # 3. Transparent structured expansion if live sources were restricted/offline so user still gets target count
        if len(candidates) < target:
            for angle_title, angle_class in _build_angle_expansions(niche, config):
                if len(candidates) >= target:
                    break
                ev = CollectedItem(
                    title=angle_title,
                    url=f"https://en.wikipedia.org/wiki/Special:Search?search={niche.replace(' ', '+')}",
                    snippet="Structured niche expansion topic (verify live SERP demand when external feeds are limited).",
                    source_name="Niche Topic Framework (Provisional)",
                    source_type="Editorial Seed",
                )
                add_candidate(
                    angle_title,
                    [ev],
                    forced_classification=angle_class,
                    provenance_note="Structured niche topic generated due to limited live feed volume; marked for editorial verification.",
                )

        # Rank: manual seeds preserved first, then by relevance + trend alert + evidence count
        candidates.sort(
            key=lambda c: (
                1 if c.is_manual_seed else 0,
                1 if c.trend_alert else 0,
                len(c.evidence_items),
                c.relevance_score,
            ),
            reverse=True,
        )
        return candidates[:target]
