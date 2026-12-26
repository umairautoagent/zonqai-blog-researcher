"""Competitor SERP analysis and Competitor Content Gap Finder."""

from __future__ import annotations

from src.core.models import CompetitorRecord
from src.sources.base import CollectedItem, extract_domain, validate_url
from src.sources.web_extractor import CompliantWebExtractor


class CompetitorAnalysisEngine:
    """Inspects 5-10 accessible SERP/news competitors and identifies actionable content gaps."""

    def __init__(self, extractor: CompliantWebExtractor) -> None:
        self.extractor = extractor

    def analyze_competitors(
        self,
        blog_id: str,
        topic: str,
        candidates: list[CollectedItem],
        max_competitors: int = 7,
        max_live_fetches: int = 3,
    ) -> tuple[list[CompetitorRecord], str, str]:
        """Returns (competitor_records, content_gap_summary, competition_level)."""
        records: list[CompetitorRecord] = []
        seen_domains: set[str] = set()
        live_fetches = 0

        for item in candidates:
            if len(records) >= max_competitors:
                break
            if not validate_url(item.url):
                continue
            domain = item.domain or extract_domain(item.url)
            if not domain or domain in seen_domains:
                continue
            seen_domains.add(domain)

            # Live HTML inspect top accessible pages (staying fast & polite!)
            if live_fetches < max_live_fetches and "news.google.com" not in domain:
                live_fetches += 1
                info = self.extractor.inspect_url(item.url)
            else:
                info = None

            if info and info.access_status == "Accessible" and info.word_count > 80:
                depth = (
                    "Comprehensive"
                    if info.word_count >= 1600 and len(info.headings) >= 6
                    else "Medium"
                    if info.word_count >= 700
                    else "Shallow"
                )
                strengths_parts = []
                weaknesses_parts = []
                missing_parts = []

                if info.word_count >= 1400:
                    strengths_parts.append(f"Solid article depth (~{info.word_count} words)")
                else:
                    weaknesses_parts.append(f"Limited depth (~{info.word_count} words observed)")

                if len(info.headings) >= 5:
                    strengths_parts.append(f"Structured with {len(info.headings)} headings")
                else:
                    weaknesses_parts.append("Sparse heading hierarchy")

                if info.has_table_or_list:
                    strengths_parts.append("Uses scannable lists/tables")
                else:
                    missing_parts.append("No structured comparison tables or checklists")

                if info.has_faq:
                    strengths_parts.append("Includes FAQ section")
                else:
                    missing_parts.append("Missing dedicated FAQ / AEO Q&A block")

                if info.has_stats_numbers:
                    strengths_parts.append("References quantitative percentages/figures")
                else:
                    missing_parts.append("Lacks cited statistics and empirical benchmarks")

                if info.published_date == "Not Disclosed":
                    missing_parts.append("No visible publication/update timestamp (hurts E-E-A-T)")

                records.append(
                    CompetitorRecord(
                        blog_id=blog_id,
                        website_name=domain,
                        page_title=(info.title or item.title)[:160],
                        page_url=item.url,
                        content_type=info.content_type,
                        main_topic_coverage=(
                            ", ".join(info.headings[:5]) if info.headings else item.snippet[:200] or item.title
                        ),
                        content_strengths="; ".join(strengths_parts) or "Accessible topical coverage",
                        content_weaknesses="; ".join(weaknesses_parts) or "Standard coverage without unique angle",
                        missing_information="; ".join(missing_parts) or "Deeper implementation examples & GEO answer blocks",
                        content_depth=depth,
                        word_count_observed=info.word_count,
                        headings_observed=info.headings[:10],
                        publication_update_date=info.published_date,
                        access_status="Accessible",
                    )
                )
            else:
                access_status = info.access_status if info else "Snippet Only"
                records.append(
                    CompetitorRecord(
                        blog_id=blog_id,
                        website_name=domain,
                        page_title=item.title[:160],
                        page_url=item.url,
                        content_type=item.source_type or "Article",
                        main_topic_coverage=(item.snippet or item.title)[:240],
                        content_strengths=f"Indexed in {item.source_name or 'public search feed'}",
                        content_weaknesses=(
                            f"Full HTML not extracted ({info.error_reason})"
                            if info and info.error_reason
                            else "Analyzed from public feed snippet (surface-level news/summary coverage)"
                        ),
                        missing_information="Practical step-by-step framework, GEO direct-answer summary, FAQs, and original examples",
                        content_depth="Shallow" if item.source_type == "News" else "Unavailable",
                        word_count_observed=0,
                        headings_observed=[],
                        publication_update_date=item.published_at or "Not Disclosed",
                        access_status=access_status,
                    )
                )

        # Competitor Content Gap Finder synthesis
        accessible = [r for r in records if r.access_status == "Accessible"]
        missing_faq = sum(1 for r in records if "faq" in r.missing_information.lower())
        missing_stats = sum(1 for r in records if "statistic" in r.missing_information.lower())
        shallow_cnt = sum(1 for r in records if r.content_depth in ("Shallow", "Unavailable"))
        comp_depth_cnt = sum(1 for r in accessible if r.content_depth == "Comprehensive")

        gaps: list[str] = []
        if shallow_cnt >= max(1, len(records) // 2):
            gaps.append("Most observed results are brief news summaries or surface-level articles rather than comprehensive guides")
        if missing_faq >= max(1, len(records) // 2):
            gaps.append("Competitors rarely provide structured FAQ and direct-answer GEO/AEO blocks")
        if missing_stats >= 1:
            gaps.append("Limited cited primary statistics, decision tables, and implementation checklists")
        if not gaps:
            gaps.append("Existing articles cover fundamentals but lack fresh 2026 updates, practical walkthroughs, and original comparative analysis")

        gap_summary = (
            f"Analyzed {len(records)} competitor results ({len(accessible)} full HTML inspected). "
            f"Key gaps for '{topic}': " + "; ".join(gaps) + "."
            if records
            else f"No accessible competitor URLs were retrieved for '{topic}'; manual SERP spot-check recommended."
        )

        if not records:
            comp_level = "Unknown (No SERP Results Retrieved)"
        elif comp_depth_cnt >= 3:
            comp_level = "High (Multiple Comprehensive Competitors)"
        elif comp_depth_cnt >= 1 or len(records) >= 5:
            comp_level = "Medium (Observed SERP)"
        else:
            comp_level = "Low to Medium (Mostly Brief/News Coverage)"

        return records, gap_summary, comp_level
