"""Tests for discovery, keywords, competitors, 10-15 H2 outlines, SEO/GEO/AEO, scoring, calendar & validator."""

from __future__ import annotations

from src.ai.providers import NoAIProvider
from src.core.constants import METRIC_UNAVAILABLE
from src.core.models import BlogResearchRecord, ResearchConfig, ResearchSession
from src.engine.calendar import ContentCalendarEngine
from src.engine.competitors import CompetitorAnalysisEngine
from src.engine.discovery import TopicDiscoveryEngine, is_similar_topic
from src.engine.keywords import KeywordResearchEngine
from src.engine.outline import BlogOutlineEngine
from src.engine.scoring import OpportunityScoringEngine
from src.engine.strategy import StrategyEngine
from src.engine.validator import ExportValidator
from src.sources.aggregator import DiscoveryBundle
from src.sources.base import CollectedItem, CompliantHttpClient
from src.sources.web_extractor import CompliantWebExtractor


def _sample_bundle() -> DiscoveryBundle:
    news = [
        CollectedItem(
            title=f"AI Workflow Trend #{i}: Enterprise Adoption Update",
            url=f"https://example-news-{i}.com/ai-workflow-{i}",
            snippet=f"Detailed report on AI workflow automation shift #{i} for teams.",
            source_name="Google News (TechDaily)",
            source_type="News",
            published_at="2026-12-20",
        )
        for i in range(1, 14)
    ]
    forums = [
        CollectedItem(
            title=f"How are teams handling AI governance challenge #{i}?",
            url=f"https://www.reddit.com/r/artificial/comments/abc{i}/governance",
            snippet="Community practitioners debate governance frameworks.",
            source_name="Reddit (r/artificial)",
            source_type="Forum",
        )
        for i in range(1, 8)
    ]
    acad = [
        CollectedItem(
            title="Empirical Evaluation of Generative Engine Optimization Citations",
            url="https://doi.org/10.1000/geo-study-2026",
            snippet="Peer-reviewed study on AI answer citation patterns.",
            source_name="OpenAlex Academic Research",
            source_type="Academic Publication",
            published_at="2026-09-01",
        )
    ]
    return DiscoveryBundle(
        news_items=news,
        forum_items=forums,
        academic_items=acad,
        autocomplete_suggestions=[
            "ai workflow automation for small business",
            "generative engine optimization best practices",
            "enterprise llm security checklist",
            "ai content strategy tools comparison",
        ],
        question_suggestions=[
            "what is generative engine optimization?",
            "how to build ai agent workflows?",
            "why is llm governance important?",
            "how to measure ai roi in marketing?",
            "what are the best ai seo tools?",
        ],
    )


def test_topic_deduplication() -> None:
    assert is_similar_topic("AI Workflow Automation Guide", "ai workflow automation guide 2026")
    assert not is_similar_topic("Healthcare Compliance Software", "Quantum Computing Hardware")


