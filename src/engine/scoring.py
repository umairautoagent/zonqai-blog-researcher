"""Transparent 0-100 Content Opportunity Scoring engine with Provisional status tracking."""

from __future__ import annotations

from src.core.constants import METRIC_UNAVAILABLE, PRIORITY_BANDS
from src.core.models import (
    CompetitorRecord,
    KeywordRecord,
    OpportunityScoreBreakdown,
    ResearchConfig,
)
from src.engine.discovery import DiscoveredTopicCandidate


def priority_from_score(score: float) -> str:
    for threshold, label in PRIORITY_BANDS:
        if score >= threshold:
            return label
    return "Low Priority"


class OpportunityScoringEngine:
    """Computes transparent 0-100 scores across the 7 required dimensions.

    Weighting (total 100):
    - Search demand: 20 pts
    - Trend momentum: 15 pts
    - Search intent relevance: 15 pts
    - Competition opportunity: 15 pts
    - Content gap opportunity: 15 pts
    - Business/audience relevance: 10 pts
    - Evergreen potential: 10 pts

    Marks scores as Provisional whenever verified numeric volume / Trends / full SERP data
    is unavailable and avoids inflating unsupported components.
    """

    def score(
        self,
        candidate: DiscoveredTopicCandidate,
        config: ResearchConfig,
        keywords: list[KeywordRecord],
        competitors: list[CompetitorRecord],
        has_verified_trend_series: bool = False,
    ) -> OpportunityScoreBreakdown:
        missing_notes: list[str] = []

        # 1. Search demand (max 20)
        primary_kw_rec = next((k for k in keywords if k.keyword_type == "Primary"), None)
        has_verified_volume = bool(
            primary_kw_rec and primary_kw_rec.search_volume != METRIC_UNAVAILABLE
        )
        real_suggest_signals = sum(
            1
            for k in keywords
            if "Autocomplete" in k.search_volume_source or "PAA" in k.search_volume_source
        )
        if has_verified_volume:
            search_demand = 17.0
        else:
            missing_notes.append("Verified numeric search volume API unavailable (scored conservatively via autocomplete/evidence signals).")
            # Conservative cap at 14/20 when verified numeric volume is missing
            search_demand = round(min(14.0, 8.0 + min(6.0, real_suggest_signals * 0.45)), 1)

        # 2. Trend momentum (max 15)
        if candidate.trend_direction == "Increasing":
            trend_momentum = 14.0 if has_verified_trend_series else 12.5
        elif candidate.trend_direction == "Stable":
            trend_momentum = 10.5 if has_verified_trend_series else 9.5
        elif candidate.trend_direction == "Decreasing":
            trend_momentum = 5.5
        else:
            missing_notes.append("Live Google Trends time-series unavailable (neutral provisional momentum assigned).")
            trend_momentum = 8.0

        if not has_verified_trend_series and "Google Trends" not in " ".join(missing_notes):
            missing_notes.append("Google Trends timeseries API not configured (momentum inferred from observed news/feed velocity).")

        # 3. Search intent relevance (max 15)
        target_intent = config.target_search_intent.lower()
        kw_intents = [k.search_intent.lower() for k in keywords]
        match_ratio = sum(1 for i in kw_intents if i == target_intent) / max(1, len(kw_intents))
        intent_relevance = round(min(15.0, 10.0 + (5.0 * match_ratio)), 1)

        # 4. Competition opportunity (max 15)
        accessible_comps = [c for c in competitors if c.access_status == "Accessible"]
        comprehensive_comps = sum(1 for c in accessible_comps if c.content_depth == "Comprehensive")
        shallow_comps = sum(1 for c in competitors if c.content_depth in ("Shallow", "Unavailable"))
        if not competitors:
            missing_notes.append("No accessible SERP competitors retrieved (conservative competition score assigned).")
            competition_opp = 8.5
        elif comprehensive_comps >= 3:
            competition_opp = 7.5
        elif shallow_comps >= max(1, len(competitors) // 2):
            competition_opp = 13.5
        else:
            competition_opp = 11.0

        # 5. Content gap opportunity (max 15)
        missing_faq = sum(1 for c in competitors if "faq" in c.missing_information.lower())
        missing_stats = sum(1 for c in competitors if "statistic" in c.missing_information.lower())
        if competitors:
            gap_opp = round(
                min(15.0, 9.5 + (2.5 if missing_faq > 0 else 0.0) + (2.0 if missing_stats > 0 else 0.0) + (1.0 if shallow_comps > 0 else 0.0)),
                1,
            )
        else:
            gap_opp = 9.0

        # 6. Business / audience relevance (max 10)
        rel_norm = max(0.0, min(1.0, candidate.relevance_score / 100.0))
        audience_rel = round(min(10.0, 5.5 + (4.5 * rel_norm)), 1)

        # 7. Evergreen potential (max 10)
        cls_map = {
            "Evergreen Content": 9.5,
            "Emerging Topic": 8.5,
            "Trending Topic": 7.5,
            "Industry Update": 7.0,
            "Seasonal Topic": 6.5,
            "Breaking News": 4.5,
        }
        evergreen_pot = cls_map.get(candidate.trend_classification, 7.0)

        total = round(
            search_demand
            + trend_momentum
            + intent_relevance
            + competition_opp
            + gap_opp
            + audience_rel
            + evergreen_pot,
            1,
        )
        total = max(0.0, min(100.0, total))
        is_provisional = len(missing_notes) > 0
        priority = priority_from_score(total)

        methodology = (
            f"Weighted 0-100 score = Demand({search_demand}/20) + Momentum({trend_momentum}/15) + "
            f"Intent({intent_relevance}/15) + Competition({competition_opp}/15) + Gap({gap_opp}/15) + "
            f"Audience({audience_rel}/10) + Evergreen({evergreen_pot}/10) = {total}/100. "
            + ("Marked PROVISIONAL because some external paid/API metrics were unavailable." if is_provisional else "All primary signals verified.")
        )

        return OpportunityScoreBreakdown(
            search_demand_score=search_demand,
            trend_momentum_score=trend_momentum,
            search_intent_relevance_score=intent_relevance,
            competition_opportunity_score=competition_opp,
            content_gap_opportunity_score=gap_opp,
            audience_relevance_score=audience_rel,
            evergreen_potential_score=evergreen_pot,
            total_score=total,
            priority_label=priority,
            is_provisional=is_provisional,
            missing_metrics_notes=missing_notes,
            methodology_explanation=methodology,
        )
