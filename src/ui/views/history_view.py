"""View 8: SQLite Research History, Resume Interrupted Sessions, and Database Backups."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class HistoryView(QWidget):
    """Displays saved SQLite research sessions with load, resume, delete, and backup actions."""

    load_session_requested = Signal(str)
    resume_session_requested = Signal(str)
    delete_session_requested = Signal(str)
    backup_db_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        hdr = QHBoxLayout()
        title = QLabel("Research History & SQLite Project Manager")
        title.setObjectName("SectionTitle")
        hdr.addWidget(title)
        hdr.addStretch()

        btn_load = QPushButton("Open Selected Session")
        btn_load.setObjectName("PrimaryButton")
        btn_load.clicked.connect(self._emit_load)

        btn_resume = QPushButton("Resume Interrupted Session")
        btn_resume.setObjectName("SuccessButton")
        btn_resume.clicked.connect(self._emit_resume)

        btn_backup = QPushButton("Backup SQLite Database")
        btn_backup.clicked.connect(self.backup_db_requested.emit)

        btn_del = QPushButton("Delete Selected")
        btn_del.setObjectName("DangerButton")
        btn_del.clicked.connect(self._emit_delete)

        for btn in (btn_load, btn_resume, btn_backup, btn_del):
            hdr.addWidget(btn)
        layout.addLayout(hdr)

        self.table = QTableWidget(0, 9)
        self.table.setHorizontalHeaderLabels(
            [
                "Session Name",
                "Niche",
                "Country",
                "Mode",
                "Status",
                "Progress",
                "Blogs",
                "Avg Score",
                "Last Updated",
            ]
        )
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        for c in range(1, 9):
            self.table.horizontalHeader().setSectionResizeMode(c, QHeaderView.ResizeToContents)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.doubleClicked.connect(self._emit_load)
        layout.addWidget(self.table, 1)

    def refresh(self, sessions: list[dict[str, Any]]) -> None:
        self.table.setRowCount(len(sessions))
        for r, s in enumerate(sessions):
            vals = [
                str(s["name"]),
                str(s["niche"]),
                str(s["country"]),
                str(s["mode"]),
                str(s["status"]),
                f"{s['progress_percent']}%",
                str(s["blog_count"]),
                f"{s['avg_score']:.1f}",
                str(s["updated_at"]),
            ]
            for c, v in enumerate(vals):
                item = QTableWidgetItem(v)
                item.setData(Qt.UserRole, s["session_id"])
                if c >= 2:
                    item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(r, c, item)

    def _selected_id(self) -> str | None:
        sel = self.table.selectedItems()
        if not sel:
            return None
        return str(sel[0].data(Qt.UserRole))

    def _emit_load(self) -> None:
        sid = self._selected_id()
        if sid:
            self.load_session_requested.emit(sid)

    def _emit_resume(self) -> None:
        sid = self._selected_id()
        if sid:
            self.resume_session_requested.emit(sid)

    def _emit_delete(self) -> None:
        sid = self._selected_id()
        if sid:
            self.delete_session_requested.emit(sid)