def test_full_20_blog_offline_engines_pass_validation() -> None:
    cfg = ResearchConfig(
        mode="both",
        niche="Artificial Intelligence",
        target_country="United States",
        topic_count=20,
        manual_topics=[
            "AI Agent Workflows for Small Business",
            "Generative Engine Optimization for WordPress Blogs",
        ],
        use_ai=False,
    )
    bundle = _sample_bundle()
    candidates = TopicDiscoveryEngine().discover(cfg, bundle)
    assert len(candidates) == 20
    # Manual seeds preserved first
    assert candidates[0].is_manual_seed
    assert candidates[1].is_manual_seed

    http = CompliantHttpClient(respect_robots_txt=True, delay_seconds=0.0, timeout_seconds=2.0, max_retries=0)
    try:
        extractor = CompliantWebExtractor(http, use_playwright_fallback=False)
        kw_engine = KeywordResearchEngine()
        comp_engine = CompetitorAnalysisEngine(extractor)
        outline_engine = BlogOutlineEngine(NoAIProvider())
        strat_engine = StrategyEngine()
        score_engine = OpportunityScoringEngine()

        blogs: list[BlogResearchRecord] = []
        for idx, cand in enumerate(candidates, start=1):
            bid = f"BLOG-{idx:02d}"
            kws, intent = kw_engine.analyze_keywords(
                bid, cand, cfg, bundle.autocomplete_suggestions, bundle.question_suggestions, bundle.academic_items
            )
            # Check keyword counts and non-fabrication
            assert any(k.keyword_type == "Primary" for k in kws)
            assert sum(1 for k in kws if k.keyword_type == "Secondary") >= 5
            assert sum(1 for k in kws if k.keyword_type == "Long-tail") >= 10
            assert sum(1 for k in kws if k.keyword_type == "Question") >= 5
            assert all(k.search_volume == METRIC_UNAVAILABLE for k in kws)

            # Skip live HTTP fetch in unit test (max_live_fetches=0)
            comps, gap, comp_lvl = comp_engine.analyze_competitors(
                bid, cand.topic, bundle.news_items[:5], max_competitors=5, max_live_fetches=0
            )
            assert len(comps) == 5

            titles, outline, writing, extra = outline_engine.build_outline_and_titles(
                cand, cfg, kws, intent, comps, gap
            )
            assert 10 <= len(outline.sections) <= 15
            assert 5 <= len(outline.faqs) <= 8

            seo, geo, aeo, wp, sources = strat_engine.build_strategies(
                blog_id=bid,
                candidate=cand,
                config=cfg,
                titles=titles,
                keywords=kws,
                outline=outline,
                competitors=comps,
                extra_ai=extra,
                topic_sources=bundle.academic_items,
                suggested_word_count=writing.suggested_word_count,
            )
            assert 3 <= len(geo.answer_engine_qas) <= 5
            assert wp.content_object_type in ("WordPress Post", "WordPress Page")
            assert len(sources) >= 1

            score = score_engine.score(cand, cfg, kws, comps, has_verified_trend_series=False)
            assert 0.0 <= score.total_score <= 100.0
            assert score.is_provisional is True  # No paid volume/Trends API configured

            blogs.append(
                BlogResearchRecord(
                    blog_id=bid,
                    blog_category=cand.category,
                    topic=cand.topic,
                    recommended_title=titles["recommended_title"],
                    alternative_title_1=titles["alternative_title_1"],
                    alternative_title_2=titles["alternative_title_2"],
                    alternative_title_3=titles["alternative_title_3"],
                    short_engaging_title=titles["short_engaging_title"],
                    primary_keyword=cand.primary_keyword,
                    search_intent=intent.primary_intent,
                    target_country=cfg.target_country,
                    target_audience=cfg.target_audience,
                    trend_classification=cand.trend_classification,
                    trend_direction=cand.trend_direction,
                    competition_level=comp_lvl,
                    content_gap_summary=gap,
                    main_idea=extra["main_idea"],
                    unique_value_proposition=extra["unique_value_proposition"],
                    suggested_word_count=writing.suggested_word_count,
                    recommended_seo_title=seo.seo_title,
                    meta_description=seo.meta_description,
                    url_slug=seo.url_slug,
                    opportunity_score=score,
                    priority=score.priority_label,
                    geo_opportunity=geo.opportunity_level,
                    aeo_opportunity=aeo.opportunity_level,
                    intent_analysis=intent,
                    keywords=kws,
                    competitors=comps,
                    outline=outline,
                    seo_strategy=seo,
                    geo_strategy=geo,
                    aeo_strategy=aeo,
                    writing_recommendations=writing,
                    wordpress_readiness=wp,
                    sources=sources,
                )
            )
    finally:
        http.close()

    session = ResearchSession(session_id="sess_unit_20", name="Unit 20", config=cfg, blogs=blogs)
    session.calendar = ContentCalendarEngine().build_calendar(session.blogs, cfg)
    assert len(session.calendar) == 20

    report = ExportValidator().validate(session)
    assert report.is_valid is True
    assert report.blog_count == 20
    assert report.unique_topics == 20
