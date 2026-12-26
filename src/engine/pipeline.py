"""Resumable multi-stage research orchestrator with pause/resume/cancel & incremental SQLite saving."""

from __future__ import annotations

import threading
import time
import uuid
from typing import Callable

from src.ai.providers import build_ai_provider
from src.core.config import SettingsManager
from src.core.logging_utils import get_logger
from src.core.models import BlogResearchRecord, ResearchConfig, ResearchSession, utc_now_iso
from src.engine.calendar import ContentCalendarEngine
from src.engine.competitors import CompetitorAnalysisEngine
from src.engine.discovery import DiscoveredTopicCandidate, TopicDiscoveryEngine
from src.engine.keywords import KeywordResearchEngine
from src.engine.outline import BlogOutlineEngine
from src.engine.scoring import OpportunityScoringEngine
from src.engine.strategy import StrategyEngine
from src.sources.aggregator import ResearchSourceAggregator
from src.storage.database import ResearchDatabase

logger = get_logger("engine.pipeline")

ProgressCallback = Callable[[int, str, str], None]  # (percent, stage_name, log_message)


class PipelineCancelled(Exception):
    """Raised when the user cancels an active research run."""


class ResearchPipeline:
    """Executes end-to-end blog research across all stages with live progress and crash recovery."""

    def __init__(
        self,
        settings_manager: SettingsManager,
        database: ResearchDatabase,
    ) -> None:
        self.settings_manager = settings_manager
        self.db = database
        self._pause_event = threading.Event()
        self._pause_event.set()  # set = running, cleared = paused
        self._cancel_event = threading.Event()

    def pause(self) -> None:
        self._pause_event.clear()

    def resume(self) -> None:
        self._pause_event.set()

    def cancel(self) -> None:
        self._cancel_event.set()
        self._pause_event.set()

    @property
    def is_paused(self) -> bool:
        return not self._pause_event.is_set()

    def _check_control(
        self,
        session: ResearchSession,
        on_progress: ProgressCallback | None,
    ) -> None:
        if self._cancel_event.is_set():
            raise PipelineCancelled("Research cancelled by user.")
        if not self._pause_event.is_set():
            session.status = "Paused"
            self.db.save_session(session)
            if on_progress:
                on_progress(session.progress_percent, "Paused", "Research paused and progress saved to SQLite.")
            while not self._pause_event.is_set():
                if self._cancel_event.is_set():
                    raise PipelineCancelled("Research cancelled while paused.")
                time.sleep(0.2)
            session.status = "Running"
            self.db.save_session(session)
            if on_progress:
                on_progress(session.progress_percent, session.current_stage, "Research resumed.")

    def create_session(self, config: ResearchConfig) -> ResearchSession:
        sid = f"sess_{uuid.uuid4().hex[:12]}"
        name = (
            config.session_name.strip()
            or f"{config.effective_niche} ({config.target_country}) - {utc_now_iso()[:10]}"
        )
        session = ResearchSession(
            session_id=sid,
            name=name,
            status="Initialized",
            current_stage="Initialized",
            progress_percent=0,
            config=config,
        )
        self.db.save_session(session)
        return session

    def run(
        self,
        session: ResearchSession,
        on_progress: ProgressCallback | None = None,
        on_blog_completed: Callable[[BlogResearchRecord], None] | None = None,
    ) -> ResearchSession:
        """Execute (or resume) research for `session` until all target blogs are completed."""
        self._cancel_event.clear()
        self._pause_event.set()

        def emit(pct: int, stage: str, msg: str) -> None:
            session.progress_percent = pct
            session.current_stage = stage
            logger.info("[%s%%] %s: %s", pct, stage, msg)
            if on_progress:
                on_progress(pct, stage, msg)

        config = session.config
        aggregator = ResearchSourceAggregator(self.settings_manager)
        ai_provider = build_ai_provider(
            self.settings_manager,
            provider_override=config.ai_provider,
            model_override=config.ai_model,
            use_ai=config.use_ai,
        )

        discovery_engine = TopicDiscoveryEngine()
        keyword_engine = KeywordResearchEngine()
        competitor_engine = CompetitorAnalysisEngine(aggregator.web_extractor)
        outline_engine = BlogOutlineEngine(ai_provider)
        strategy_engine = StrategyEngine()
        scoring_engine = OpportunityScoringEngine()
        calendar_engine = ContentCalendarEngine()

        try:
            session.status = "Running"
            self.db.save_session(session)
            ai_label = (
                f"{ai_provider.provider_id} ({ai_provider.model})"
                if ai_provider.is_available
                else "Non-AI Deterministic Evidence Engine"
            )
            emit(2, "Initializing", f"Starting research session '{session.name}' | AI Mode: {ai_label}")

            # Check if we are resuming a partially completed session
            existing_by_id = {b.blog_id: b for b in session.blogs}
            completed_count = len(existing_by_id)

            self._check_control(session, on_progress)

            # Stage 1: Collect broad niche landscape across enabled sources
            emit(6, "Source Discovery", f"Querying enabled public & API sources for '{config.effective_niche}' ({config.target_country})...")
            bundle = aggregator.collect_niche_landscape(config)
            session.source_health = bundle.health_records
            avail_sources = [h.source_name for h in bundle.health_records if h.status == "Available"]
            unavail_sources = [h.source_name for h in bundle.health_records if h.status == "Unavailable"]
            emit(
                14,
                "Source Discovery",
                f"Collected signals from {len(avail_sources)} available sources"
                + (f" ({len(unavail_sources)} unavailable/rate-limited)" if unavail_sources else "."),
            )
            self.db.save_session(session)
            self._check_control(session, on_progress)

            # Stage 2: Discover & deduplicate target topics (default 20)
            emit(18, "Topic Discovery", f"Deduplicating, classifying, and selecting {config.topic_count} unique blog opportunities...")
            candidates: list[DiscoveredTopicCandidate] = discovery_engine.discover(config, bundle)
            emit(22, "Topic Discovery", f"Selected {len(candidates)} unique blog candidates (mode={config.mode}).")

            # Stage 3..7: Per-blog deep research loop (resumable!)
            total_targets = len(candidates)
            for idx, cand in enumerate(candidates, start=1):
                blog_id = f"BLOG-{idx:02d}"
                if blog_id in existing_by_id and existing_by_id[blog_id].research_status == "Completed":
                    emit(
                        22 + int((idx / max(1, total_targets)) * 70),
                        "Resuming",
                        f"Skipping already completed {blog_id}: {existing_by_id[blog_id].topic}",
                    )
                    continue

                self._check_control(session, on_progress)
                base_pct = 22 + int(((idx - 1) / max(1, total_targets)) * 70)
                emit(base_pct, f"Researching {blog_id}/{total_targets}", f"Deep research: {cand.topic}")

                # 3a. Focused topic evidence (autocomplete, news, academic, wiki, optional SERP/Trends)
                topic_ev = aggregator.collect_topic_evidence(cand.primary_keyword, config)
                trend_info = topic_ev.get("trend_info")
                has_verified_trend = False
                if isinstance(trend_info, dict) and trend_info.get("direction"):
                    cand.trend_direction = str(trend_info["direction"])
                    has_verified_trend = True

                # 3b. Keyword research & search intent
                keywords, intent_analysis = keyword_engine.analyze_keywords(
                    blog_id=blog_id,
                    candidate=cand,
                    config=config,
                    topic_suggestions=list(topic_ev.get("suggestions", [])),
                    topic_questions=list(topic_ev.get("questions", [])),
                    topic_sources=list(topic_ev.get("sources", [])),
                )

                # 3c. Competitor & SERP analysis + Content Gap Finder
                comp_candidates = list(topic_ev.get("competitor_candidates", [])) + list(cand.evidence_items)
                competitors, content_gap_summary, comp_level = competitor_engine.analyze_competitors(
                    blog_id=blog_id,
                    topic=cand.topic,
                    candidates=comp_candidates,
                    max_competitors=6,
                    max_live_fetches=2,
                )

                # 3d. Titles, 10-15 H2 outline, 5-8 FAQs, and writing recommendations
                titles, outline, writing_recs, extra_ai = outline_engine.build_outline_and_titles(
                    candidate=cand,
                    config=config,
                    keywords=keywords,
                    intent_analysis=intent_analysis,
                    competitors=competitors,
                    content_gap_summary=content_gap_summary,
                )

                # 3e. SEO, GEO, AEO, WordPress readiness, and verified source evidence
                seo, geo, aeo, wp, verified_sources = strategy_engine.build_strategies(
                    blog_id=blog_id,
                    candidate=cand,
                    config=config,
                    titles=titles,
                    keywords=keywords,
                    outline=outline,
                    competitors=competitors,
                    extra_ai=extra_ai,
                    topic_sources=list(topic_ev.get("sources", [])),
                    suggested_word_count=writing_recs.suggested_word_count,
                )

                # 3f. Transparent 0-100 Opportunity Score
                score_breakdown = scoring_engine.score(
                    candidate=cand,
                    config=config,
                    keywords=keywords,
                    competitors=competitors,
                    has_verified_trend_series=has_verified_trend,
                )

                primary_kw_rec = next((k for k in keywords if k.keyword_type == "Primary"), None)
                prov_note = (
                    f"AI-assisted synthesis ({ai_provider.provider_id}/{ai_provider.model})"
                    if extra_ai.get("ai_enhanced")
                    else "Evidence-grounded deterministic analysis (Non-AI mode)"
                )

                record = BlogResearchRecord(
                    blog_id=blog_id,
                    discovery_date=cand.discovery_date,
                    research_period=config.research_period,
                    blog_category=cand.category,
                    topic=cand.topic,
                    recommended_title=titles["recommended_title"],
                    alternative_title_1=titles["alternative_title_1"],
                    alternative_title_2=titles["alternative_title_2"],
                    alternative_title_3=titles["alternative_title_3"],
                    short_engaging_title=titles["short_engaging_title"],
                    title_evaluation_notes=titles["evaluation_notes"],
                    primary_keyword=cand.primary_keyword,
                    search_intent=intent_analysis.primary_intent,
                    target_country=config.target_country,
                    target_audience=config.target_audience,
                    trend_classification=cand.trend_classification,
                    trend_direction=cand.trend_direction,
                    trend_alert=cand.trend_alert,
                    trend_alert_reason=cand.trend_alert_reason,
                    relevance_score=cand.relevance_score,
                    supporting_evidence=cand.supporting_evidence,
                    search_volume_display=primary_kw_rec.search_volume if primary_kw_rec else "Unavailable",
                    keyword_difficulty_display=primary_kw_rec.keyword_difficulty if primary_kw_rec else "Unavailable",
                    competition_level=comp_level,
                    content_gap_summary=extra_ai.get("content_gap_summary", content_gap_summary),
                    main_idea=extra_ai.get("main_idea", ""),
                    unique_value_proposition=extra_ai.get("unique_value_proposition", ""),
                    suggested_word_count=writing_recs.suggested_word_count,
                    recommended_seo_title=seo.seo_title,
                    meta_description=seo.meta_description,
                    url_slug=seo.url_slug,
                    opportunity_score=score_breakdown,
                    priority=score_breakdown.priority_label,
                    geo_opportunity=geo.opportunity_level,
                    aeo_opportunity=aeo.opportunity_level,
                    research_status="Completed",
                    data_provenance_note=prov_note,
                    intent_analysis=intent_analysis,
                    keywords=keywords,
                    competitors=competitors,
                    outline=outline,
                    seo_strategy=seo,
                    geo_strategy=geo,
                    aeo_strategy=aeo,
                    writing_recommendations=writing_recs,
                    wordpress_readiness=wp,
                    sources=verified_sources,
                )

                existing_by_id[blog_id] = record
                session.blogs = [existing_by_id[k] for k in sorted(existing_by_id.keys())]
                self.db.save_blog_record(session.session_id, record)
                self.db.save_session(session)

                if on_blog_completed:
                    on_blog_completed(record)

                done_pct = 22 + int((idx / max(1, total_targets)) * 70)
                emit(
                    done_pct,
                    f"Completed {blog_id}/{total_targets}",
                    f"{blog_id} scored {score_breakdown.total_score}/100 ({score_breakdown.priority_label}) | "
                    f"{len(keywords)} keywords, {len(competitors)} competitors, {len(outline.sections)} H2s.",
                )

            # Stage 8: Build WordPress Content Calendar
            emit(95, "Content Calendar", "Prioritizing and sequencing WordPress Content Calendar...")
            session.calendar = calendar_engine.build_calendar(session.blogs, config)
            session.status = "Completed"
            session.progress_percent = 100
            session.current_stage = "Completed"
            self.db.save_session(session)
            emit(100, "Completed", f"Research complete: {len(session.blogs)} unique blog records ready for validation & Excel export.")
            return session

        except PipelineCancelled as exc:
            session.status = "Cancelled"
            session.current_stage = "Cancelled"
            self.db.save_session(session)
            emit(session.progress_percent, "Cancelled", str(exc))
            return session
        except Exception as exc:
            logger.exception("Research pipeline failed: %s", exc)
            session.status = "Failed"
            session.current_stage = f"Error: {exc}"
            self.db.save_session(session)
            emit(session.progress_percent, "Failed", f"Pipeline error: {exc}")
            raise
        finally:
            aggregator.close()
