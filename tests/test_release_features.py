"""Tests for WordPress REST draft-only safeguards, app icon assets, and Dashboard chart widgets."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from src.export.wordpress_rest import WordPressDraftClient
from src.ui.widgets.charts import (
    OpportunityScoreChartWidget,
    TopicClassificationChartWidget,
)
from tests.test_excel_export import _build_complete_20_session


def test_wordpress_rest_strictly_enforces_draft_status() -> None:
    session = _build_complete_20_session()
    blog = session.blogs[0]
    client = WordPressDraftClient(
        site_url="https://example.com/",
        username="editor",
        app_password="fake-app-password",
    )
    assert client.is_configured is True

    endpoint, body = client.build_rest_request_body(blog)
    assert endpoint.startswith("https://example.com/wp-json/wp/v2/")
    assert body["status"] == "draft"
    assert body["title"] == blog.recommended_title
    assert body["meta"]["_yoast_wpseo_focuskw"] == blog.wordpress_readiness.yoast_focus_keyphrase

    # Verify Page routing when WordPress Page is selected
    blog.wordpress_readiness.content_object_type = "WordPress Page"
    page_endpoint, page_body = client.build_rest_request_body(blog)
    assert page_endpoint.endswith("/wp-json/wp/v2/pages")
    assert page_body["status"] == "draft"


def test_app_icons_and_dashboard_charts_render() -> None:
    root = Path(__file__).resolve().parent.parent
    assert (root / "assets" / "zonqai_icon.ico").exists()
    assert (root / "assets" / "zonqai_icon.png").exists()

    app = QApplication.instance() or QApplication([])
    session = _build_complete_20_session()

    score_chart = OpportunityScoreChartWidget()
    score_chart.resize(640, 220)
    score_chart.set_blogs(session.blogs)
    px1 = score_chart.grab()
    assert not px1.isNull()

    cls_chart = TopicClassificationChartWidget()
    cls_chart.resize(420, 220)
    cls_chart.set_blogs(session.blogs)
    px2 = cls_chart.grab()
    assert not px2.isNull()
    assert app is not None
