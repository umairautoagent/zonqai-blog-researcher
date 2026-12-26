"""View 7: SEO, GEO, AEO, WordPress Readiness, and Source Verification System."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.core.models import BlogResearchRecord, ResearchSession


class SeoGeoView(QWidget):
    """Tabbed inspector for SEO, GEO, AEO, WordPress Readiness, and Source Verification."""

    def __init__(self) -> None:
        super().__init__()
        self._blogs: list[BlogResearchRecord] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        hdr = QHBoxLayout()
        title = QLabel("SEO, GEO, AEO, WordPress & Source Verification")
        title.setObjectName("SectionTitle")
        hdr.addWidget(title)
        hdr.addStretch()

        self.cb_blog = QComboBox()
        self.cb_blog.setMinimumWidth(360)
        self.cb_blog.currentIndexChanged.connect(self._render)
        hdr.addWidget(self.cb_blog)
        layout.addLayout(hdr)

        self.tabs = QTabWidget()
        self.seo_box = QTextEdit()
        self.seo_box.setReadOnly(True)
        self.geo_box = QTextEdit()
        self.geo_box.setReadOnly(True)
        self.aeo_box = QTextEdit()
        self.aeo_box.setReadOnly(True)
        self.wp_box = QTextEdit()
        self.wp_box.setReadOnly(True)

        self.sources_table = QTableWidget(0, 7)
        self.sources_table.setHorizontalHeaderLabels(
            ["Source Name", "Type", "Published", "Accessed", "Reliability", "Verification Status", "URL"]
        )
        self.sources_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.sources_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.Stretch)
        self.sources_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.Stretch)
        self.sources_table.setAlternatingRowColors(True)
        self.sources_table.setEditTriggers(QTableWidget.NoEditTriggers)

        self.tabs.addTab(self.seo_box, "SEO Strategy & Checklist")
        self.tabs.addTab(self.geo_box, "GEO (AI Search & Citations)")
        self.tabs.addTab(self.aeo_box, "AEO & E-E-A-T")
        self.tabs.addTab(self.wp_box, "WordPress Readiness (Yoast / Rank Math)")
        self.tabs.addTab(self.sources_table, "Source Verification System")
        layout.addWidget(self.tabs, 1)

    def load_session(self, session: ResearchSession | None) -> None:
        self._blogs = list(session.blogs) if session else []
        self.cb_blog.blockSignals(True)
        self.cb_blog.clear()
        for b in self._blogs:
            self.cb_blog.addItem(f"{b.blog_id} — {b.recommended_title[:65]}", b.blog_id)
        self.cb_blog.blockSignals(False)
        self._render()

    def _render(self) -> None:
        bid = self.cb_blog.currentData()
        blog = next((b for b in self._blogs if b.blog_id == bid), None)
        if not blog:
            for box in (self.seo_box, self.geo_box, self.aeo_box, self.wp_box):
                box.setPlainText("No SEO/GEO strategy loaded yet.")
            self.sources_table.setRowCount(0)
            return

        seo = blog.seo_strategy
        self.seo_box.setPlainText(
            f"Primary Keyword: {seo.primary_keyword}\n"
            f"Secondary Keywords: {', '.join(seo.secondary_keywords)}\n"
            f"SEO Title: {seo.seo_title}\n"
            f"Meta Description: {seo.meta_description}\n"
            f"URL Slug: /{seo.url_slug}/\n"
            f"H1 Recommendation: {seo.h1_recommendation}\n"
            f"H2/H3 Structure: {seo.h2_h3_structure_notes}\n"
            f"Suggested Word Count: {seo.suggested_word_count}\n\n"
            f"Keyword Placement Strategy:\n  {seo.keyword_placement_strategy}\n\n"
            f"Internal Linking Opportunities:\n" + "\n".join(f"  • {x}" for x in seo.internal_linking_opportunities) + "\n\n"
            f"External Authoritative Links:\n" + "\n".join(f"  • {x}" for x in seo.external_authoritative_links) + "\n\n"
            f"Featured Image Concept: {seo.featured_image_concept}\n"
            f"Image Alt Text Suggestions:\n" + "\n".join(f"  • {x}" for x in seo.image_alt_text_suggestions) + "\n\n"
            f"Schema Markup: {seo.schema_markup_recommendation}\n"
            f"FAQ Schema: {seo.faq_schema_opportunity}\n"
            f"Article Schema: {seo.article_schema_opportunity}\n"
            f"Breadcrumbs: {seo.breadcrumb_recommendation}\n"
            f"Readability: {seo.readability_recommendations}\n"
            f"Content Freshness: {seo.content_freshness_requirements}\n"
            f"Technical SEO: {seo.technical_seo_notes}\n\n"
            f"ON-PAGE SEO CHECKLIST:\n" + "\n".join(f"  [ ] {x}" for x in seo.on_page_seo_checklist)
        )

        geo = blog.geo_strategy
        qa_lines = "\n".join(
            f"  Q{i}: {qa.question}\n  A{i}: {qa.concise_answer}\n"
            for i, qa in enumerate(geo.answer_engine_qas, start=1)
        )
        self.geo_box.setPlainText(
            f"GEO Opportunity Level: {geo.opportunity_level}\n"
            f"Target AI Engines: Google AI Overviews, ChatGPT Search, Perplexity, Microsoft Copilot, Gemini\n\n"
            f"Answer-First Introduction:\n  {geo.answer_first_intro}\n\n"
            f"Direct Answers Plan:\n  {geo.direct_answers_plan}\n\n"
            f"Authoritative References Plan:\n  {geo.authoritative_references_plan}\n\n"
            f"Named Entities & Contextual Terms:\n  {', '.join(geo.named_entities)}\n\n"
            f"Clear Definitions Needed:\n" + "\n".join(f"  • {x}" for x in geo.clear_definitions_needed) + "\n\n"
            f"Citation-Worthy Statements:\n" + "\n".join(f"  • {x}" for x in geo.citation_worthy_statements) + "\n\n"
            f"Author Credentials Requirement:\n  {geo.author_credentials_requirement}\n"
            f"Transparent Dates: {geo.transparent_dates_requirement}\n\n"
            f"ANSWER-ENGINE Q&As ({len(geo.answer_engine_qas)}):\n{qa_lines}\n"
            f"DISCLAIMER: {geo.disclaimer}"
        )

        aeo = blog.aeo_strategy
        self.aeo_box.setPlainText(
            f"AEO Opportunity Level: {aeo.opportunity_level}\n\n"
            f"Featured Snippet Opportunities:\n" + "\n".join(f"  • {x}" for x in aeo.featured_snippet_opportunities) + "\n\n"
            f"Definition Queries: {', '.join(aeo.definition_queries)}\n"
            f"List Queries: {', '.join(aeo.list_queries)}\n"
            f"Comparison Queries: {', '.join(aeo.comparison_queries)}\n"
            f"How-To Queries: {', '.join(aeo.howto_queries)}\n"
            f"Structured Data Opportunities: {', '.join(aeo.structured_data_opportunities)}\n\n"
            f"E-E-A-T Considerations:\n  {aeo.eeat_considerations}\n\n"
            f"Topical Authority:\n  {aeo.topical_authority_notes}\n\n"
            f"Semantic SEO: {aeo.semantic_seo_notes}\n"
            f"Entity SEO: {aeo.entity_seo_notes}\n"
            f"Internal Topic Cluster: {aeo.internal_topic_cluster}\n"
            f"Content Originality Plan: {aeo.content_originality_plan}\n"
            f"Content Usefulness Plan: {aeo.content_usefulness_plan}"
        )

        wp = blog.wordpress_readiness
        self.wp_box.setPlainText(
            f"Recommended WordPress Object: {wp.content_object_type}\n"
            f"Rationale: {wp.type_rationale}\n\n"
            f"WordPress Category: {wp.wp_category}\n"
            f"Suggested Tags: {', '.join(wp.suggested_tags)}\n"
            f"Suggested Permalink: {wp.suggested_permalink}\n\n"
            f"Featured Image Concept: {wp.featured_image_concept}\n"
            f"Featured Image Alt Text: {wp.featured_image_alt_text}\n\n"
            f"Yoast SEO Focus Keyphrase: {wp.yoast_focus_keyphrase}\n"
            f"Yoast / Rank Math SEO Title: {wp.yoast_seo_title}\n"
            f"Yoast / Rank Math Meta Description: {wp.yoast_meta_description}\n"
            f"Rank Math Focus Keywords: {wp.rank_math_focus_keywords}\n\n"
            f"Schema Recommendation: {wp.schema_type}\n"
            f"Internal Linking Plan: {wp.internal_linking_plan}\n\n"
            f"Publishing Safeguard: Planning & draft export only — ZonqAI never auto-publishes to WordPress."
        )

        self.sources_table.setRowCount(len(blog.sources))
        for r, src in enumerate(blog.sources):
            vals = [
                src.source_name,
                src.source_type,
                src.publication_date,
                src.access_date,
                src.reliability_assessment,
                src.verification_status,
                src.source_url,
            ]
            for c, v in enumerate(vals):
                item = QTableWidgetItem(v)
                if c in (1, 2, 3, 4):
                    item.setTextAlignment(Qt.AlignCenter)
                self.sources_table.setItem(r, c, item)
