"""Corporate-formatted 8-worksheet MS Excel workbook generator for ZonqAI Blog Researcher."""

from __future__ import annotations

import math
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.chart import BarChart, PieChart, Reference
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.worksheet.worksheet import Worksheet

from src.core.logging_utils import get_logger
from src.core.models import ResearchSession, ValidationReport
from src.engine.validator import ExportValidator

logger = get_logger("export.excel")

# Corporate Color Palette (Navy / Slate / Soft Neutral)
NAVY_DARK = "1B365D"
NAVY_ACCENT = "2B547E"
SLATE_SUBHEADER = "334E68"
ICE_FILL = "EEF4FA"
ZEBRA_FILL = "F7FAFC"
WHITE = "FFFFFF"
BORDER_COLOR = "CBD5E1"
LINK_BLUE = "0B57D0"

GREEN_BG = "DCFCE7"
GREEN_FG = "166534"
BLUE_BG = "DBEAFE"
BLUE_FG = "1E40AF"
AMBER_BG = "FEF3C7"
AMBER_FG = "92400E"
RED_BG = "FEE2E2"
RED_FG = "991B1B"

FONT_FAMILY = "Calibri"

THIN_BORDER = Border(
    left=Side(style="thin", color=BORDER_COLOR),
    right=Side(style="thin", color=BORDER_COLOR),
    top=Side(style="thin", color=BORDER_COLOR),
    bottom=Side(style="thin", color=BORDER_COLOR),
)

HEADER_FONT = Font(name=FONT_FAMILY, size=11, bold=True, color=WHITE)
HEADER_FILL = PatternFill(start_color=NAVY_DARK, end_color=NAVY_DARK, fill_type="solid")
SUBHEADER_FONT = Font(name=FONT_FAMILY, size=11, bold=True, color=NAVY_DARK)
SUBHEADER_FILL = PatternFill(start_color=ICE_FILL, end_color=ICE_FILL, fill_type="solid")
BODY_FONT = Font(name=FONT_FAMILY, size=10, color="1E293B")
BOLD_FONT = Font(name=FONT_FAMILY, size=10, bold=True, color="0F172A")
LINK_FONT = Font(name=FONT_FAMILY, size=10, color=LINK_BLUE, underline="single")
ZEBRA_PATTERN = PatternFill(start_color=ZEBRA_FILL, end_color=ZEBRA_FILL, fill_type="solid")
WHITE_PATTERN = PatternFill(start_color=WHITE, end_color=WHITE, fill_type="solid")


def default_report_filename(export_dir: Path) -> Path:
    stamp = datetime.now().strftime("%Y_%m_%d")
    export_dir.mkdir(parents=True, exist_ok=True)
    candidate = export_dir / f"AI_Blog_Research_Report_{stamp}.xlsx"
    if not candidate.exists():
        return candidate
    idx = 2
    while True:
        alt = export_dir / f"AI_Blog_Research_Report_{stamp}_v{idx}.xlsx"
        if not alt.exists():
            return alt
        idx += 1


def _sanitize_excel_value(val: Any) -> Any:
    """Prevent accidental Excel formula injection while keeping clean text/numbers."""
    if isinstance(val, str):
        cleaned = val.replace("\x00", "").strip()
        if cleaned and cleaned[0] in ("=", "+", "-", "@") and not cleaned.startswith("http"):
            # Allow negative numbers to stay numeric, prefix plain text starting with formula chars
            try:
                float(cleaned)
                return cleaned
            except ValueError:
                return "'" + cleaned
        return cleaned
    return val


