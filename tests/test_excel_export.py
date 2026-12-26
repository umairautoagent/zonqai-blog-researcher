"""Tests verifying the 8-worksheet Excel workbook structure, charts, tables, hyperlinks & WP drafts."""

from __future__ import annotations

import json
from pathlib import Path

from openpyxl import load_workbook

from src.ai.providers import NoAIProvider
from src.core.models import BlogResearchRecord, ResearchConfig, ResearchSession
from src.engine.calendar import ContentCalendarEngine
from src.engine.competitors import CompetitorAnalysisEngine
from src.engine.discovery import TopicDiscoveryEngine
from src.engine.keywords import KeywordResearchEngine
from src.engine.outline import BlogOutlineEngine
from src.engine.scoring import OpportunityScoringEngine
from src.engine.strategy import StrategyEngine
from src.export.excel_exporter import ExcelWorkbookExporter
from src.export.wordpress_draft import export_wordpress_drafts_json
from src.sources.base import CompliantHttpClient
from src.sources.web_extractor import CompliantWebExtractor
from tests.test_engines import _sample_bundle


def _build_complete_20_session() -> ResearchSession:
    cfg = ResearchConfig(mode="both", niche="Artificial Intelligence", topic_count=20, use_ai=False)
    bundle = _sample_bundle()
    candidates = TopicDiscoveryEngine().discover(cfg, bundle)

    http = CompliantHttpClient(delay_seconds=0.0, max_retries=0)
    try:
        comp_engine = CompetitorAnalysisEngine(CompliantWebExtractor(http))
        kw_engine = KeywordResearchEngine()
        outline_engine = BlogOutlineEngine(NoAIProvider())
        strat_engine = StrategyEngine()
        score_engine = OpportunityScoringEngine()

        blogs: list[BlogResearchRecord] = []
        for idx, cand in enumerate(candidates, start=1):
            bid = f"BLOG-{idx:02d}"
            kws, intent = kw_engine.analyze_keywords(
                bid, cand, cfg, bundle.autocomplete_suggestions, bundle.question_suggestions, bundle.academic_items
            )
            comps, gap, comp_lvl = comp_engine.analyze_competitors(
                bid, cand.topic, bundle.news_items[:5], max_competitors=5, max_live_fetches=0
            )
            titles, outline, writing, extra = outline_engine.build_outline_and_titles(
                cand, cfg, kws, intent, comps, gap
            )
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
            score = score_engine.score(cand, cfg, kws, comps)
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

    session = ResearchSession(session_id="sess_excel_20", name="Excel Export 20", config=cfg, blogs=blogs)
    session.calendar = ContentCalendarEngine().build_calendar(blogs, cfg)
    return session


def test_excel_workbook_has_all_8_sheets_20_blogs_charts_and_hyperlinks(tmp_path: Path) -> None:
    session = _build_complete_20_session()
    out_file = tmp_path / "AI_Blog_Research_Report_2026_12_25.xlsx"

    saved_path, report = ExcelWorkbookExporter().export(session, out_file, strict_validate=True)
    assert saved_path.exists()
    assert report.is_valid

    wb = load_workbook(str(saved_path))
    expected_sheets = [
        "Executive Dashboard",
        "Blog Master Plan",
        "Keyword Research",
        "Blog Outlines",
        "SEO & GEO Strategy",
        "Competitor Analysis",
        "Research Sources",
        "Content Calendar",
    ]
    assert wb.sheetnames == expected_sheets

    # Sheet 1: Dashboard has 2 native charts
    ws_dash = wb["Executive Dashboard"]
    assert len(ws_dash._charts) == 2

    # Sheet 2: Blog Master Plan has exact 20 blog rows + frozen panes + table
    ws_master = wb["Blog Master Plan"]
    assert ws_master.max_row == 21  # 1 header + 20 blogs
    assert ws_master.freeze_panes == "A2"
    assert len(ws_master.tables) == 1
    assert ws_master.cell(1, 1).value == "Blog ID"
    assert ws_master.cell(2, 1).value == "BLOG-01"
    assert ws_master.cell(21, 1).value == "BLOG-20"

    # Sheet 3: Keyword Research has hundreds of rows (20 * ~30 keywords)
    ws_kw = wb["Keyword Research"]
    assert ws_kw.max_row >= 500

    # Sheet 4: Blog Outlines has >= 240 rows (20 * (1 intro + 10-15 H2 + 1 FAQ))
    ws_ol = wb["Blog Outlines"]
    assert ws_ol.max_row >= 240

    # Sheet 5: SEO & GEO Strategy has 20 blog rows
    ws_seo = wb["SEO & GEO Strategy"]
    assert ws_seo.max_row == 21

    # Sheet 6 & 7: Competitor Analysis & Research Sources have clickable hyperlinks
    ws_comp = wb["Competitor Analysis"]
    assert ws_comp.max_row >= 21
    assert ws_comp.cell(2, 5).hyperlink is not None

    ws_src = wb["Research Sources"]
    assert ws_src.max_row >= 21
    assert ws_src.cell(2, 4).hyperlink is not None

    # Sheet 8: Content Calendar has 20 sequenced entries
    ws_cal = wb["Content Calendar"]
    assert ws_cal.max_row == 21

    # WordPress Draft JSON export never auto-publishes
    wp_path = export_wordpress_drafts_json(session, tmp_path / "wp_drafts.json")
    wp_data = json.loads(wp_path.read_text(encoding="utf-8"))
    assert wp_data["auto_publish"] is False
    assert len(wp_data["drafts"]) == 20
    assert all(d["status"] == "draft" for d in wp_data["drafts"])
