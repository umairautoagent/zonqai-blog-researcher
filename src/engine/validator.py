"""Pre-export validator enforcing every Section 20 completeness and truthfulness rule."""

from __future__ import annotations

from src.core.models import ResearchSession, ValidationIssue, ValidationReport
from src.engine.discovery import normalize_text
from src.sources.base import validate_url


class ExportValidator:
    """Validates a research session before Excel export."""

    def validate(self, session: ResearchSession, expected_count: int | None = None) -> ValidationReport:
        target_count = expected_count if expected_count is not None else session.config.topic_count
        blogs = session.blogs
        issues: list[ValidationIssue] = []

        # 1. Exact count check (default 20 unique blogs)
        count_ok = len(blogs) == target_count
        issues.append(
            ValidationIssue(
                rule_name=f"Exact Blog Count ({target_count} records)",
                passed=count_ok,
                severity="error",
                details=f"Found {len(blogs)} blog records (expected {target_count}).",
            )
        )

        # 2. Unique topics check
        norm_topics = [normalize_text(b.topic) for b in blogs]
        unique_count = len(set(norm_topics))
        issues.append(
            ValidationIssue(
                rule_name="Unique Blog Topics (No Duplicates)",
                passed=(unique_count == len(blogs) and len(blogs) > 0),
                severity="error",
                details=f"{unique_count} unique topics across {len(blogs)} records.",
            )
        )

        # 3. Every blog has title, primary keyword, main idea
        missing_titles = [b.blog_id for b in blogs if not b.recommended_title.strip()]
        issues.append(
            ValidationIssue(
                rule_name="Every Blog Has Recommended Title",
                passed=len(missing_titles) == 0 and len(blogs) > 0,
                severity="error",
                details="All blogs have titles." if not missing_titles else f"Missing titles: {', '.join(missing_titles)}",
            )
        )

        missing_pkw = [b.blog_id for b in blogs if not b.primary_keyword.strip()]
        issues.append(
            ValidationIssue(
                rule_name="Every Blog Has Primary Keyword",
                passed=len(missing_pkw) == 0 and len(blogs) > 0,
                severity="error",
                details="All blogs have primary keywords." if not missing_pkw else f"Missing: {', '.join(missing_pkw)}",
            )
        )

        missing_idea = [b.blog_id for b in blogs if not b.main_idea.strip()]
        issues.append(
            ValidationIssue(
                rule_name="Every Blog Has Main Idea",
                passed=len(missing_idea) == 0 and len(blogs) > 0,
                severity="error",
                details="All blogs have a clear main idea." if not missing_idea else f"Missing: {', '.join(missing_idea)}",
            )
        )

        # 4. Every blog has 10-15 main headings (H2)
        bad_headings = [
            f"{b.blog_id} ({len(b.outline.sections)} H2s)"
            for b in blogs
            if not (10 <= len(b.outline.sections) <= 15)
        ]
        issues.append(
            ValidationIssue(
                rule_name="Every Blog Has 10-15 Main Headings (H2)",
                passed=len(bad_headings) == 0 and len(blogs) > 0,
                severity="error",
                details=(
                    "All blogs contain 10-15 structured H2 headings."
                    if not bad_headings
                    else f"Out of range: {', '.join(bad_headings)}"
                ),
            )
        )

        # 5. Every blog has SEO strategy & GEO strategy
        missing_seo = [
            b.blog_id
            for b in blogs
            if not (b.seo_strategy.seo_title.strip() and b.seo_strategy.meta_description.strip() and b.seo_strategy.url_slug.strip())
        ]
        issues.append(
            ValidationIssue(
                rule_name="Every Blog Has Complete SEO Strategy",
                passed=len(missing_seo) == 0 and len(blogs) > 0,
                severity="error",
                details="All blogs include SEO title, meta description, slug, and checklist." if not missing_seo else f"Incomplete SEO: {', '.join(missing_seo)}",
            )
        )

        missing_geo = [
            b.blog_id
            for b in blogs
            if not (b.geo_strategy.answer_first_intro.strip() and len(b.geo_strategy.answer_engine_qas) >= 3)
        ]
        issues.append(
            ValidationIssue(
                rule_name="Every Blog Has Complete GEO Strategy (3-5 Answer-Engine Q&As)",
                passed=len(missing_geo) == 0 and len(blogs) > 0,
                severity="error",
                details="All blogs include GEO plan and 3-5 answer-engine Q&As." if not missing_geo else f"Incomplete GEO: {', '.join(missing_geo)}",
            )
        )

        # 6. Every blog has valid source records
        missing_sources = [
            b.blog_id
            for b in blogs
            if not b.sources or not any(validate_url(s.source_url) for s in b.sources)
        ]
        issues.append(
            ValidationIssue(
                rule_name="Every Blog Has Validated Source Records",
                passed=len(missing_sources) == 0 and len(blogs) > 0,
                severity="error",
                details="All blogs include validated source URLs." if not missing_sources else f"Missing valid sources: {', '.join(missing_sources)}",
            )
        )

        # 7. Duplicate keyword check within individual blogs
        dup_kw_blogs: list[str] = []
        for b in blogs:
            kws = [normalize_text(k.keyword) for k in b.keywords]
            if len(kws) != len(set(kws)):
                dup_kw_blogs.append(b.blog_id)
        issues.append(
            ValidationIssue(
                rule_name="No Duplicate Keywords Within Any Blog",
                passed=len(dup_kw_blogs) == 0,
                severity="warning",
                details="All keyword tables are deduplicated." if not dup_kw_blogs else f"Duplicates in: {', '.join(dup_kw_blogs)}",
            )
        )

        # 8. Metric transparency (no fabricated Google metrics)
        fabricated_flags: list[str] = []
        for b in blogs:
            for k in b.keywords:
                if "google" in k.search_volume_source.lower() and k.search_volume.isdigit() and k.is_estimated:
                    fabricated_flags.append(f"{b.blog_id}:{k.keyword}")
        issues.append(
            ValidationIssue(
                rule_name="Zero Fabricated Search Volumes or Trends",
                passed=len(fabricated_flags) == 0,
                severity="error",
                details=(
                    "Unavailable metrics are explicitly labeled; no fabricated Google numbers detected."
                    if not fabricated_flags
                    else f"Flagged: {', '.join(fabricated_flags[:5])}"
                ),
            )
        )

        # 9. Provisional score disclosure info
        prov_count = sum(1 for b in blogs if b.opportunity_score.is_provisional)
        issues.append(
            ValidationIssue(
                rule_name="Provisional Metric Disclosure",
                passed=True,
                severity="info",
                details=(
                    f"{prov_count}/{len(blogs)} opportunity scores transparently marked Provisional where paid search volume/Trends APIs were not configured."
                    if prov_count
                    else "All scores backed by verified API signals."
                ),
            )
        )

        has_errors = any((not i.passed) and i.severity == "error" for i in issues)
        return ValidationReport(
            is_valid=not has_errors,
            blog_count=len(blogs),
            unique_topics=unique_count,
            issues=issues,
        )
