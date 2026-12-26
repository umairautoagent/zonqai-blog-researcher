"""WordPress Content Calendar generator that sequences blogs by freshness, score, and cadence."""

from __future__ import annotations

from datetime import date, timedelta

from src.core.models import BlogResearchRecord, ContentCalendarEntry, ResearchConfig


FREQUENCY_INTERVAL_DAYS: dict[str, list[int]] = {
    "Daily": [1],
    "5 posts per week": [1, 1, 1, 1, 3],
    "3 posts per week": [2, 2, 3],
    "2 posts per week": [3, 4],
    "Weekly": [7],
    "Bi-weekly": [14],
}

URGENCY_WEIGHT: dict[str, int] = {
    "Breaking News": 30,
    "Trending Topic": 20,
    "Emerging Topic": 14,
    "Seasonal Topic": 12,
    "Industry Update": 10,
    "Evergreen Content": 0,
}


class ContentCalendarEngine:
    """Sequences all researched blogs into an actionable WordPress publishing calendar."""

    def build_calendar(
        self,
        blogs: list[BlogResearchRecord],
        config: ResearchConfig,
        start_date: date | None = None,
    ) -> list[ContentCalendarEntry]:
        if not blogs:
            return []

        base_date = start_date or (date.today() + timedelta(days=2))
        intervals = FREQUENCY_INTERVAL_DAYS.get(config.publishing_frequency, [2, 2, 3])

        ranked = sorted(
            blogs,
            key=lambda b: (
                URGENCY_WEIGHT.get(b.trend_classification, 0) + b.opportunity_score.total_score,
                b.relevance_score,
            ),
            reverse=True,
        )

        entries: list[ContentCalendarEntry] = []
        current_date = base_date
        for idx, blog in enumerate(ranked, start=1):
            pub_date_str = current_date.strftime("%Y-%m-%d")
            blog.publication_priority = idx
            blog.suggested_publish_date = pub_date_str

            notes_parts = [
                f"{blog.trend_classification} ({blog.trend_direction})",
                f"Score: {blog.opportunity_score.total_score}/100"
                + (" [Provisional]" if blog.opportunity_score.is_provisional else ""),
            ]
            if blog.trend_alert:
                notes_parts.append("TRENDING ALERT: Prioritize early editorial turnaround.")
            notes_parts.append("Requires human fact-check & manual WordPress approval.")

            entries.append(
                ContentCalendarEntry(
                    blog_id=blog.blog_id,
                    recommended_title=blog.recommended_title,
                    category=blog.blog_category,
                    suggested_publication_date=pub_date_str,
                    priority=blog.priority,
                    publishing_sequence=idx,
                    wordpress_type=blog.wordpress_readiness.content_object_type,
                    status="Planned (Awaiting Approval)",
                    notes=" | ".join(notes_parts),
                )
            )
            step_days = intervals[(idx - 1) % len(intervals)]
            current_date = current_date + timedelta(days=step_days)

        return entries
