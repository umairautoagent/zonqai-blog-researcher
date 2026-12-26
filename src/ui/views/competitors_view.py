"""View 5: Competitor SERP Analysis & Competitor Content Gap Finder."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.core.models import BlogResearchRecord, ResearchSession


class CompetitorsView(QWidget):
    """Displays observed competitor pages and highlights actionable content gaps."""

    def __init__(self) -> None:
        super().__init__()
        self._blogs: list[BlogResearchRecord] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        hdr = QHBoxLayout()
        title = QLabel("Competitor Analysis & Content Gap Finder")
        title.setObjectName("SectionTitle")
        hdr.addWidget(title)
        hdr.addStretch()

        self.cb_blog = QComboBox()
        self.cb_blog.setMinimumWidth(340)
        self.cb_blog.currentIndexChanged.connect(self._render)
        hdr.addWidget(self.cb_blog)
        layout.addLayout(hdr)

        gap_card = QFrame()
        gap_card.setObjectName("Card")
        gl = QVBoxLayout(gap_card)
        gh = QLabel("Competitor Content Gap Finder Summary")
        gh.setObjectName("CardTitle")
        self.gap_box = QTextEdit()
        self.gap_box.setReadOnly(True)
        self.gap_box.setMaximumHeight(95)
        gl.addWidget(gh)
        gl.addWidget(self.gap_box)
        layout.addWidget(gap_card)

        self.table = QTableWidget(0, 9)
        self.table.setHorizontalHeaderLabels(
            [
                "Website",
                "Page Title",
                "Type",
                "Depth",
                "Words",
                "Published/Updated",
                "Strengths",
                "Weaknesses & Missing Info",
                "URL",
            ]
        )
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(7, QHeaderView.Stretch)
        for c in (0, 2, 3, 4, 5, 6, 8):
            self.table.horizontalHeader().setSectionResizeMode(c, QHeaderView.ResizeToContents)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.table, 1)

    def load_session(self, session: ResearchSession | None) -> None:
        self._blogs = list(session.blogs) if session else []
        self.cb_blog.blockSignals(True)
        self.cb_blog.clear()
        for b in self._blogs:
            self.cb_blog.addItem(f"{b.blog_id} — {b.topic[:65]}", b.blog_id)
        self.cb_blog.blockSignals(False)
        self._render()

    def _render(self) -> None:
        bid = self.cb_blog.currentData()
        blog = next((b for b in self._blogs if b.blog_id == bid), None)
        if not blog:
            self.gap_box.setPlainText("No competitor analysis loaded yet.")
            self.table.setRowCount(0)
            return

        self.gap_box.setPlainText(
            f"Competition Level: {blog.competition_level}\n"
            f"Content Gap Opportunity: {blog.content_gap_summary}"
        )
        self.table.setRowCount(len(blog.competitors))
        for r, comp in enumerate(blog.competitors):
            vals = [
                comp.website_name,
                comp.page_title,
                comp.content_type,
                f"{comp.content_depth} ({comp.access_status})",
                str(comp.word_count_observed) if comp.word_count_observed > 0 else "N/A",
                comp.publication_update_date,
                comp.content_strengths,
                f"Weaknesses: {comp.content_weaknesses} | Missing: {comp.missing_information}",
                comp.page_url,
            ]
            for c, v in enumerate(vals):
                item = QTableWidgetItem(v)
                if c in (2, 3, 4, 5):
                    item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(r, c, item)
