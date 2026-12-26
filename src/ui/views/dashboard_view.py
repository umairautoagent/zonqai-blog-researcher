"""View 1: Executive Dashboard showing KPIs, source health, live progress log, and recent exports."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.core.models import ResearchSession
from src.ui.widgets.charts import (
    OpportunityScoreChartWidget,
    TopicClassificationChartWidget,
)


class DashboardView(QWidget):
    """Executive overview of research metrics, live progress, source health, and recent exports."""

    start_new_clicked = Signal()
    open_export_clicked = Signal()

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(14)

        # Header Row
        hdr = QHBoxLayout()
        title = QLabel("Executive Research Dashboard")
        title.setObjectName("SectionTitle")
        hdr.addWidget(title)
        hdr.addStretch()

        btn_new = QPushButton("Configure New Research")
        btn_new.setObjectName("PrimaryButton")
        btn_new.clicked.connect(self.start_new_clicked.emit)
        hdr.addWidget(btn_new)

        btn_exp = QPushButton("Go to Excel Export")
        btn_exp.setObjectName("SuccessButton")
        btn_exp.clicked.connect(self.open_export_clicked.emit)
        hdr.addWidget(btn_exp)
        layout.addLayout(hdr)

        # KPI Cards Grid
        kpi_grid = QGridLayout()
        kpi_grid.setSpacing(12)
        self.kpi_labels: dict[str, QLabel] = {}
        kpi_specs = [
            ("total_blogs", "Total Blogs Researched"),
            ("total_sessions", "Research Sessions"),
            ("high_priority", "High-Priority Opportunities (80+)"),
            ("total_keywords", "Keywords Mined"),
            ("total_exports", "Excel Reports Exported"),
            ("active_status", "Active Session Status"),
        ]
        for idx, (key, caption) in enumerate(kpi_specs):
            card = QFrame()
            card.setObjectName("Card")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(14, 12, 14, 12)
            val_lbl = QLabel("0" if key != "active_status" else "Idle")
            val_lbl.setObjectName("KpiValue")
            cap_lbl = QLabel(caption)
            cap_lbl.setObjectName("KpiLabel")
            cl.addWidget(val_lbl)
            cl.addWidget(cap_lbl)
            self.kpi_labels[key] = val_lbl
            kpi_grid.addWidget(card, idx // 3, idx % 3)
        layout.addLayout(kpi_grid)

        # Visual Charts Row (Opportunity Scores + Topic Classifications)
        charts_row = QHBoxLayout()
        charts_row.setSpacing(12)

        score_chart_card = QFrame()
        score_chart_card.setObjectName("Card")
        sc_lay = QVBoxLayout(score_chart_card)
        sc_hdr = QLabel("Opportunity Scores by Blog Topic (0-100)")
        sc_hdr.setObjectName("CardTitle")
        self.score_chart = OpportunityScoreChartWidget()
        sc_lay.addWidget(sc_hdr)
        sc_lay.addWidget(self.score_chart)
        charts_row.addWidget(score_chart_card, 3)

        cls_chart_card = QFrame()
        cls_chart_card.setObjectName("Card")
        cc_lay = QVBoxLayout(cls_chart_card)
        cc_hdr = QLabel("Topic Distribution by Classification")
        cc_hdr.setObjectName("CardTitle")
        self.cls_chart = TopicClassificationChartWidget()
        cc_lay.addWidget(cc_hdr)
        cc_lay.addWidget(self.cls_chart)
        charts_row.addWidget(cls_chart_card, 2)
        layout.addLayout(charts_row, 2)

        # Middle split: Live Research Activity Log + Source Availability Health
        mid = QHBoxLayout()
        mid.setSpacing(12)

        log_card = QFrame()
        log_card.setObjectName("Card")
        log_lay = QVBoxLayout(log_card)
        log_hdr = QLabel("Live Research Activity & Progress Feed")
        log_hdr.setObjectName("CardTitle")
        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setPlaceholderText("Start a research run to view real-time source discovery, scoring, and checkpoint progress...")
        log_lay.addWidget(log_hdr)
        log_lay.addWidget(self.log_box)
        mid.addWidget(log_card, 3)

        health_card = QFrame()
        health_card.setObjectName("Card")
        health_lay = QVBoxLayout(health_card)
        health_hdr = QLabel("Research Source Availability")
        health_hdr.setObjectName("CardTitle")
        self.health_table = QTableWidget(0, 4)
        self.health_table.setHorizontalHeaderLabels(["Source", "Status", "Items", "Notes"])
        self.health_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.health_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.health_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.health_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.health_table.setAlternatingRowColors(True)
        health_lay.addWidget(health_hdr)
        health_lay.addWidget(self.health_table)
        mid.addWidget(health_card, 2)
        layout.addLayout(mid, 2)

        # Bottom card: Recent Excel Exports
        exp_card = QFrame()
        exp_card.setObjectName("Card")
        exp_lay = QVBoxLayout(exp_card)
        exp_hdr = QLabel("Recent Excel Exports")
        exp_hdr.setObjectName("CardTitle")
        self.exports_table = QTableWidget(0, 4)
        self.exports_table.setHorizontalHeaderLabels(["Exported At", "Session", "Blogs", "File Path"])
        self.exports_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.exports_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.exports_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.exports_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.exports_table.setAlternatingRowColors(True)
        self.exports_table.setMaximumHeight(165)
        exp_lay.addWidget(exp_hdr)
        exp_lay.addWidget(self.exports_table)
        layout.addWidget(exp_card, 1)

    def append_log(self, message: str) -> None:
        self.log_box.appendPlainText(message)

    def clear_log(self) -> None:
        self.log_box.clear()

    def refresh(
        self,
        stats: dict[str, Any],
        recent_exports: list[dict[str, Any]],
        active_session: ResearchSession | None,
    ) -> None:
        self.kpi_labels["total_blogs"].setText(str(stats.get("total_blogs", 0)))
        self.kpi_labels["total_sessions"].setText(str(stats.get("total_sessions", 0)))
        self.kpi_labels["high_priority"].setText(str(stats.get("high_priority_opportunities", 0)))
        self.kpi_labels["total_keywords"].setText(str(stats.get("total_keywords", 0)))
        self.kpi_labels["total_exports"].setText(str(stats.get("total_exports", 0)))

        if active_session:
            self.score_chart.set_blogs(active_session.blogs)
            self.cls_chart.set_blogs(active_session.blogs)
            self.kpi_labels["active_status"].setText(
                f"{active_session.status} ({len(active_session.blogs)}/{active_session.config.topic_count})"
            )
            self.health_table.setRowCount(len(active_session.source_health))
            for r, h in enumerate(active_session.source_health):
                self.health_table.setItem(r, 0, QTableWidgetItem(h.source_name))
                st = QTableWidgetItem(h.status)
                st.setTextAlignment(Qt.AlignCenter)
                self.health_table.setItem(r, 1, st)
                cnt = QTableWidgetItem(str(h.items_collected))
                cnt.setTextAlignment(Qt.AlignCenter)
                self.health_table.setItem(r, 2, cnt)
                self.health_table.setItem(r, 3, QTableWidgetItem(h.message or "OK"))
        else:
            self.score_chart.set_blogs([])
            self.cls_chart.set_blogs([])
            self.kpi_labels["active_status"].setText("Ready")
            self.health_table.setRowCount(0)

        self.exports_table.setRowCount(len(recent_exports))
        for r, item in enumerate(recent_exports):
            self.exports_table.setItem(r, 0, QTableWidgetItem(str(item.get("exported_at", ""))))
            self.exports_table.setItem(r, 1, QTableWidgetItem(str(item.get("session_name", ""))))
            self.exports_table.setItem(r, 2, QTableWidgetItem(str(item.get("blog_count", 0))))
            self.exports_table.setItem(r, 3, QTableWidgetItem(str(item.get("file_path", ""))))
