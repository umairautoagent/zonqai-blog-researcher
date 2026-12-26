"""Native QPainter HiDPI visual charts for the ZonqAI Dashboard (zero external chart bloat)."""

from __future__ import annotations

from collections import Counter

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from src.core.models import BlogResearchRecord


class OpportunityScoreChartWidget(QWidget):
    """Vertical bar chart displaying 0-100 Opportunity Scores across researched blog topics."""

    def __init__(self) -> None:
        super().__init__()
        self._items: list[tuple[str, float, str]] = []
        self.setMinimumHeight(175)

    def set_blogs(self, blogs: list[BlogResearchRecord]) -> None:
        self._items = [
            (b.blog_id.replace("BLOG-", "B"), float(b.opportunity_score.total_score), b.priority)
            for b in blogs[:20]
        ]
        self.update()

    def paintEvent(self, _event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = self.rect()
        painter.fillRect(rect, QColor("#0B1324"))

        if not self._items:
            painter.setPen(QColor("#94A3B8"))
            painter.setFont(QFont("Segoe UI", 10))
            painter.drawText(rect, Qt.AlignCenter, "Run or load a 20-blog session to visualize Opportunity Scores")
            return

        left_pad, right_pad, top_pad, bottom_pad = 36, 14, 18, 28
        plot_w = max(40, rect.width() - left_pad - right_pad)
        plot_h = max(40, rect.height() - top_pad - bottom_pad)

        # Horizontal reference gridlines (0, 40, 60, 80, 100)
        grid_pen = QPen(QColor("#1E293B"), 1, Qt.DashLine)
        label_font = QFont("Segoe UI", 8)
        painter.setFont(label_font)
        for val in (0, 40, 60, 80, 100):
            y = top_pad + plot_h - (val / 100.0) * plot_h
            painter.setPen(grid_pen)
            painter.drawLine(int(left_pad), int(y), int(left_pad + plot_w), int(y))
            painter.setPen(QColor("#64748B"))
            painter.drawText(QRectF(2, y - 7, left_pad - 6, 14), Qt.AlignRight | Qt.AlignVCenter, str(val))

        n = len(self._items)
        slot_w = plot_w / max(1, n)
        bar_w = max(8.0, min(28.0, slot_w * 0.64))

        for idx, (label, score, priority) in enumerate(self._items):
            bar_h = max(2.0, (min(100.0, max(0.0, score)) / 100.0) * plot_h)
            x = left_pad + idx * slot_w + (slot_w - bar_w) / 2.0
            y = top_pad + plot_h - bar_h

            if score >= 80.0:
                color = QColor("#10B981")  # High Priority emerald
            elif score >= 60.0:
                color = QColor("#3B82F6")  # Good Opportunity blue
            elif score >= 40.0:
                color = QColor("#F59E0B")  # Moderate amber
            else:
                color = QColor("#EF4444")  # Low red

            painter.setPen(Qt.NoPen)
            painter.setBrush(color)
            painter.drawRoundedRect(QRectF(x, y, bar_w, bar_h), 3.0, 3.0)

            # X-axis blog label
            painter.setPen(QColor("#CBD5E1"))
            painter.drawText(
                QRectF(left_pad + idx * slot_w, top_pad + plot_h + 4, slot_w, 18),
                Qt.AlignCenter,
                label,
            )


class TopicClassificationChartWidget(QWidget):
    """Horizontal bar breakdown of discovered topics by Trend Classification."""

    PALETTE = [
        "#3B82F6",
        "#10B981",
        "#8B5CF6",
        "#F59E0B",
        "#06B6D4",
        "#EC4899",
    ]

    def __init__(self) -> None:
        super().__init__()
        self._counts: list[tuple[str, int]] = []
        self._total = 0
        self.setMinimumHeight(175)

    def set_blogs(self, blogs: list[BlogResearchRecord]) -> None:
        counts = Counter(b.trend_classification for b in blogs)
        self._counts = counts.most_common()
        self._total = len(blogs)
        self.update()

    def paintEvent(self, _event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = self.rect()
        painter.fillRect(rect, QColor("#0B1324"))

        if not self._counts or self._total == 0:
            painter.setPen(QColor("#94A3B8"))
            painter.setFont(QFont("Segoe UI", 10))
            painter.drawText(rect, Qt.AlignCenter, "Topic classification distribution will appear here")
            return

        pad_x, pad_y = 14, 14
        label_w = 130
        count_w = 56
        bar_area_w = max(50, rect.width() - pad_x * 2 - label_w - count_w)
        row_h = max(22.0, min(32.0, (rect.height() - pad_y * 2) / max(1, len(self._counts))))

        font = QFont("Segoe UI", 9)
        painter.setFont(font)
        max_cnt = max(cnt for _, cnt in self._counts)

        for idx, (cls_name, cnt) in enumerate(self._counts):
            y = pad_y + idx * row_h
            painter.setPen(QColor("#E2E8F0"))
            painter.drawText(
                QRectF(pad_x, y, label_w - 8, row_h),
                Qt.AlignLeft | Qt.AlignVCenter,
                cls_name,
            )

            # Track background
            track_rect = QRectF(pad_x + label_w, y + row_h * 0.22, bar_area_w, row_h * 0.56)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("#1E293B"))
            painter.drawRoundedRect(track_rect, 4.0, 4.0)

            # Filled bar
            fill_w = max(6.0, (cnt / max(1, max_cnt)) * bar_area_w)
            fill_rect = QRectF(pad_x + label_w, y + row_h * 0.22, fill_w, row_h * 0.56)
            painter.setBrush(QColor(self.PALETTE[idx % len(self.PALETTE)]))
            painter.drawRoundedRect(fill_rect, 4.0, 4.0)

            pct = int(round((cnt / self._total) * 100))
            painter.setPen(QColor("#CBD5E1"))
            painter.drawText(
                QRectF(pad_x + label_w + bar_area_w + 6, y, count_w, row_h),
                Qt.AlignLeft | Qt.AlignVCenter,
                f"{cnt} ({pct}%)",
            )
