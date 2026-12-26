"""Main Windows desktop window integrating all 10 navigation views and live research controls."""

from __future__ import annotations

import os
import platform
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from src.core.config import SettingsManager
from src.core.constants import APP_NAME, APP_VERSION
from src.core.logging_utils import get_logger
from src.core.models import BlogResearchRecord, ResearchConfig, ResearchSession
from src.engine.pipeline import ResearchPipeline
from src.engine.validator import ExportValidator
from src.export.excel_exporter import ExcelWorkbookExporter, default_report_filename
from src.export.wordpress_draft import export_wordpress_drafts_json
from src.export.wordpress_rest import WordPressDraftClient
from src.storage.database import ResearchDatabase
from src.ui.theme import get_stylesheet
from src.ui.views.competitors_view import CompetitorsView
from src.ui.views.dashboard_view import DashboardView
from src.ui.views.export_view import ExportView
from src.ui.views.history_view import HistoryView
from src.ui.views.keywords_view import KeywordsView
from src.ui.views.new_research_view import NewResearchView
from src.ui.views.outlines_view import OutlinesView
from src.ui.views.seo_geo_view import SeoGeoView
from src.ui.views.settings_view import SettingsView
from src.ui.views.trending_topics_view import TrendingTopicsView
from src.ui.worker import ResearchWorker

logger = get_logger("ui.main_window")


def open_folder_in_os(path: Path) -> None:
    """Open folder in Windows Explorer (or native file manager on Linux/macOS)."""
    path.mkdir(parents=True, exist_ok=True)
    system = platform.system()
    if system == "Windows":
        os.startfile(str(path))  # type: ignore[attr-defined]
    elif system == "Darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


