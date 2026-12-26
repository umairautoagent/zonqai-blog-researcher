"""View 9: Pre-Export Validation Checklist, Content Calendar Preview & Excel Export."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.core.models import ResearchSession, ValidationReport


class ExportView(QWidget):
    """Displays pre-export validation checks, WordPress content calendar, and export triggers."""

    export_excel_requested = Signal()
    export_wp_drafts_requested = Signal()
    push_wp_draft_requested = Signal(str)  # blog_id
    open_folder_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        hdr = QHBoxLayout()
        title = QLabel("Validation, Content Calendar & Excel Export")
        title.setObjectName("SectionTitle")
        hdr.addWidget(title)
        hdr.addStretch()

        self.btn_export = QPushButton("Export 8-Sheet Excel Workbook (.xlsx)")
        self.btn_export.setObjectName("SuccessButton")
        self.btn_export.clicked.connect(self.export_excel_requested.emit)

        self.btn_wp = QPushButton("Export WP Drafts JSON")
        self.btn_wp.clicked.connect(self.export_wp_drafts_requested.emit)

        self.btn_wp_push = QPushButton("Send Selected Row to WP Draft")
        self.btn_wp_push.clicked.connect(self._emit_wp_push)

        self.btn_folder = QPushButton("Open Export Folder")
        self.btn_folder.clicked.connect(self.open_folder_requested.emit)

        hdr.addWidget(self.btn_export)
        hdr.addWidget(self.btn_wp)
        hdr.addWidget(self.btn_wp_push)
        hdr.addWidget(self.btn_folder)
        layout.addLayout(hdr)

        # Validation Status Card
        val_card = QFrame()
        val_card.setObjectName("Card")
        vl = QVBoxLayout(val_card)
        self.lbl_val_summary = QLabel("Pre-Export Validation: Load or complete a 20-blog research session.")
        self.lbl_val_summary.setObjectName("CardTitle")
        self.val_table = QTableWidget(0, 3)
        self.val_table.setHorizontalHeaderLabels(["Validation Rule", "Status", "Details"])
        self.val_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.val_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.val_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.val_table.setAlternatingRowColors(True)
        self.val_table.setEditTriggers(QTableWidget.NoEditTriggers)
        vl.addWidget(self.lbl_val_summary)
        vl.addWidget(self.val_table)
        layout.addWidget(val_card, 2)

        # Content Calendar Preview Card
        cal_card = QFrame()
        cal_card.setObjectName("Card")
        cl = QVBoxLayout(cal_card)
        ch = QLabel("WordPress Content Calendar Preview (Sheet 8)")
        ch.setObjectName("CardTitle")
        self.cal_table = QTableWidget(0, 7)
        self.cal_table.setHorizontalHeaderLabels(
            ["Seq", "Blog ID", "Recommended Title", "Category", "Publish Date", "Priority", "WP Type"]
        )
        self.cal_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        for c in (0, 1, 3, 4, 5, 6):
            self.cal_table.horizontalHeader().setSectionResizeMode(c, QHeaderView.ResizeToContents)
        self.cal_table.setAlternatingRowColors(True)
        self.cal_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.cal_table.setEditTriggers(QTableWidget.NoEditTriggers)
        cl.addWidget(ch)
        cl.addWidget(self.cal_table)
        layout.addWidget(cal_card, 2)

    def _emit_wp_push(self) -> None:
        sel = self.cal_table.selectedItems()
        if not sel:
            if self.cal_table.rowCount() > 0:
                item = self.cal_table.item(0, 1)
                if item:
                    self.push_wp_draft_requested.emit(item.text())
            return
        row = sel[0].row()
        item = self.cal_table.item(row, 1)
        if item:
            self.push_wp_draft_requested.emit(item.text())

    def refresh(
        self,
        session: ResearchSession | None,
        report: ValidationReport | None,
    ) -> None:
        if not session or not report:
            self.lbl_val_summary.setText("Pre-Export Validation: No active research session.")
            self.val_table.setRowCount(0)
            self.cal_table.setRowCount(0)
            return

        status_txt = "READY FOR EXCEL EXPORT" if report.is_valid else "ACTION REQUIRED BEFORE EXPORT"
        self.lbl_val_summary.setText(
            f"Pre-Export Validation: {status_txt} ({report.blog_count} blogs, {report.unique_topics} unique topics)"
        )
        self.val_table.setRowCount(len(report.issues))
        for r, issue in enumerate(report.issues):
            self.val_table.setItem(r, 0, QTableWidgetItem(issue.rule_name))
            badge = "PASS" if issue.passed else ("INFO" if issue.severity == "info" else "FAIL")
            st = QTableWidgetItem(badge)
            st.setTextAlignment(Qt.AlignCenter)
            self.val_table.setItem(r, 1, st)
            self.val_table.setItem(r, 2, QTableWidgetItem(issue.details))

        self.cal_table.setRowCount(len(session.calendar))
        for r, entry in enumerate(session.calendar):
            vals = [
                str(entry.publishing_sequence),
                entry.blog_id,
                entry.recommended_title,
                entry.category,
                entry.suggested_publication_date,
                entry.priority,
                entry.wordpress_type,
            ]
            for c, v in enumerate(vals):
                item = QTableWidgetItem(v)
                if c in (0, 1, 4, 5, 6):
                    item.setTextAlignment(Qt.AlignCenter)
                self.cal_table.setItem(r, c, item)
