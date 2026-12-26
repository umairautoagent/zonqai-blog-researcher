"""Modern corporate dark and light QSS themes for Windows 10/11 PySide6 UI."""

from __future__ import annotations


DARK_STYLESHEET = """
QMainWindow, QWidget {
    background-color: #0F172A;
    color: #E2E8F0;
    font-family: "Segoe UI", "Inter", Arial, sans-serif;
    font-size: 13px;
}

#Sidebar {
    background-color: #111C33;
    border-right: 1px solid #1E293B;
}

#BrandTitle {
    font-size: 17px;
    font-weight: 700;
    color: #F8FAFC;
    padding: 4px 0px;
}

#BrandSubtitle {
    font-size: 11px;
    color: #94A3B8;
}

QPushButton#NavButton {
    text-align: left;
    padding: 10px 14px;
    border: none;
    border-radius: 8px;
    background-color: transparent;
    color: #CBD5E1;
    font-weight: 500;
}

QPushButton#NavButton:hover {
    background-color: #1E293B;
    color: #FFFFFF;
}

QPushButton#NavButton[active="true"] {
    background-color: #2563EB;
    color: #FFFFFF;
    font-weight: 600;
}

#TopToolbar {
    background-color: #131F38;
    border-bottom: 1px solid #1E293B;
}

QPushButton {
    background-color: #1E293B;
    color: #F1F5F9;
    border: 1px solid #334155;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #293852;
    border-color: #475569;
}

QPushButton:disabled {
    background-color: #162033;
    color: #64748B;
    border-color: #1E293B;
}

QPushButton#PrimaryButton {
    background-color: #2563EB;
    border: 1px solid #3B82F6;
    color: #FFFFFF;
}

QPushButton#PrimaryButton:hover {
    background-color: #1D4ED8;
}

QPushButton#SuccessButton {
    background-color: #059669;
    border: 1px solid #10B981;
    color: #FFFFFF;
}

QPushButton#SuccessButton:hover {
    background-color: #047857;
}

QPushButton#DangerButton {
    background-color: #DC2626;
    border: 1px solid #EF4444;
    color: #FFFFFF;
}

QPushButton#DangerButton:hover {
    background-color: #B91C1C;
}

QFrame#Card {
    background-color: #16223A;
    border: 1px solid #24324D;
    border-radius: 10px;
}

QLabel#SectionTitle {
    font-size: 18px;
    font-weight: 700;
    color: #F8FAFC;
}

QLabel#CardTitle {
    font-size: 13px;
    font-weight: 700;
    color: #93C5FD;
}

QLabel#KpiValue {
    font-size: 24px;
    font-weight: 700;
    color: #F8FAFC;
}

QLabel#KpiLabel {
    font-size: 11px;
    color: #94A3B8;
}

QLineEdit, QComboBox, QSpinBox, QTextEdit, QPlainTextEdit {
    background-color: #0B1324;
    color: #F1F5F9;
    border: 1px solid #334155;
    border-radius: 6px;
    padding: 6px 8px;
}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QTextEdit:focus, QPlainTextEdit:focus {
    border: 1px solid #3B82F6;
}

QTableWidget, QTreeWidget {
    background-color: #0B1324;
    alternate-background-color: #111C33;
    color: #E2E8F0;
    border: 1px solid #24324D;
    border-radius: 6px;
    gridline-color: #1E293B;
    selection-background-color: #1D4ED8;
    selection-color: #FFFFFF;
}

QHeaderView::section {
    background-color: #1B2B4B;
    color: #F8FAFC;
    padding: 7px 8px;
    border: 1px solid #24324D;
    font-weight: 600;
}

QTabWidget::pane {
    border: 1px solid #24324D;
    background-color: #131F38;
    border-radius: 6px;
}

QTabBar::tab {
    background-color: #1E293B;
    color: #CBD5E1;
    padding: 8px 14px;
    margin-right: 3px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
}

QTabBar::tab:selected {
    background-color: #2563EB;
    color: #FFFFFF;
    font-weight: 600;
}

QProgressBar {
    background-color: #0B1324;
    border: 1px solid #334155;
    border-radius: 6px;
    text-align: center;
    color: #F8FAFC;
    height: 18px;
    font-weight: 600;
}

QProgressBar::chunk {
    background-color: #2563EB;
    border-radius: 5px;
}

QGroupBox {
    border: 1px solid #24324D;
    border-radius: 8px;
    margin-top: 10px;
    padding-top: 10px;
    font-weight: 600;
    color: #93C5FD;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 6px;
}
"""

LIGHT_STYLESHEET = """
QMainWindow, QWidget {
    background-color: #F8FAFC;
    color: #0F172A;
    font-family: "Segoe UI", "Inter", Arial, sans-serif;
    font-size: 13px;
}

#Sidebar {
    background-color: #1B365D;
    border-right: 1px solid #CBD5E1;
}

#BrandTitle {
    font-size: 17px;
    font-weight: 700;
    color: #FFFFFF;
    padding: 4px 0px;
}

#BrandSubtitle {
    font-size: 11px;
    color: #CBD5E1;
}

QPushButton#NavButton {
    text-align: left;
    padding: 10px 14px;
    border: none;
    border-radius: 8px;
    background-color: transparent;
    color: #E2E8F0;
    font-weight: 500;
}

QPushButton#NavButton:hover {
    background-color: #2B4C7E;
    color: #FFFFFF;
}

QPushButton#NavButton[active="true"] {
    background-color: #FFFFFF;
    color: #1B365D;
    font-weight: 700;
}

#TopToolbar {
    background-color: #FFFFFF;
    border-bottom: 1px solid #E2E8F0;
}

QPushButton {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #F1F5F9;
}

QPushButton#PrimaryButton {
    background-color: #1D4ED8;
    border: 1px solid #1D4ED8;
    color: #FFFFFF;
}

QPushButton#SuccessButton {
    background-color: #059669;
    border: 1px solid #059669;
    color: #FFFFFF;
}

QPushButton#DangerButton {
    background-color: #DC2626;
    border: 1px solid #DC2626;
    color: #FFFFFF;
}

QFrame#Card {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
}

QLabel#SectionTitle {
    font-size: 18px;
    font-weight: 700;
    color: #1B365D;
}

QLabel#CardTitle {
    font-size: 13px;
    font-weight: 700;
    color: #1D4ED8;
}

QLabel#KpiValue {
    font-size: 24px;
    font-weight: 700;
    color: #0F172A;
}

QLabel#KpiLabel {
    font-size: 11px;
    color: #64748B;
}

QLineEdit, QComboBox, QSpinBox, QTextEdit, QPlainTextEdit {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 6px 8px;
}

QTableWidget {
    background-color: #FFFFFF;
    alternate-background-color: #F8FAFC;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    gridline-color: #E2E8F0;
}

QHeaderView::section {
    background-color: #1B365D;
    color: #FFFFFF;
    padding: 7px 8px;
    border: 1px solid #CBD5E1;
    font-weight: 600;
}

QProgressBar {
    background-color: #E2E8F0;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    text-align: center;
    color: #0F172A;
    height: 18px;
    font-weight: 600;
}

QProgressBar::chunk {
    background-color: #1D4ED8;
    border-radius: 5px;
}
"""


def get_stylesheet(theme: str = "dark") -> str:
    return LIGHT_STYLESHEET if theme == "light" else DARK_STYLESHEET
