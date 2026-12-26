"""Headless PySide6 GUI smoke test verifying MainWindow and all 10 views render cleanly."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from src.core.config import SettingsManager
from src.storage.database import ResearchDatabase
from src.ui.main_window import MainWindow
from tests.test_excel_export import _build_complete_20_session


def test_mainwindow_and_all_10_views_render_cleanly(tmp_path: Path) -> None:
    app = QApplication.instance() or QApplication([])
    sm = SettingsManager(data_dir=tmp_path)
    db = ResearchDatabase(sm.settings.resolved_db_path())

    session = _build_complete_20_session()
    db.save_session(session)

    window = MainWindow(sm, db)
    assert window.active_session is not None
    assert len(window.active_session.blogs) == 20
    assert len(window.NAV_ITEMS) == 10

    # Navigate across all 10 views to verify zero runtime exceptions
    for key, _label in window.NAV_ITEMS:
        window.navigate_to(key)
        assert window.stack.currentWidget() is window.view_map[key]

    # Verify New Research config form builds valid ResearchConfig
    cfg = window.new_research_view.build_config()
    assert cfg.topic_count == 20

    # Verify theme toggle works cleanly
    window._apply_theme("light")
    window._apply_theme("dark")
    window.close()
    assert app is not None
