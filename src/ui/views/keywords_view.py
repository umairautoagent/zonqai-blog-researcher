"""View 4: Keyword Research & Search Intent Explorer."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.core.models import BlogResearchRecord, ResearchSession


class KeywordsView(QWidget):
    """Filterable explorer for Primary, Secondary, Long-tail, Semantic, and Question keywords."""

    def __init__(self) -> None:
        super().__init__()
        self._blogs: list[BlogResearchRecord] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        hdr = QHBoxLayout()
        title = QLabel("Keyword Research & Search Intent")
        title.setObjectName("SectionTitle")
        hdr.addWidget(title)
        hdr.addStretch()

        self.cb_blog = QComboBox()
        self.cb_blog.setMinimumWidth(240)
        self.cb_blog.currentIndexChanged.connect(self._render)

        self.cb_type = QComboBox()
        self.cb_type.addItems(["All Types", "Primary", "Secondary", "Long-tail", "Semantic", "Question"])
        self.cb_type.currentIndexChanged.connect(self._render)

        self.ed_filter = QLineEdit()
        self.ed_filter.setPlaceholderText("Search keywords...")
        self.ed_filter.setFixedWidth(180)
        self.ed_filter.textChanged.connect(self._render)

        hdr.addWidget(self.cb_blog)
        hdr.addWidget(self.cb_type)
        hdr.addWidget(self.ed_filter)
        layout.addLayout(hdr)

        self.table = QTableWidget(0, 10)
        self.table.setHorizontalHeaderLabels(
            [
                "Blog ID",
                "Keyword",
                "Type",
                "Search Intent",
                "Search Volume",
                "Volume Source",
                "Difficulty",
                "CPC",
                "Trend",
                "Retrieved",
            ]
        )
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        for c in (0, 2, 3, 4, 5, 6, 7, 8, 9):
            self.table.horizontalHeader().setSectionResizeMode(c, QHeaderView.ResizeToContents)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.table, 3)

        intent_card = QFrame()
        intent_card.setObjectName("Card")
        il = QVBoxLayout(intent_card)
        ih = QLabel("Search Intent Analysis (Selected Blog)")
        ih.setObjectName("CardTitle")
        self.intent_box = QTextEdit()
        self.intent_box.setReadOnly(True)
        self.intent_box.setMaximumHeight(165)
        il.addWidget(ih)
        il.addWidget(self.intent_box)
        layout.addWidget(intent_card, 1)

    def load_session(self, session: ResearchSession | None) -> None:
        self._blogs = list(session.blogs) if session else []
        self.cb_blog.blockSignals(True)
        self.cb_blog.clear()
        self.cb_blog.addItem("All Blogs (Combined)", "__ALL__")
        for b in self._blogs:
            self.cb_blog.addItem(f"{b.blog_id} — {b.primary_keyword}", b.blog_id)
        self.cb_blog.blockSignals(False)
        self._render()

    def _render(self) -> None:
        selected_bid = self.cb_blog.currentData() or "__ALL__"
        ktype = self.cb_type.currentText()
        q = self.ed_filter.text().strip().lower()

        rows = []
        selected_blog: BlogResearchRecord | None = None
        for b in self._blogs:
            if selected_bid != "__ALL__" and b.blog_id != selected_bid:
                continue
            if selected_bid == b.blog_id:
                selected_blog = b
            for kw in b.keywords:
                if ktype != "All Types" and kw.keyword_type != ktype:
                    continue
                if q and q not in kw.keyword.lower():
                    continue
                rows.append((b.blog_id, kw))

        self.table.setRowCount(len(rows))
        for r, (bid, kw) in enumerate(rows):
            vals = [
                bid,
                kw.keyword,
                kw.keyword_type,
                kw.search_intent,
                kw.search_volume,
                kw.search_volume_source,
                kw.keyword_difficulty,
                kw.cpc,
                kw.trend_direction,
                kw.data_retrieval_date,
            ]
            for c, v in enumerate(vals):
                item = QTableWidgetItem(v)
                if c in (0, 2, 3, 8, 9):
                    item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(r, c, item)

        target_blog = selected_blog or (self._blogs[0] if self._blogs else None)
        if target_blog:
            ia = target_blog.intent_analysis
            self.intent_box.setPlainText(
                f"[{target_blog.blog_id}] Primary Intent: {ia.primary_intent}\n"
                f"Why Audience Searches: {ia.search_reason}\n"
                f"Main Problem: {ia.user_main_problem}\n"
                f"User Expectations: {ia.user_expectations}\n"
                f"Must-Answer Questions: {'; '.join(ia.questions_to_answer)}\n"
                f"Desired Outcome: {ia.desired_outcome}"
            )
        else:
            self.intent_box.setPlainText("No keyword data loaded yet.")