def _style_table_sheet(
    ws: Worksheet,
    headers: list[str],
    rows: list[list[Any]],
    *,
    table_name: str,
    col_widths: dict[int, float] | None = None,
    hyperlink_cols: set[int] | None = None,
    priority_col: int | None = None,
    score_col: int | None = None,
    center_cols: set[int] | None = None,
) -> None:
    """Write headers + rows, apply corporate styling, Excel Table, auto-filters, widths, and row heights."""
    hyperlink_cols = hyperlink_cols or set()
    center_cols = center_cols or set()
    col_widths = col_widths or {}

    ws.views.sheetView[0].showGridLines = True
    ws.freeze_panes = "A2"

    # Write header row
    for c_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=c_idx, value=h)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws.row_dimensions[1].height = 30

    # Write data rows
    for r_offset, row_data in enumerate(rows, start=2):
        is_zebra = (r_offset % 2 == 1)
        row_fill = ZEBRA_PATTERN if is_zebra else WHITE_PATTERN
        for c_idx, raw_val in enumerate(row_data, start=1):
            val = _sanitize_excel_value(raw_val)
            cell = ws.cell(row=r_offset, column=c_idx, value=val)
            cell.border = THIN_BORDER
            cell.fill = row_fill

            if c_idx in hyperlink_cols and isinstance(raw_val, str) and raw_val.startswith(("http://", "https://")):
                cell.hyperlink = raw_val
                cell.font = LINK_FONT
                cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
            else:
                cell.font = BOLD_FONT if c_idx == 1 else BODY_FONT
                horiz = "center" if c_idx in center_cols else "left"
                cell.alignment = Alignment(horizontal=horiz, vertical="top", wrap_text=True)

    last_row = max(2, len(rows) + 1)
    last_col_letter = get_column_letter(len(headers))

    # Set column widths cleanly so nothing is truncated
    computed_widths: dict[int, float] = {}
    for c_idx, header in enumerate(headers, start=1):
        if c_idx in col_widths:
            width = col_widths[c_idx]
        else:
            max_len = len(str(header))
            for row_data in rows[:200]:
                if c_idx - 1 < len(row_data):
                    s = str(row_data[c_idx - 1] or "")
                    first_line = max((len(line) for line in s.splitlines()), default=0)
                    max_len = max(max_len, min(first_line, 52))
            width = max(13.0, min(54.0, max_len + 4.0))
        computed_widths[c_idx] = width
        ws.column_dimensions[get_column_letter(c_idx)].width = width

    # Compute dynamic row heights so wrapped text is never clipped
    for r_offset, row_data in enumerate(rows, start=2):
        max_lines = 1
        for c_idx, val in enumerate(row_data, start=1):
            text = str(val or "")
            if not text:
                continue
            w = max(10.0, computed_widths.get(c_idx, 20.0) - 2.0)
            lines = 0
            for para in text.splitlines() or [""]:
                lines += max(1, math.ceil(len(para) / w))
            max_lines = max(max_lines, lines)
        ws.row_dimensions[r_offset].height = min(190.0, max(21.0, max_lines * 14.5 + 6.0))

    # Add native Excel Table (includes auto-filter) when there is at least 1 data row
    if rows:
        ref = f"A1:{last_col_letter}{last_row}"
        tbl = Table(displayName=table_name, ref=ref)
        tbl.tableStyleInfo = TableStyleInfo(
            name="TableStyleMedium2",
            showFirstColumn=False,
            showLastColumn=False,
            showRowStripes=True,
            showColumnStripes=False,
        )
        ws.add_table(tbl)
    else:
        ws.auto_filter.ref = f"A1:{last_col_letter}1"

    # Conditional formatting for Priority labels
    if priority_col and rows:
        col_let = get_column_letter(priority_col)
        rng = f"{col_let}2:{col_let}{last_row}"
        rules = [
            ('"High Priority"', GREEN_BG, GREEN_FG),
            ('"Good Opportunity"', BLUE_BG, BLUE_FG),
            ('"Moderate Opportunity"', AMBER_BG, AMBER_FG),
            ('"Low Priority"', RED_BG, RED_FG),
        ]
        for formula_val, bg, fg in rules:
            ws.conditional_formatting.add(
                rng,
                CellIsRule(
                    operator="equal",
                    formula=[formula_val],
                    fill=PatternFill(start_color=bg, end_color=bg, fill_type="solid"),
                    font=Font(name=FONT_FAMILY, size=10, bold=True, color=fg),
                ),
            )

    # Conditional formatting 3-color scale for Opportunity Score
    if score_col and rows:
        col_let = get_column_letter(score_col)
        rng = f"{col_let}2:{col_let}{last_row}"
        ws.conditional_formatting.add(
            rng,
            ColorScaleRule(
                start_type="num",
                start_value=35,
                start_color="FCA5A5",
                mid_type="num",
                mid_value=68,
                mid_color="FDE68A",
                end_type="num",
                end_value=90,
                end_color="86EFAC",
            ),
        )

    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0