class MainWindow(QMainWindow):
    """ZonqAI Blog Researcher primary desktop application window."""

    NAV_ITEMS = [
        ("dashboard", "Dashboard"),
        ("new_research", "New Research"),
        ("trending", "Trending Topics"),
        ("keywords", "Keyword Research"),
        ("competitors", "Competitor Analysis"),
        ("outlines", "Blog Outlines"),
        ("seo_geo", "SEO & GEO Analysis"),
        ("history", "Research History"),
        ("export", "Export to Excel"),
        ("settings", "Settings"),
    ]

    def __init__(self, settings_manager: SettingsManager, database: ResearchDatabase) -> None:
        super().__init__()
        self.sm = settings_manager
        self.db = database
        self.validator = ExportValidator()
        self.exporter = ExcelWorkbookExporter()

        self.active_session: ResearchSession | None = None
        self.worker: ResearchWorker | None = None

        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION} — AI Blog Research & SEO/GEO Intelligence")
        self.resize(1380, 860)
        self.setMinimumSize(1120, 720)
        self._load_app_icon()

        self._build_ui()
        self._apply_theme(self.sm.settings.ui.theme)
        self._load_latest_session()
        self._refresh_all_views()

    def _load_app_icon(self) -> None:
        base_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent.parent))
        for candidate in (base_dir / "assets" / "zonqai_icon.ico", base_dir / "assets" / "zonqai_icon.png"):
            if candidate.exists():
                self.setWindowIcon(QIcon(str(candidate)))
                break

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Left Navigation Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(225)
        side_lay = QVBoxLayout(sidebar)
        side_lay.setContentsMargins(14, 18, 14, 16)
        side_lay.setSpacing(6)

        brand = QLabel("ZonqAI Researcher")
        brand.setObjectName("BrandTitle")
        sub = QLabel(f"SEO • GEO • AEO • Excel  v{APP_VERSION}")
        sub.setObjectName("BrandSubtitle")
        side_lay.addWidget(brand)
        side_lay.addWidget(sub)
        side_lay.addSpacing(14)

        self.nav_buttons: dict[str, QPushButton] = {}
        for key, label in self.NAV_ITEMS:
            btn = QPushButton(label)
            btn.setObjectName("NavButton")
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _checked=False, k=key: self.navigate_to(k))
            side_lay.addWidget(btn)
            self.nav_buttons[key] = btn

        side_lay.addStretch()
        self.lbl_session_badge = QLabel("Active Session:\nNone")
        self.lbl_session_badge.setObjectName("BrandSubtitle")
        self.lbl_session_badge.setWordWrap(True)
        side_lay.addWidget(self.lbl_session_badge)
        outer.addWidget(sidebar)

        # Right Workspace Column (Top Toolbar + Stacked Views + Progress Footer)
        right_col = QVBoxLayout()
        right_col.setContentsMargins(0, 0, 0, 0)
        right_col.setSpacing(0)

        # Top Action Toolbar (all 6 required global buttons)
        toolbar = QFrame()
        toolbar.setObjectName("TopToolbar")
        tb_lay = QHBoxLayout(toolbar)
        tb_lay.setContentsMargins(16, 10, 16, 10)
        tb_lay.setSpacing(8)

        self.btn_start = QPushButton("Start Research")
        self.btn_start.setObjectName("PrimaryButton")
        self.btn_start.clicked.connect(self._on_start_clicked)

        self.btn_pause = QPushButton("Pause Research")
        self.btn_pause.clicked.connect(self._on_pause_clicked)
        self.btn_pause.setEnabled(False)

        self.btn_resume = QPushButton("Resume Research")
        self.btn_resume.clicked.connect(self._on_resume_clicked)
        self.btn_resume.setEnabled(False)

        self.btn_cancel = QPushButton("Cancel Research")
        self.btn_cancel.setObjectName("DangerButton")
        self.btn_cancel.clicked.connect(self._on_cancel_clicked)
        self.btn_cancel.setEnabled(False)

        self.btn_export = QPushButton("Export Excel")
        self.btn_export.setObjectName("SuccessButton")
        self.btn_export.clicked.connect(self.export_active_session)

        self.btn_open_folder = QPushButton("Open Export Folder")
        self.btn_open_folder.clicked.connect(self.open_export_folder)

        for b in (
            self.btn_start,
            self.btn_pause,
            self.btn_resume,
            self.btn_cancel,
        ):
            tb_lay.addWidget(b)
        tb_lay.addStretch()
        tb_lay.addWidget(self.btn_export)
        tb_lay.addWidget(self.btn_open_folder)
        right_col.addWidget(toolbar)

        # Stacked Views
        self.stack = QStackedWidget()
        self.dashboard_view = DashboardView()
        self.new_research_view = NewResearchView(self.sm.settings.research_defaults)
        self.new_research_view.set_ai_defaults(
            self.sm.settings.ai.provider,
            self.sm.settings.ai.model,
            self.sm.settings.ai.enable_ai_analysis,
        )
        self.trending_view = TrendingTopicsView()
        self.keywords_view = KeywordsView()
        self.competitors_view = CompetitorsView()
        self.outlines_view = OutlinesView()
        self.seo_geo_view = SeoGeoView()
        self.history_view = HistoryView()
        self.export_view = ExportView()
        self.settings_view = SettingsView(self.sm)

        self.view_map = {
            "dashboard": self.dashboard_view,
            "new_research": self.new_research_view,
            "trending": self.trending_view,
            "keywords": self.keywords_view,
            "competitors": self.competitors_view,
            "outlines": self.outlines_view,
            "seo_geo": self.seo_geo_view,
            "history": self.history_view,
            "export": self.export_view,
            "settings": self.settings_view,
        }
        for key, _ in self.NAV_ITEMS:
            self.stack.addWidget(self.view_map[key])
        right_col.addWidget(self.stack, 1)

        # Bottom Live Progress Footer
        footer = QFrame()
        footer.setObjectName("TopToolbar")
        f_lay = QHBoxLayout(footer)
        f_lay.setContentsMargins(16, 8, 16, 8)
        f_lay.setSpacing(12)
        self.lbl_stage = QLabel("Ready — Configure a niche and click Start Research.")
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedWidth(260)
        f_lay.addWidget(self.lbl_stage, 1)
        f_lay.addWidget(self.progress_bar)
        right_col.addWidget(footer)

        outer.addLayout(right_col, 1)

        # Connect child view signals
        self.dashboard_view.start_new_clicked.connect(lambda: self.navigate_to("new_research"))
        self.dashboard_view.open_export_clicked.connect(lambda: self.navigate_to("export"))
        self.new_research_view.launch_research_requested.connect(self.start_new_research)
        self.history_view.load_session_requested.connect(self.load_session_by_id)
        self.history_view.resume_session_requested.connect(self.resume_session_by_id)
        self.history_view.delete_session_requested.connect(self.delete_session_by_id)
        self.history_view.backup_db_requested.connect(self.backup_database)
        self.export_view.export_excel_requested.connect(self.export_active_session)
        self.export_view.export_wp_drafts_requested.connect(self.export_wordpress_drafts)
        self.export_view.push_wp_draft_requested.connect(self.push_blog_to_wordpress_draft)
        self.export_view.open_folder_requested.connect(self.open_export_folder)
        self.settings_view.theme_changed.connect(self._apply_theme)
        self.settings_view.settings_saved.connect(self._on_settings_saved)

        self.navigate_to("dashboard")

    def _apply_theme(self, theme: str) -> None:
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(get_stylesheet(theme))

    def _on_settings_saved(self) -> None:
        self.new_research_view.set_ai_defaults(
            self.sm.settings.ai.provider,
            self.sm.settings.ai.model,
            self.sm.settings.ai.enable_ai_analysis,
        )

    def navigate_to(self, key: str) -> None:
        if key not in self.view_map:
            return
        self.stack.setCurrentWidget(self.view_map[key])
        for k, btn in self.nav_buttons.items():
            btn.setProperty("active", k == key)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        if key == "settings":
            self.settings_view.refresh_log_view()

    def _load_latest_session(self) -> None:
        sessions = self.db.list_sessions()
        if sessions:
            self.active_session = self.db.load_session(sessions[0]["session_id"])

    def _refresh_all_views(self) -> None:
        stats = self.db.get_dashboard_stats()
        recent_exports = self.db.list_recent_exports(limit=10)
        sessions = self.db.list_sessions()

        self.dashboard_view.refresh(stats, recent_exports, self.active_session)
        self.trending_view.load_session(self.active_session)
        self.keywords_view.load_session(self.active_session)
        self.competitors_view.load_session(self.active_session)
        self.outlines_view.load_session(self.active_session)
        self.seo_geo_view.load_session(self.active_session)
        self.history_view.refresh(sessions)

        report = self.validator.validate(self.active_session) if self.active_session else None
        self.export_view.refresh(self.active_session, report)

        if self.active_session:
            self.lbl_session_badge.setText(
                f"Active Session:\n{self.active_session.name}\n({len(self.active_session.blogs)}/{self.active_session.config.topic_count} blogs)"
            )
            self.progress_bar.setValue(self.active_session.progress_percent)
        else:
            self.lbl_session_badge.setText("Active Session:\nNone")

    def _set_running_buttons(self, running: bool, paused: bool = False) -> None:
        self.btn_start.setEnabled(not running)
        self.new_research_view.btn_launch.setEnabled(not running)
        self.btn_pause.setEnabled(running and not paused)
        self.btn_resume.setEnabled(running and paused)
        self.btn_cancel.setEnabled(running)

    def _on_start_clicked(self) -> None:
        if self.stack.currentWidget() != self.new_research_view:
            self.navigate_to("new_research")
            return
        self.start_new_research(self.new_research_view.build_config())

    def start_new_research(self, config: ResearchConfig) -> None:
        if self.worker and self.worker.isRunning():
            QMessageBox.warning(self, "Research In Progress", "A research run is already active.")
            return
        if config.mode == "manual" and not config.manual_topics:
            QMessageBox.warning(
                self,
                "Manual Topics Needed",
                "In Manual mode, please enter at least one topic or keyword (or switch to 'Both' / 'Fully Automatic').",
            )
            return

        pipeline = ResearchPipeline(self.sm, self.db)
        session = pipeline.create_session(config)
        self.active_session = session
        self._launch_worker(pipeline, session)

    def _launch_worker(self, pipeline: ResearchPipeline, session: ResearchSession) -> None:
        self.dashboard_view.clear_log()
        self.dashboard_view.append_log(f"Starting session: {session.name}")
        self.navigate_to("dashboard")
        self._set_running_buttons(running=True, paused=False)

        self.worker = ResearchWorker(pipeline, session)
        self.worker.progress_updated.connect(self._on_progress_updated)
        self.worker.blog_completed.connect(self._on_blog_completed)
        self.worker.session_finished.connect(self._on_session_finished)
        self.worker.error_occurred.connect(self._on_worker_error)
        self.worker.start()

    def _on_pause_clicked(self) -> None:
        if self.worker and self.worker.isRunning():
            self.worker.pause()
            self._set_running_buttons(running=True, paused=True)
            self.lbl_stage.setText("Pausing after current step and saving checkpoint...")

    def _on_resume_clicked(self) -> None:
        if self.worker and self.worker.isRunning():
            self.worker.resume()
            self._set_running_buttons(running=True, paused=False)
            self.lbl_stage.setText("Resuming research...")
        elif self.active_session and self.active_session.status in ("Paused", "Cancelled", "Failed"):
            self.resume_session_by_id(self.active_session.session_id)

    def _on_cancel_clicked(self) -> None:
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.lbl_stage.setText("Cancelling research (completed blogs remain saved in SQLite)...")

    def _on_progress_updated(self, pct: int, stage: str, msg: str) -> None:
        self.progress_bar.setValue(pct)
        self.lbl_stage.setText(f"[{pct}%] {stage} — {msg}")
        self.dashboard_view.append_log(f"[{pct:3d}%] {stage}: {msg}")

    def _on_blog_completed(self, _blog: BlogResearchRecord) -> None:
        self._refresh_all_views()

    def _on_session_finished(self, session: ResearchSession) -> None:
        self.active_session = session
        self._set_running_buttons(running=False, paused=False)
        self._refresh_all_views()
        if session.status == "Completed":
            QMessageBox.information(
                self,
                "Research Completed",
                f"Successfully researched {len(session.blogs)} unique blog topics for '{session.name}'.\n"
                "Review the insights or click 'Export Excel' to generate the 8-worksheet workbook.",
            )

    def _on_worker_error(self, err_msg: str) -> None:
        self._set_running_buttons(running=False, paused=False)
        self._refresh_all_views()
        QMessageBox.critical(
            self,
            "Research Error",
            f"An error occurred during research:\n{err_msg}\n\nAny completed blog records were auto-saved to SQLite.",
        )

    def load_session_by_id(self, session_id: str) -> None:
        loaded = self.db.load_session(session_id)
        if not loaded:
            QMessageBox.warning(self, "Not Found", "Selected session could not be loaded.")
            return
        self.active_session = loaded
        self._refresh_all_views()
        self.lbl_stage.setText(f"Loaded session: {loaded.name} ({loaded.status})")
        self.navigate_to("trending")

    def resume_session_by_id(self, session_id: str) -> None:
        if self.worker and self.worker.isRunning():
            QMessageBox.warning(self, "Busy", "Please finish or cancel the current run first.")
            return
        loaded = self.db.load_session(session_id)
        if not loaded:
            return
        self.active_session = loaded
        pipeline = ResearchPipeline(self.sm, self.db)
        self._launch_worker(pipeline, loaded)

    def delete_session_by_id(self, session_id: str) -> None:
        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            "Permanently delete this research session from SQLite history?",
        )
        if reply != QMessageBox.Yes:
            return
        self.db.delete_session(session_id)
        if self.active_session and self.active_session.session_id == session_id:
            self.active_session = None
        self._refresh_all_views()

    def backup_database(self) -> None:
        try:
            backup_path = self.db.backup_database(self.sm.settings.resolved_backup_dir())
            QMessageBox.information(
                self,
                "Database Backup Created",
                f"SQLite database safely backed up to:\n{backup_path}",
            )
        except Exception as exc:
            QMessageBox.critical(self, "Backup Failed", str(exc))

    def export_active_session(self) -> None:
        if not self.active_session or not self.active_session.blogs:
            QMessageBox.warning(
                self,
                "Nothing to Export",
                "Please complete or load a research session before exporting to Excel.",
            )
            return

        report = self.validator.validate(self.active_session)
        strict = True
        if not report.is_valid:
            failed = "\n".join(
                f"• {i.rule_name}: {i.details}"
                for i in report.issues
                if not i.passed and i.severity == "error"
            )
            ans = QMessageBox.question(
                self,
                "Validation Warnings Detected",
                f"Pre-export validation found issues:\n\n{failed}\n\n"
                "Export anyway as a draft workbook?",
            )
            if ans != QMessageBox.Yes:
                self.navigate_to("export")
                return
            strict = False

        default_path = default_report_filename(self.sm.settings.resolved_export_dir())
        chosen, _ = QFileDialog.getSaveFileName(
            self,
            "Export AI Blog Research Excel Workbook",
            str(default_path),
            "Excel Workbook (*.xlsx)",
        )
        if not chosen:
            return
        out_path = Path(chosen)
        if out_path.suffix.lower() != ".xlsx":
            out_path = out_path.with_suffix(".xlsx")

        try:
            saved_path, _ = self.exporter.export(self.active_session, out_path, strict_validate=strict)
            self.db.record_export(
                self.active_session.session_id,
                str(saved_path),
                len(self.active_session.blogs),
                export_type="excel",
            )
            if self.sm.settings.storage.auto_backup_on_export:
                self.db.backup_database(self.sm.settings.resolved_backup_dir())
            self._refresh_all_views()
            QMessageBox.information(
                self,
                "Excel Export Successful",
                f"8-worksheet corporate Excel workbook exported to:\n{saved_path}",
            )
        except Exception as exc:
            logger.exception("Excel export failed: %s", exc)
            QMessageBox.critical(self, "Export Failed", str(exc))

    def export_wordpress_drafts(self) -> None:
        if not self.active_session or not self.active_session.blogs:
            QMessageBox.warning(self, "Nothing to Export", "Load or complete a session first.")
            return
        default_json = self.sm.settings.resolved_export_dir() / f"WordPress_Drafts_{self.active_session.session_id}.json"
        chosen, _ = QFileDialog.getSaveFileName(
            self,
            "Export WordPress Drafts JSON (Manual Approval Only)",
            str(default_json),
            "JSON Files (*.json)",
        )
        if not chosen:
            return
        saved = export_wordpress_drafts_json(self.active_session, Path(chosen))
        self.db.record_export(
            self.active_session.session_id,
            str(saved),
            len(self.active_session.blogs),
            export_type="wordpress_draft_json",
        )
        self._refresh_all_views()
        QMessageBox.information(
            self,
            "WordPress Draft Bundle Exported",
            f"Draft-only WordPress JSON exported to:\n{saved}\n\nNote: Nothing was published automatically.",
        )

    def push_blog_to_wordpress_draft(self, blog_id: str) -> None:
        if not self.active_session:
            return
        blog = next((b for b in self.active_session.blogs if b.blog_id == blog_id), None)
        if not blog:
            return
        wp_cfg = self.sm.settings.wordpress
        wp_pw = self.sm.secrets.get_secret("wordpress_app_password")
        client = WordPressDraftClient(wp_cfg.site_url, wp_cfg.username, wp_pw)
        if not client.is_configured:
            QMessageBox.information(
                self,
                "WordPress Not Configured",
                "Configure your WordPress Site URL, Username, and Application Password in Settings first.\n"
                "(All transfers are strictly saved as unpublished DRAFTS.)",
            )
            self.navigate_to("settings")
            return

        confirm = QMessageBox.question(
            self,
            "Confirm WordPress Draft Transfer",
            f"Transfer '{blog.recommended_title}' ({blog.blog_id}) to:\n"
            f"{wp_cfg.site_url}\n\n"
            "Safeguard: It will be created strictly as an UNPUBLISHED DRAFT for manual editorial review.\n"
            "Proceed?",
        )
        if confirm != QMessageBox.Yes:
            return

        result = client.push_as_draft(blog)
        if result.success:
            QMessageBox.information(
                self,
                "WordPress Draft Created",
                f"{result.message}\n{result.edit_url}",
            )
        else:
            QMessageBox.warning(self, "WordPress Draft Transfer Failed", result.message)

    def open_export_folder(self) -> None:
        try:
            open_folder_in_os(self.sm.settings.resolved_export_dir())
        except Exception as exc:
            QMessageBox.information(
                self,
                "Export Folder Path",
                f"Export folder location:\n{self.sm.settings.resolved_export_dir()}\n({exc})",
            )

    def closeEvent(self, event) -> None:  # type: ignore[override]
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(3000)
        event.accept()
