"""View 3: Trending Topics & Trending Topic Alerts inspector."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.core.models import BlogResearchRecord, ResearchSession


class TrendingTopicsView(QWidget):
    """Displays discovered blog topics, trend classifications, alerts, and evidence details."""

    def __init__(self) -> None:
        super().__init__()
        self._blogs: list[BlogResearchRecord] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        hdr = QHBoxLayout()
        title = QLabel("Trending Topics & Opportunity Alerts")
        title.setObjectName("SectionTitle")
        hdr.addWidget(title)
        hdr.addStretch()

        self.ed_search = QLineEdit()
        self.ed_search.setPlaceholderText("Filter topics or keywords...")
        self.ed_search.setFixedWidth(230)
        self.ed_search.textChanged.connect(self._render_table)

        self.cb_class = QComboBox()
        self.cb_class.addItems(
            [
                "All Classifications",
                "Trending Alerts Only",
                "Breaking News",
                "Trending Topic",
                "Emerging Topic",
                "Evergreen Content",
                "Seasonal Topic",
                "Industry Update",
            ]
        )
        self.cb_class.currentIndexChanged.connect(self._render_table)
        hdr.addWidget(self.ed_search)
        hdr.addWidget(self.cb_class)
        layout.addLayout(hdr)

        splitter = QSplitter(Qt.Vertical)

        self.table = QTableWidget(0, 9)
        self.table.setHorizontalHeaderLabels(
            [
                "Blog ID",
                "Topic / Recommended Title",
                "Primary Keyword",
                "Classification",
                "Trend Dir.",
                "Alert",
                "Score",
                "Priority",
                "Discovery Date",
            ]
        )
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        for col in (0, 2, 3, 4, 5, 6, 7, 8):
            self.table.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeToContents)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self._on_select)
        splitter.addWidget(self.table)

        detail_card = QFrame()
        detail_card.setObjectName("Card")
        d_lay = QVBoxLayout(detail_card)
        d_hdr = QLabel("Selected Topic — Supporting Evidence & Score Methodology")
        d_hdr.setObjectName("CardTitle")
        self.detail_box = QTextEdit()
        self.detail_box.setReadOnly(True)
        d_lay.addWidget(d_hdr)
        d_lay.addWidget(self.detail_box)
        splitter.addWidget(detail_card)
        splitter.setSizes([420, 210])

        layout.addWidget(splitter)

    def load_session(self, session: ResearchSession | None) -> None:
        self._blogs = list(session.blogs) if session else []
        self._render_table()

    def _filtered_blogs(self) -> list[BlogResearchRecord]:
        q = self.ed_search.text().strip().lower()
        cls_filter = self.cb_class.currentText()
        out: list[BlogResearchRecord] = []
        for b in self._blogs:
            if cls_filter == "Trending Alerts Only" and not b.trend_alert:
                continue
            if cls_filter not in ("All Classifications", "Trending Alerts Only") and b.trend_classification != cls_filter:
                continue
            if q and q not in (b.topic + " " + b.recommended_title + " " + b.primary_keyword).lower():
                continue
            out.append(b)
        return out

    def _render_table(self) -> None:
        rows = self._filtered_blogs()
        self.table.setRowCount(len(rows))
        for r, b in enumerate(rows):
            vals = [
                b.blog_id,
                b.recommended_title or b.topic,
                b.primary_keyword,
                b.trend_classification,
                b.trend_direction,
                "RISING ALERT" if b.trend_alert else "Normal",
                f"{b.opportunity_score.total_score:.1f}" + (" *" if b.opportunity_score.is_provisional else ""),
                b.priority,
                b.discovery_date,
            ]
            for c, v in enumerate(vals):
                item = QTableWidgetItem(v)
                item.setData(Qt.UserRole, b.blog_id)
                if c in (0, 3, 4, 5, 6, 7, 8):
                    item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(r, c, item)
        if rows:
            self.table.selectRow(0)
        else:
            self.detail_box.setPlainText("No topics loaded yet. Configure and start a research session.")

    def _on_select(self) -> None:
        sel = self.table.selectedItems()
        if not sel:
            return
        bid = sel[0].data(Qt.UserRole)
        blog = next((b for b in self._blogs if b.blog_id == bid), None)
        if not blog:
            return
        sc = blog.opportunity_score
        src_lines = "\n".join(f"• {s.source_name}: {s.source_url}" for s in blog.sources[:6])
        text = (
            f"Topic: {blog.topic}\n"
            f"Recommended Title: {blog.recommended_title}\n"
            f"Main Idea: {blog.main_idea}\n"
            f"Unique Value Proposition: {blog.unique_value_proposition}\n\n"
            f"Trend Alert: {'YES — ' + blog.trend_alert_reason if blog.trend_alert else 'No'}\n"
            f"Supporting Evidence: {blog.supporting_evidence}\n\n"
            f"Opportunity Score ({sc.total_score}/100 — {sc.priority_label}"
            f"{' | PROVISIONAL' if sc.is_provisional else ''}):\n"
            f"  {sc.methodology_explanation}\n"
            + (
                "  Missing Metrics Disclosed: " + "; ".join(sc.missing_metrics_notes) + "\n"
                if sc.missing_metrics_notes
                else ""
            )
            + f"\nSupporting Sources:\n{src_lines}"
        )
        self.detail_box.setPlainText(text)