class ExcelWorkbookExporter:
    """Exports a validated ResearchSession into one 8-worksheet corporate Excel workbook."""

    def __init__(self) -> None:
        self.validator = ExportValidator()

    def export(
        self,
        session: ResearchSession,
        output_path: Path,
        *,
        strict_validate: bool = True,
    ) -> tuple[Path, ValidationReport]:
        report = self.validator.validate(session)
        if strict_validate and not report.is_valid:
            failed = [f"{i.rule_name}: {i.details}" for i in report.issues if not i.passed and i.severity == "error"]
            raise ValueError("Pre-export validation failed:\n- " + "\n- ".join(failed))

        wb = Workbook()
        # Rename default sheet to Executive Dashboard
        ws_dash = wb.active
        ws_dash.title = "Executive Dashboard"

        ws_master = wb.create_sheet("Blog Master Plan")
        ws_keywords = wb.create_sheet("Keyword Research")
        ws_outlines = wb.create_sheet("Blog Outlines")
        ws_seo_geo = wb.create_sheet("SEO & GEO Strategy")
        ws_competitors = wb.create_sheet("Competitor Analysis")
        ws_sources = wb.create_sheet("Research Sources")
        ws_calendar = wb.create_sheet("Content Calendar")

        self._build_master_plan(ws_master, session)
        self._build_keyword_sheet(ws_keywords, session)
        self._build_outlines_sheet(ws_outlines, session)
        self._build_seo_geo_sheet(ws_seo_geo, session)
        self._build_competitors_sheet(ws_competitors, session)
        self._build_sources_sheet(ws_sources, session)
        self._build_calendar_sheet(ws_calendar, session)
        self._build_executive_dashboard(ws_dash, session)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        wb.save(str(output_path))
        logger.info("Exported 8-sheet Excel workbook to %s", output_path)
        return output_path, report

    # ------------------------------------------------------------------
    # SHEET 1: EXECUTIVE DASHBOARD
    # ------------------------------------------------------------------
    def _build_executive_dashboard(self, ws: Worksheet, session: ResearchSession) -> None:
        ws.views.sheetView[0].showGridLines = False
        blogs = session.blogs
        cfg = session.config

        # Title Banner
        ws.merge_cells("A1:H2")
        banner = ws["A1"]
        banner.value = f"ZONQAI BLOG RESEARCHER — EXECUTIVE SEO & GEO INTELLIGENCE DASHBOARD"
        banner.font = Font(name=FONT_FAMILY, size=16, bold=True, color=WHITE)
        banner.fill = HEADER_FILL
        banner.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws.row_dimensions[1].height = 24
        ws.row_dimensions[2].height = 22

        ws.merge_cells("A3:H3")
        sub = ws["A3"]
        sub.value = (
            f"Website: {cfg.website_name} ({cfg.website_url})  |  Niche: {cfg.effective_niche}  |  "
            f"Country: {cfg.target_country}  |  Research Date: {session.updated_at[:10]}  |  Period: {cfg.research_period}"
        )
        sub.font = Font(name=FONT_FAMILY, size=10, italic=True, color=NAVY_DARK)
        sub.fill = SUBHEADER_FILL
        sub.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws.row_dimensions[3].height = 22

        # KPI Metrics Row
        total_topics = len(blogs)
        high_prio = sum(1 for b in blogs if b.opportunity_score.total_score >= 80.0)
        trending_cnt = sum(
            1 for b in blogs if b.trend_classification in ("Breaking News", "Trending Topic", "Emerging Topic")
        )
        evergreen_cnt = sum(1 for b in blogs if b.trend_classification == "Evergreen Content")
        avg_score = round(
            sum(b.opportunity_score.total_score for b in blogs) / max(1, total_topics), 1
        )
        total_keywords = sum(len(b.keywords) for b in blogs)
        total_sources = sum(len(b.sources) for b in blogs)
        prov_cnt = sum(1 for b in blogs if b.opportunity_score.is_provisional)

        kpis = [
            ("Total Researched Topics", total_topics),
            ("High-Priority (80+)", high_prio),
            ("Trending / Emerging", trending_cnt),
            ("Evergreen Topics", evergreen_cnt),
            ("Average Opportunity Score", f"{avg_score} / 100"),
            ("Total Keywords Mined", total_keywords),
            ("Verified Source URLs", total_sources),
            ("Target Country", cfg.target_country),
        ]

        ws.row_dimensions[5].height = 20
        ws.row_dimensions[6].height = 30
        for idx, (label, val) in enumerate(kpis, start=1):
            lbl_cell = ws.cell(row=5, column=idx, value=label)
            lbl_cell.font = Font(name=FONT_FAMILY, size=9, bold=True, color=WHITE)
            lbl_cell.fill = PatternFill(start_color=NAVY_ACCENT, end_color=NAVY_ACCENT, fill_type="solid")
            lbl_cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            lbl_cell.border = THIN_BORDER

            val_cell = ws.cell(row=6, column=idx, value=val)
            val_cell.font = Font(name=FONT_FAMILY, size=14, bold=True, color=NAVY_DARK)
            val_cell.fill = PatternFill(start_color=ICE_FILL, end_color=ICE_FILL, fill_type="solid")
            val_cell.alignment = Alignment(horizontal="center", vertical="center")
            val_cell.border = THIN_BORDER

        # Data Provenance & Transparency Note
        ws.merge_cells("A8:H8")
        note = ws["A8"]
        note.value = (
            f"Transparency Note: {prov_cnt}/{total_topics} scores marked Provisional where paid search volume/Trends APIs were unavailable. "
            "No Google search volumes or trend scores were fabricated. All articles require human editorial verification before WordPress publishing."
        )
        note.font = Font(name=FONT_FAMILY, size=9, italic=True, color="92400E")
        note.fill = PatternFill(start_color=AMBER_BG, end_color=AMBER_BG, fill_type="solid")
        note.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
        ws.row_dimensions[8].height = 28

        # Top 5 Recommended Blog Topics Table (Rows 10-16)
        ws.merge_cells("A10:H10")
        t5_hdr = ws["A10"]
        t5_hdr.value = "TOP 5 RECOMMENDED BLOG TOPICS (HIGHEST OPPORTUNITY SCORE)"
        t5_hdr.font = HEADER_FONT
        t5_hdr.fill = HEADER_FILL
        t5_hdr.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws.row_dimensions[10].height = 24

        t5_cols = ["Rank", "Blog ID", "Recommended Title", "Primary Keyword", "Trend Class", "Score", "Priority", "Publish Date"]
        for c_idx, h in enumerate(t5_cols, start=1):
            c = ws.cell(row=11, column=c_idx, value=h)
            c.font = SUBHEADER_FONT
            c.fill = SUBHEADER_FILL
            c.alignment = Alignment(horizontal="center", vertical="center")
            c.border = THIN_BORDER
        ws.row_dimensions[11].height = 22

        top5 = sorted(blogs, key=lambda b: b.opportunity_score.total_score, reverse=True)[:5]
        for idx, b in enumerate(top5, start=1):
            r = 11 + idx
            vals = [
                f"#{idx}",
                b.blog_id,
                b.recommended_title,
                b.primary_keyword,
                b.trend_classification,
                b.opportunity_score.total_score,
                b.priority,
                b.suggested_publish_date or "TBD",
            ]
            for c_idx, v in enumerate(vals, start=1):
                cell = ws.cell(row=r, column=c_idx, value=_sanitize_excel_value(v))
                cell.font = BOLD_FONT if c_idx in (1, 2, 6) else BODY_FONT
                cell.fill = ZEBRA_PATTERN if idx % 2 == 0 else WHITE_PATTERN
                cell.border = THIN_BORDER
                cell.alignment = Alignment(
                    horizontal="center" if c_idx in (1, 2, 5, 6, 7, 8) else "left",
                    vertical="center",
                    wrap_text=True,
                )
            ws.row_dimensions[r].height = 28

        # Left side (Rows 19+): Topic Distribution by Trend Classification + Category
        ws.merge_cells("A19:C19")
        dist_hdr = ws["A19"]
        dist_hdr.value = "TOPIC DISTRIBUTION BY CLASSIFICATION"
        dist_hdr.font = HEADER_FONT
        dist_hdr.fill = HEADER_FILL
        dist_hdr.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws.row_dimensions[19].height = 22

        for c_idx, h in enumerate(["Classification", "Topic Count", "Share (%)"], start=1):
            c = ws.cell(row=20, column=c_idx, value=h)
            c.font = SUBHEADER_FONT
            c.fill = SUBHEADER_FILL
            c.border = THIN_BORDER
            c.alignment = Alignment(horizontal="center", vertical="center")

        cls_counts = Counter(b.trend_classification for b in blogs)
        cls_start = 21
        for offset, (cls_name, cnt) in enumerate(cls_counts.most_common()):
            r = cls_start + offset
            ws.cell(row=r, column=1, value=cls_name).border = THIN_BORDER
            ws.cell(row=r, column=2, value=cnt).border = THIN_BORDER
            pct_cell = ws.cell(row=r, column=3, value=round((cnt / max(1, total_topics)) * 100, 1))
            pct_cell.border = THIN_BORDER
            for c_idx in (1, 2, 3):
                cell = ws.cell(row=r, column=c_idx)
                cell.font = BODY_FONT
                cell.alignment = Alignment(horizontal="center" if c_idx > 1 else "left", vertical="center")
        cls_end = cls_start + max(0, len(cls_counts) - 1)

        # Right side (Rows 19+): Most Important Primary Keywords + Opportunity Score Table (also feeds Bar Chart!)
        ws.merge_cells("E19:H19")
        kw_hdr = ws["E19"]
        kw_hdr.value = "ALL 20 TOPICS — OPPORTUNITY SCORES & PRIMARY KEYWORDS"
        kw_hdr.font = HEADER_FONT
        kw_hdr.fill = HEADER_FILL
        kw_hdr.alignment = Alignment(horizontal="left", vertical="center", indent=1)

        for c_idx, h in enumerate(["Blog ID", "Primary Keyword", "Score", "Priority"], start=5):
            c = ws.cell(row=20, column=c_idx, value=h)
            c.font = SUBHEADER_FONT
            c.fill = SUBHEADER_FILL
            c.border = THIN_BORDER
            c.alignment = Alignment(horizontal="center", vertical="center")

        score_start = 21
        for offset, b in enumerate(blogs):
            r = score_start + offset
            row_vals = [b.blog_id, b.primary_keyword, b.opportunity_score.total_score, b.priority]
            for c_off, v in enumerate(row_vals):
                cell = ws.cell(row=r, column=5 + c_off, value=_sanitize_excel_value(v))
                cell.font = BOLD_FONT if c_off == 0 else BODY_FONT
                cell.border = THIN_BORDER
                cell.fill = ZEBRA_PATTERN if offset % 2 == 1 else WHITE_PATTERN
                cell.alignment = Alignment(horizontal="center" if c_off != 1 else "left", vertical="center")
            ws.row_dimensions[r].height = 20
        score_end = score_start + max(0, len(blogs) - 1)

        # Chart 1: Opportunity Score Bar Chart (placed cleanly in A30:D44 or below classification table)
        if blogs:
            bar = BarChart()
            bar.type = "col"
            bar.style = 10
            bar.title = "Opportunity Score by Blog Topic (0-100)"
            bar.y_axis.title = "Score"
            bar.x_axis.title = "Blog ID"
            bar.y_axis.scaling.min = 0
            bar.y_axis.scaling.max = 100
            data_ref = Reference(ws, min_col=7, min_row=20, max_row=score_end)
            cats_ref = Reference(ws, min_col=5, min_row=21, max_row=score_end)
            bar.add_data(data_ref, titles_from_data=True)
            bar.set_categories(cats_ref)
            bar.legend = None
            bar.width = 18.5
            bar.height = 10.5
            ws.add_chart(bar, "A29")

        # Chart 2: Topic Distribution Pie Chart
        if cls_counts:
            pie = PieChart()
            pie.title = "Topic Distribution by Trend Classification"
            pie_data = Reference(ws, min_col=2, min_row=20, max_row=cls_end)
            pie_cats = Reference(ws, min_col=1, min_row=21, max_row=cls_end)
            pie.add_data(pie_data, titles_from_data=True)
            pie.set_categories(pie_cats)
            pie.width = 16.0
            pie.height = 10.5
            ws.add_chart(pie, "E43")

        # Set polished column widths for Dashboard
        dash_widths = {1: 22, 2: 15, 3: 42, 4: 26, 5: 14, 6: 30, 7: 14, 8: 22}
        for c_idx, w in dash_widths.items():
            ws.column_dimensions[get_column_letter(c_idx)].width = w

    # ------------------------------------------------------------------
    # SHEET 2: BLOG MASTER PLAN
    # ------------------------------------------------------------------
    def _build_master_plan(self, ws: Worksheet, session: ResearchSession) -> None:
        headers = [
            "Blog ID",
            "Research Date",
            "Blog Category",
            "Topic",
            "Recommended Title",
            "Alternative Title 1",
            "Alternative Title 2",
            "Alternative Title 3",
            "Primary Keyword",
            "Search Intent",
            "Target Country",
            "Target Audience",
            "Trend Classification",
            "Trend Direction",
            "Search Volume",
            "Keyword Difficulty",
            "Competition Level",
            "Content Gap",
            "Main Idea",
            "Unique Value Proposition",
            "Suggested Word Count",
            "Recommended SEO Title",
            "Meta Description",
            "URL Slug",
            "Opportunity Score",
            "Priority",
            "GEO Opportunity",
            "AEO Opportunity",
            "Publication Priority",
            "Research Status",
            "Score Provenance",
            "WordPress Type",
            "Score Breakdown",
        ]
        rows: list[list[Any]] = []
        for b in session.blogs:
            rows.append(
                [
                    b.blog_id,
                    b.research_date,
                    b.blog_category,
                    b.topic,
                    b.recommended_title,
                    b.alternative_title_1,
                    b.alternative_title_2,
                    b.alternative_title_3,
                    b.primary_keyword,
                    b.search_intent,
                    b.target_country,
                    b.target_audience,
                    b.trend_classification,
                    b.trend_direction,
                    b.search_volume_display,
                    b.keyword_difficulty_display,
                    b.competition_level,
                    b.content_gap_summary,
                    b.main_idea,
                    b.unique_value_proposition,
                    b.suggested_word_count,
                    b.recommended_seo_title,
                    b.meta_description,
                    b.url_slug,
                    b.opportunity_score.total_score,
                    b.priority,
                    b.geo_opportunity,
                    b.aeo_opportunity,
                    b.publication_priority,
                    b.research_status,
                    "Provisional (Some API metrics unavailable)" if b.opportunity_score.is_provisional else "Verified",
                    b.wordpress_readiness.content_object_type,
                    b.opportunity_score.methodology_explanation,
                ]
            )

        _style_table_sheet(
            ws,
            headers,
            rows,
            table_name="BlogMasterPlanTable",
            col_widths={
                1: 12, 2: 14, 3: 20, 4: 34, 5: 38, 6: 34, 7: 34, 8: 34,
                9: 26, 10: 22, 11: 16, 12: 28, 13: 20, 14: 16, 15: 28, 16: 28,
                17: 26, 18: 44, 19: 42, 20: 42, 21: 16, 22: 34, 23: 42, 24: 28,
                25: 16, 26: 20, 27: 15, 28: 15, 29: 16, 30: 15, 31: 28, 32: 18, 33: 48,
            },
            priority_col=26,
            score_col=25,
            center_cols={1, 2, 10, 13, 14, 21, 25, 26, 27, 28, 29, 30, 32},
        )

    # ------------------------------------------------------------------
    # SHEET 3: KEYWORD RESEARCH
    # ------------------------------------------------------------------
    def _build_keyword_sheet(self, ws: Worksheet, session: ResearchSession) -> None:
        headers = [
            "Blog ID",
            "Topic",
            "Keyword",
            "Keyword Type",
            "Search Intent",
            "Search Volume",
            "Search Volume Source",
            "Keyword Difficulty",
            "CPC",
            "Country",
            "Trend Direction",
            "Data Retrieval Date",
            "Metric Disclosure",
            "Notes",
        ]
        rows: list[list[Any]] = []
        for b in session.blogs:
            for kw in b.keywords:
                rows.append(
                    [
                        b.blog_id,
                        b.topic,
                        kw.keyword,
                        kw.keyword_type,
                        kw.search_intent,
                        kw.search_volume,
                        kw.search_volume_source,
                        kw.keyword_difficulty,
                        kw.cpc,
                        kw.country,
                        kw.trend_direction,
                        kw.data_retrieval_date,
                        "Estimated (Labeled)" if kw.is_estimated else "Actual / Unavailable Disclosed",
                        kw.notes,
                    ]
                )

        _style_table_sheet(
            ws,
            headers,
            rows,
            table_name="KeywordResearchTable",
            col_widths={
                1: 12, 2: 32, 3: 36, 4: 15, 5: 22, 6: 28, 7: 34,
                8: 28, 9: 26, 10: 16, 11: 16, 12: 16, 13: 26, 14: 38,
            },
            center_cols={1, 4, 5, 10, 11, 12},
        )

    # ------------------------------------------------------------------
    # SHEET 4: BLOG OUTLINES
    # ------------------------------------------------------------------
    def _build_outlines_sheet(self, ws: Worksheet, session: ResearchSession) -> None:
        headers = [
            "Blog ID",
            "Main Title",
            "H1",
            "Section Type",
            "H2 Heading",
            "H3 Subheadings",
            "Section Explanation & Key Information",
            "Questions, Examples & Research Needed",
            "Introduction / Conclusion / FAQ Details",
        ]
        rows: list[list[Any]] = []
        for b in session.blogs:
            ol = b.outline
            # Overview row (Intro + Conclusion + Writing Tone + Human Verification)
            rows.append(
                [
                    b.blog_id,
                    b.recommended_title,
                    ol.h1_title,
                    "Intro & Brief",
                    "Introduction Concept & Editorial Framing",
                    f"Target Word Count: {b.suggested_word_count} | Tone: {b.writing_recommendations.recommended_tone}",
                    ol.introduction_concept,
                    "Case Studies: " + " ; ".join(ol.case_studies),
                    "Conclusion: " + ol.conclusion_idea + "\nHuman Verification: " + " ; ".join(b.writing_recommendations.human_verification_required[:3]),
                ]
            )
            # H2 section rows (10-15 rows per blog)
            for idx, sec in enumerate(ol.sections, start=1):
                rows.append(
                    [
                        b.blog_id,
                        b.recommended_title,
                        ol.h1_title,
                        f"H2 Section {idx:02d}",
                        sec.h2_heading,
                        "\n".join(f"• {h3}" for h3 in sec.h3_subheadings) or "None",
                        f"{sec.section_explanation}\nKey Info: {sec.key_information}",
                        (
                            f"Questions: {'; '.join(sec.questions_to_answer)}\n"
                            f"Example: {sec.suggested_examples}\n"
                            f"Stats Needed: {sec.statistics_required}"
                        ),
                        "",
                    ]
                )
            # FAQ block row
            faq_block = "\n".join(
                f"Q{i}. {f.question}\n   A: {f.concise_answer}" for i, f in enumerate(ol.faqs, start=1)
            )
            rows.append(
                [
                    b.blog_id,
                    b.recommended_title,
                    ol.h1_title,
                    f"FAQs ({len(ol.faqs)})",
                    "Frequently Asked Questions",
                    "FAQPage Schema Recommended",
                    "Concise direct answers optimized for AEO featured snippets and AI search engines.",
                    f"Recommended CTA: {b.writing_recommendations.recommended_cta}",
                    faq_block,
                ]
            )

        _style_table_sheet(
            ws,
            headers,
            rows,
            table_name="BlogOutlinesTable",
            col_widths={1: 12, 2: 34, 3: 34, 4: 16, 5: 36, 6: 34, 7: 46, 8: 44, 9: 48},
            center_cols={1, 4},
        )

    # ------------------------------------------------------------------
    # SHEET 5: SEO & GEO STRATEGY
    # ------------------------------------------------------------------
    def _build_seo_geo_sheet(self, ws: Worksheet, session: ResearchSession) -> None:
        headers = [
            "Blog ID",
            "Recommended Title",
            "SEO Recommendations & On-Page Checklist",
            "GEO Recommendations (AI Search & Citations)",
            "GEO Answer-Engine Q&As (3-5)",
            "AEO & Featured Snippet Opportunities",
            "E-E-A-T & Topical Authority Requirements",
            "Schema Recommendations",
            "Internal Links",
            "External Authoritative Links",
            "Image & Alt Text Recommendations",
            "Technical SEO & Freshness Notes",
            "WordPress Readiness (Post/Page, Yoast/Rank Math)",
        ]
        rows: list[list[Any]] = []
        for b in session.blogs:
            seo = b.seo_strategy
            geo = b.geo_strategy
            aeo = b.aeo_strategy
            wp = b.wordpress_readiness

            seo_text = (
                f"Primary KW: {seo.primary_keyword}\n"
                f"Secondary KWs: {', '.join(seo.secondary_keywords)}\n"
                f"SEO Title ({len(seo.seo_title)} chars): {seo.seo_title}\n"
                f"Meta Desc ({len(seo.meta_description)} chars): {seo.meta_description}\n"
                f"Slug: /{seo.url_slug}/\n"
                f"Placement: {seo.keyword_placement_strategy}\n"
                f"Checklist: " + " | ".join(seo.on_page_seo_checklist)
            )
            geo_text = (
                f"GEO Opportunity: {geo.opportunity_level}\n"
                f"Answer-First Intro: {geo.answer_first_intro}\n"
                f"Direct Answers: {geo.direct_answers_plan}\n"
                f"Entities: {', '.join(geo.named_entities)}\n"
                f"References Plan: {geo.authoritative_references_plan}\n"
                f"Author Credentials: {geo.author_credentials_requirement}\n"
                f"Note: {geo.disclaimer}"
            )
            qa_text = "\n".join(
                f"Q{i}: {qa.question}\nA{i}: {qa.concise_answer}"
                for i, qa in enumerate(geo.answer_engine_qas, start=1)
            )
            aeo_text = (
                f"AEO Opportunity: {aeo.opportunity_level}\n"
                f"Snippets: {'; '.join(aeo.featured_snippet_opportunities)}\n"
                f"Definitions: {', '.join(aeo.definition_queries)}\n"
                f"Lists: {', '.join(aeo.list_queries)}\n"
                f"Comparisons: {', '.join(aeo.comparison_queries)}\n"
                f"How-To: {', '.join(aeo.howto_queries)}"
            )
            eeat_text = (
                f"E-E-A-T: {aeo.eeat_considerations}\n"
                f"Topical Authority: {aeo.topical_authority_notes}\n"
                f"Semantic/Entity SEO: {aeo.semantic_seo_notes} {aeo.entity_seo_notes}\n"
                f"Cluster: {aeo.internal_topic_cluster}"
            )
            schema_text = (
                f"Schema: {seo.schema_markup_recommendation}\n"
                f"Article: {seo.article_schema_opportunity}\n"
                f"FAQ: {seo.faq_schema_opportunity}\n"
                f"Breadcrumbs: {seo.breadcrumb_recommendation}"
            )
            img_text = (
                f"Featured Image: {seo.featured_image_concept}\n"
                f"Visuals: {'; '.join(seo.image_suggestions)}\n"
                f"Alt Texts: {'; '.join(seo.image_alt_text_suggestions)}"
            )
            tech_text = (
                f"Readability: {seo.readability_recommendations}\n"
                f"Freshness: {seo.content_freshness_requirements}\n"
                f"Technical: {seo.technical_seo_notes}"
            )
            wp_text = (
                f"Type: {wp.content_object_type} ({wp.type_rationale})\n"
                f"Category: {wp.wp_category} | Tags: {', '.join(wp.suggested_tags)}\n"
                f"Permalink: {wp.suggested_permalink}\n"
                f"Yoast Keyphrase: {wp.yoast_focus_keyphrase}\n"
                f"Rank Math KWs: {wp.rank_math_focus_keywords}"
            )

            rows.append(
                [
                    b.blog_id,
                    b.recommended_title,
                    seo_text,
                    geo_text,
                    qa_text,
                    aeo_text,
                    eeat_text,
                    schema_text,
                    "\n".join(seo.internal_linking_opportunities),
                    "\n".join(seo.external_authoritative_links),
                    img_text,
                    tech_text,
                    wp_text,
                ]
            )

        _style_table_sheet(
            ws,
            headers,
            rows,
            table_name="SeoGeoStrategyTable",
            col_widths={
                1: 12, 2: 34, 3: 48, 4: 48, 5: 46, 6: 42, 7: 44,
                8: 38, 9: 34, 10: 40, 11: 40, 12: 40, 13: 44,
            },
            center_cols={1},
        )

    # ------------------------------------------------------------------
    # SHEET 6: COMPETITOR ANALYSIS
    # ------------------------------------------------------------------
    def _build_competitors_sheet(self, ws: Worksheet, session: ResearchSession) -> None:
        headers = [
            "Blog ID",
            "Topic",
            "Website Name",
            "Page Title",
            "Page URL",
            "Content Type",
            "Main Topic Coverage",
            "Content Strengths",
            "Content Weaknesses",
            "Missing Information (Content Gap)",
            "Content Depth",
            "Observed Word Count",
            "Publication / Update Date",
            "Access Status",
        ]
        rows: list[list[Any]] = []
        for b in session.blogs:
            if not b.competitors:
                rows.append(
                    [
                        b.blog_id, b.topic, "No Accessible Competitors Found",
                        "Manual SERP spot-check recommended", "", "N/A",
                        "No competitor pages retrieved from configured sources.",
                        "N/A", "N/A", b.content_gap_summary, "Unavailable", 0, "Not Disclosed", "Unavailable",
                    ]
                )
            for comp in b.competitors:
                rows.append(
                    [
                        b.blog_id,
                        b.topic,
                        comp.website_name,
                        comp.page_title,
                        comp.page_url,
                        comp.content_type,
                        comp.main_topic_coverage,
                        comp.content_strengths,
                        comp.content_weaknesses,
                        comp.missing_information,
                        comp.content_depth,
                        comp.word_count_observed if comp.word_count_observed > 0 else "Not Extracted",
                        comp.publication_update_date,
                        comp.access_status,
                    ]
                )

        _style_table_sheet(
            ws,
            headers,
            rows,
            table_name="CompetitorAnalysisTable",
            col_widths={
                1: 12, 2: 30, 3: 24, 4: 38, 5: 42, 6: 20, 7: 38,
                8: 34, 9: 34, 10: 42, 11: 16, 12: 16, 13: 18, 14: 18,
            },
            hyperlink_cols={5},
            center_cols={1, 6, 11, 12, 13, 14},
        )

    # ------------------------------------------------------------------
    # SHEET 7: RESEARCH SOURCES
    # ------------------------------------------------------------------
    def _build_sources_sheet(self, ws: Worksheet, session: ResearchSession) -> None:
        headers = [
            "Blog ID",
            "Topic",
            "Source Name",
            "Source URL",
            "Source Type",
            "Source Publication Date",
            "Access Date",
            "Relevant Findings",
            "Evidence or Quotation",
            "Reliability Assessment",
            "Verification Status",
        ]
        rows: list[list[Any]] = []
        for b in session.blogs:
            for src in b.sources:
                rows.append(
                    [
                        b.blog_id,
                        b.topic,
                        src.source_name,
                        src.source_url,
                        src.source_type,
                        src.publication_date,
                        src.access_date,
                        src.relevant_findings,
                        src.evidence_quote,
                        src.reliability_assessment,
                        src.verification_status,
                    ]
                )

        _style_table_sheet(
            ws,
            headers,
            rows,
            table_name="ResearchSourcesTable",
            col_widths={
                1: 12, 2: 30, 3: 28, 4: 44, 5: 22, 6: 18, 7: 14,
                8: 44, 9: 38, 10: 18, 11: 30,
            },
            hyperlink_cols={4},
            center_cols={1, 5, 6, 7, 10},
        )

    # ------------------------------------------------------------------
    # SHEET 8: CONTENT CALENDAR
    # ------------------------------------------------------------------
    def _build_calendar_sheet(self, ws: Worksheet, session: ResearchSession) -> None:
        headers = [
            "Blog ID",
            "Recommended Title",
            "Category",
            "Suggested Publication Date",
            "Priority",
            "Suggested Publishing Sequence",
            "WordPress Type",
            "Status",
            "Notes",
        ]
        rows: list[list[Any]] = []
        for entry in session.calendar:
            rows.append(
                [
                    entry.blog_id,
                    entry.recommended_title,
                    entry.category,
                    entry.suggested_publication_date,
                    entry.priority,
                    entry.publishing_sequence,
                    entry.wordpress_type,
                    entry.status,
                    entry.notes,
                ]
            )

        _style_table_sheet(
            ws,
            headers,
            rows,
            table_name="ContentCalendarTable",
            col_widths={1: 12, 2: 44, 3: 22, 4: 22, 5: 20, 6: 18, 7: 18, 8: 26, 9: 52},
            priority_col=5,
            center_cols={1, 4, 5, 6, 7, 8},
        )
