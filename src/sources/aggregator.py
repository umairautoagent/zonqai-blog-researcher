"""Aggregates all enabled research sources and tracks live source health/availability."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.core.config import SettingsManager
from src.core.logging_utils import get_logger
from src.core.models import ResearchConfig, SourceHealthRecord
from src.sources.base import CollectedItem, CompliantHttpClient
from src.sources.google_sources import (
    GoogleAutocompleteSource,
    GoogleNewsRSSSource,
    GoogleTrendsSource,
    OptionalOfficialSERPSource,
)
from src.sources.secondary_sources import (
    BingAutocompleteSource,
    BingNewsRSSSource,
    HackerNewsSource,
    OpenAlexSource,
    RedditSource,
    WikipediaSource,
    YouTubeSource,
)
from src.sources.web_extractor import CompliantWebExtractor

logger = get_logger("sources.aggregator")


@dataclass
class DiscoveryBundle:
    """All real evidence gathered across enabled sources for a research run."""

    news_items: list[CollectedItem] = field(default_factory=list)
    trend_items: list[CollectedItem] = field(default_factory=list)
    autocomplete_suggestions: list[str] = field(default_factory=list)
    question_suggestions: list[str] = field(default_factory=list)
    forum_items: list[CollectedItem] = field(default_factory=list)
    academic_items: list[CollectedItem] = field(default_factory=list)
    wiki_items: list[CollectedItem] = field(default_factory=list)
    video_items: list[CollectedItem] = field(default_factory=list)
    serp_items: list[CollectedItem] = field(default_factory=list)
    health_records: list[SourceHealthRecord] = field(default_factory=list)


class ResearchSourceAggregator:
    """Coordinates compliant primary and secondary sources with transparent availability reporting."""

    def __init__(self, settings_manager: SettingsManager) -> None:
        src_cfg = settings_manager.settings.sources
        self.http = CompliantHttpClient(
            respect_robots_txt=src_cfg.respect_robots_txt,
            delay_seconds=src_cfg.request_delay_seconds,
            timeout_seconds=src_cfg.request_timeout_seconds,
            max_retries=src_cfg.max_retries,
        )
        secrets = settings_manager.secrets
        self.google_news = GoogleNewsRSSSource(self.http)
        self.google_auto = GoogleAutocompleteSource(self.http)
        self.google_trends = GoogleTrendsSource(
            self.http, serpapi_key=secrets.get_secret("serpapi_key")
        )
        self.official_serp = OptionalOfficialSERPSource(
            self.http,
            serpapi_key=secrets.get_secret("serpapi_key"),
            google_cse_key=secrets.get_secret("google_cse_api_key"),
            google_cse_cx=secrets.get_secret("google_cse_cx"),
        )
        self.bing_news = BingNewsRSSSource(
            self.http, bing_api_key=secrets.get_secret("bing_search_api_key")
        )
        self.bing_auto = BingAutocompleteSource(self.http)
        self.reddit = RedditSource(self.http)
        self.wikipedia = WikipediaSource(self.http)
        self.hackernews = HackerNewsSource(self.http)
        self.openalex = OpenAlexSource(self.http)
        self.youtube = YouTubeSource(
            self.http, youtube_api_key=secrets.get_secret("youtube_api_key")
        )
        self.web_extractor = CompliantWebExtractor(
            self.http, use_playwright_fallback=src_cfg.use_playwright_fallback
        )

    def close(self) -> None:
        self.http.close()

    def collect_niche_landscape(self, config: ResearchConfig) -> DiscoveryBundle:
        """Gather broad real-world discovery evidence across all enabled sources."""
        bundle = DiscoveryBundle()
        enabled = set(config.enabled_sources)
        niche = config.effective_niche
        region_hint = f" {config.target_region}" if config.target_region.strip() else ""
        base_query = f"{niche}{region_hint}".strip()

        # Build diverse discovery queries tailored to niche + audience + content type
        discovery_queries = [
            base_query,
            f"{niche} trends 2026",
            f"{niche} guide best practices",
            f"{niche} tools software strategy",
        ]
        if config.manual_topics:
            for mt in config.manual_topics[:6]:
                if mt.strip() and mt.strip() not in discovery_queries:
                    discovery_queries.append(mt.strip())

        # 1. Google News RSS
        if "google_news" in enabled:
            all_gn: list[CollectedItem] = []
            errs: list[str] = []
            for q in discovery_queries[:4]:
                items, err = self.google_news.search(
                    q, country=config.target_country, period=config.research_period, limit=14
                )
                all_gn.extend(items)
                if err:
                    errs.append(err)
            bundle.news_items.extend(all_gn)
            bundle.health_records.append(
                SourceHealthRecord(
                    source_id="google_news",
                    source_name="Google News RSS",
                    status="Available" if all_gn else "Unavailable",
                    items_collected=len(all_gn),
                    message="" if all_gn else "; ".join(set(errs)) or "No items returned",
                )
            )
        else:
            bundle.health_records.append(
                SourceHealthRecord(source_id="google_news", source_name="Google News RSS", status="Disabled")
            )

        # 2. Google Autocomplete
        if "google_autocomplete" in enabled:
            exp, err = self.google_auto.expand_topic_queries(niche, country=config.target_country)
            sug_all = exp["general"] + exp["comparisons"]
            q_all = exp["questions"]
            bundle.autocomplete_suggestions.extend(sug_all)
            bundle.question_suggestions.extend(q_all)
            total = len(sug_all) + len(q_all)
            bundle.health_records.append(
                SourceHealthRecord(
                    source_id="google_autocomplete",
                    source_name="Google Autocomplete & Questions",
                    status="Available" if total > 0 else "Unavailable",
                    items_collected=total,
                    message="" if total > 0 else err,
                )
            )
        else:
            bundle.health_records.append(
                SourceHealthRecord(
                    source_id="google_autocomplete",
                    source_name="Google Autocomplete & Questions",
                    status="Disabled",
                )
            )

        # 3. Google Trends RSS
        if "google_trends" in enabled:
            tr_items, tr_err = self.google_trends.fetch_trending_rss(country=config.target_country)
            bundle.trend_items.extend(tr_items)
            bundle.health_records.append(
                SourceHealthRecord(
                    source_id="google_trends",
                    source_name="Google Trends RSS",
                    status="Available" if tr_items else "Unavailable",
                    items_collected=len(tr_items),
                    message=(
                        "Daily Trends RSS active (exact interest scores require SerpAPI)"
                        if tr_items
                        else tr_err
                    ),
                )
            )
        else:
            bundle.health_records.append(
                SourceHealthRecord(source_id="google_trends", source_name="Google Trends RSS", status="Disabled")
            )

        # 4. Bing News RSS
        if "bing_news" in enabled:
            all_bn: list[CollectedItem] = []
            b_err = ""
            for q in discovery_queries[:3]:
                items, err = self.bing_news.search(q, limit=12)
                all_bn.extend(items)
                if err:
                    b_err = err
            bundle.news_items.extend(all_bn)
            bundle.health_records.append(
                SourceHealthRecord(
                    source_id="bing_news",
                    source_name="Bing News RSS",
                    status="Available" if all_bn else "Unavailable",
                    items_collected=len(all_bn),
                    message="" if all_bn else b_err,
                )
            )

        # 5. Bing Autocomplete
        if "bing_autocomplete" in enabled:
            b_sugs, ba_err = self.bing_auto.suggest(niche)
            bundle.autocomplete_suggestions.extend(b_sugs)
            bundle.health_records.append(
                SourceHealthRecord(
                    source_id="bing_autocomplete",
                    source_name="Bing Autocomplete",
                    status="Available" if b_sugs else "Unavailable",
                    items_collected=len(b_sugs),
                    message="" if b_sugs else ba_err,
                )
            )

        # 6. Reddit
        if "reddit" in enabled:
            rd_items, rd_err = self.reddit.search(niche, period=config.research_period, limit=12)
            bundle.forum_items.extend(rd_items)
            bundle.health_records.append(
                SourceHealthRecord(
                    source_id="reddit",
                    source_name="Reddit Discussions",
                    status="Available" if rd_items else "Unavailable",
                    items_collected=len(rd_items),
                    message="" if rd_items else rd_err,
                )
            )

        # 7. Wikipedia
        if "wikipedia" in enabled:
            wk_items, wk_err = self.wikipedia.search_entities(niche, limit=10)
            bundle.wiki_items.extend(wk_items)
            bundle.health_records.append(
                SourceHealthRecord(
                    source_id="wikipedia",
                    source_name="Wikipedia / Semantic Entities",
                    status="Available" if wk_items else "Unavailable",
                    items_collected=len(wk_items),
                    message="" if wk_items else wk_err,
                )
            )

        # 8. Hacker News
        if "hackernews" in enabled:
            hn_items, hn_err = self.hackernews.search(niche, limit=12)
            bundle.forum_items.extend(hn_items)
            bundle.health_records.append(
                SourceHealthRecord(
                    source_id="hackernews",
                    source_name="Hacker News (Algolia API)",
                    status="Available" if hn_items else "Unavailable",
                    items_collected=len(hn_items),
                    message="" if hn_items else hn_err,
                )
            )

        # 9. OpenAlex Scholarly Publications
        if "openalex" in enabled:
            oa_items, oa_err = self.openalex.search(niche, limit=10)
            bundle.academic_items.extend(oa_items)
            bundle.health_records.append(
                SourceHealthRecord(
                    source_id="openalex",
                    source_name="OpenAlex Scholarly Publications",
                    status="Available" if oa_items else "Unavailable",
                    items_collected=len(oa_items),
                    message="" if oa_items else oa_err,
                )
            )

        # 10. YouTube
        if "youtube" in enabled:
            yt_items, yt_sugs, yt_err = self.youtube.search(niche, limit=8)
            bundle.video_items.extend(yt_items)
            bundle.autocomplete_suggestions.extend(yt_sugs)
            total_yt = len(yt_items) + len(yt_sugs)
            bundle.health_records.append(
                SourceHealthRecord(
                    source_id="youtube",
                    source_name="YouTube Search / Suggestions",
                    status="Available" if total_yt > 0 else "Unavailable",
                    items_collected=total_yt,
                    message="" if total_yt > 0 else yt_err,
                )
            )

        # 11. Official SERP API (optional)
        if "web_serp" in enabled:
            if self.official_serp.is_configured:
                serp_items, extras, serp_err = self.official_serp.search(
                    base_query, country=config.target_country, num=8
                )
                bundle.serp_items.extend(serp_items)
                bundle.question_suggestions.extend(extras.get("paa", []))
                bundle.autocomplete_suggestions.extend(extras.get("related", []))
                bundle.health_records.append(
                    SourceHealthRecord(
                        source_id="web_serp",
                        source_name="Official SERP API",
                        status="Available" if serp_items else "Unavailable",
                        items_collected=len(serp_items),
                        message="" if serp_items else serp_err,
                    )
                )
            else:
                bundle.health_records.append(
                    SourceHealthRecord(
                        source_id="web_serp",
                        source_name="Official SERP API (Optional)",
                        status="Partial",
                        items_collected=0,
                        message="No SerpAPI/Google CSE key configured; using public RSS + HTML competitor extractor.",
                    )
                )

        return bundle

    def collect_topic_evidence(
        self,
        topic_query: str,
        config: ResearchConfig,
    ) -> dict[str, object]:
        """Collect focused evidence (autocomplete, news, academic, competitor URLs) for a single topic."""
        enabled = set(config.enabled_sources)
        suggestions: list[str] = []
        questions: list[str] = []
        competitor_candidates: list[CollectedItem] = []
        sources: list[CollectedItem] = []
        trend_info: dict[str, object] | None = None

        if "google_autocomplete" in enabled:
            s_base, _ = self.google_auto.suggest(topic_query, country=config.target_country)
            suggestions.extend(s_base)
            s_how, _ = self.google_auto.suggest(f"how to {topic_query}", country=config.target_country)
            s_what, _ = self.google_auto.suggest(f"what is {topic_query}", country=config.target_country)
            questions.extend(s_how + s_what)

        if "bing_autocomplete" in enabled:
            b_sugs, _ = self.bing_auto.suggest(topic_query)
            suggestions.extend(b_sugs)

        if "web_serp" in enabled and self.official_serp.is_configured:
            serp_items, extras, _ = self.official_serp.search(
                topic_query, country=config.target_country, num=8
            )
            competitor_candidates.extend(serp_items)
            sources.extend(serp_items)
            questions.extend(extras.get("paa", []))
            suggestions.extend(extras.get("related", []))

        if "bing_news" in enabled:
            bn_items, _ = self.bing_news.search(topic_query, limit=6)
            competitor_candidates.extend(bn_items)
            sources.extend(bn_items)

        if "google_news" in enabled:
            gn_items, _ = self.google_news.search(
                topic_query, country=config.target_country, period=config.research_period, limit=6
            )
            sources.extend(gn_items)
            if len(competitor_candidates) < 6:
                competitor_candidates.extend(gn_items)

        if "wikipedia" in enabled:
            wk_items, _ = self.wikipedia.search_entities(topic_query, limit=4)
            sources.extend(wk_items)

        if "openalex" in enabled:
            oa_items, _ = self.openalex.search(topic_query, limit=3)
            sources.extend(oa_items)

        if "google_trends" in enabled and self.google_trends.serpapi_key:
            tr, _ = self.google_trends.query_serpapi_interest(
                topic_query, country=config.target_country
            )
            trend_info = tr

        return {
            "suggestions": suggestions,
            "questions": questions,
            "competitor_candidates": competitor_candidates,
            "sources": sources,
            "trend_info": trend_info,
        }
