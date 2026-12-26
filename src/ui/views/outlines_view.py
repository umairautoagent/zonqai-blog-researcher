"""View 6: Blog Outlines, Evaluated Titles, FAQs & Writing Briefs."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.core.models import BlogResearchRecord, ResearchSession


class OutlinesView(QWidget):
    """Displays complete 10-15 H2 outlines, title evaluations, FAQs, and editorial briefs."""

    def __init__(self) -> None:
        super().__init__()
        self._blogs: list[BlogResearchRecord] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        hdr = QHBoxLayout()
        title = QLabel("Blog Outlines, Titles & Writing Briefs")
        title.setObjectName("SectionTitle")
        hdr.addWidget(title)
        hdr.addStretch()

        self.cb_blog = QComboBox()
        self.cb_blog.setMinimumWidth(360)
        self.cb_blog.currentIndexChanged.connect(self._render)
        hdr.addWidget(self.cb_blog)
        layout.addLayout(hdr)

        self.tabs = QTabWidget()
        self.outline_box = QTextEdit()
        self.outline_box.setReadOnly(True)
        self.titles_box = QTextEdit()
        self.titles_box.setReadOnly(True)
        self.writing_box = QTextEdit()
        self.writing_box.setReadOnly(True)

        self.tabs.addTab(self.outline_box, "Complete Outline (H1 / H2 / H3 / FAQs)")
        self.tabs.addTab(self.titles_box, "Evaluated Titles & Meta Tags")
        self.tabs.addTab(self.writing_box, "Writing Brief & Human Verification")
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
            for box in (self.outline_box, self.titles_box, self.writing_box):
                box.setPlainText("No blog outlines loaded yet.")
            return

        ol = blog.outline
        lines = [
            f"H1: {ol.h1_title}",
            f"Target Word Count: {blog.suggested_word_count} words | H2 Count: {len(ol.sections)} | FAQ Count: {len(ol.faqs)}",
            "",
            f"INTRODUCTION CONCEPT:\n{ol.introduction_concept}",
            "",
            "=" * 72,
        ]
        for idx, sec in enumerate(ol.sections, start=1):
            lines.append(f"\nH2 #{idx:02d}: {sec.h2_heading}")
            if sec.h3_subheadings:
                for h3 in sec.h3_subheadings:
                    lines.append(f"   • H3: {h3}")
            lines.append(f"   Discussion: {sec.section_explanation}")
            lines.append(f"   Key Info: {sec.key_information}")
            if sec.questions_to_answer:
                lines.append(f"   Questions to Answer: {'; '.join(sec.questions_to_answer)}")
            if sec.suggested_examples:
                lines.append(f"   Example: {sec.suggested_examples}")
            if sec.statistics_required:
                lines.append(f"   Stats / Research Required: {sec.statistics_required}")

        lines.append("\n" + "=" * 72)
        lines.append(f"\nCASE STUDIES:\n" + "\n".join(f"• {c}" for c in ol.case_studies))
        lines.append(f"\nCONCLUSION IDEA:\n{ol.conclusion_idea}")
        lines.append("\nFREQUENTLY ASKED QUESTIONS:")
        for idx, faq in enumerate(ol.faqs, start=1):
            lines.append(f"  Q{idx}: {faq.question}")
            lines.append(f"  A{idx}: {faq.concise_answer}")
        self.outline_box.setPlainText("\n".join(lines))

        self.titles_box.setPlainText(
            f"Recommended SEO Title:\n  {blog.recommended_title}\n\n"
            f"Alternative Title 1:\n  {blog.alternative_title_1}\n\n"
            f"Alternative Title 2:\n  {blog.alternative_title_2}\n\n"
            f"Alternative Title 3:\n  {blog.alternative_title_3}\n\n"
            f"Short Engaging Title:\n  {blog.short_engaging_title}\n\n"
            f"Suggested URL Slug:\n  /{blog.url_slug}/\n\n"
            f"Meta Title ({len(blog.recommended_seo_title)} chars — target 50-60):\n  {blog.recommended_seo_title}\n\n"
            f"Meta Description ({len(blog.meta_description)} chars — target 140-160):\n  {blog.meta_description}\n\n"
            f"Title Evaluation Notes:\n  {blog.title_evaluation_notes}"
        )

        wr = blog.writing_recommendations
        self.writing_box.setPlainText(
            f"Recommended Tone: {wr.recommended_tone}\n"
            f"Target Audience: {wr.target_audience}\n"
            f"Reader Knowledge Level: {wr.reader_knowledge_level}\n"
            f"Suggested Word Count: {wr.suggested_word_count}\n\n"
            f"Main Message:\n  {wr.main_message}\n\n"
            f"Unique Selling Proposition:\n  {wr.unique_selling_proposition}\n\n"
            f"Recommended Examples:\n" + "\n".join(f"  • {x}" for x in wr.recommended_examples) + "\n\n"
            f"Suggested Original Research:\n  {wr.suggested_original_research}\n\n"
            f"Expert Commentary Opportunities:\n  {wr.expert_commentary_opportunities}\n\n"
            f"Supporting Statistics Required:\n" + "\n".join(f"  • {x}" for x in wr.supporting_statistics_required) + "\n\n"
            f"Potential Visual Content:\n" + "\n".join(f"  • {x}" for x in wr.potential_visual_content) + "\n\n"
            f"Recommended CTA:\n  {wr.recommended_cta}\n\n"
            f"HUMAN VERIFICATION REQUIRED BEFORE PUBLISHING:\n"
            + "\n".join(f"  [!] {x}" for x in wr.human_verification_required)
        )
