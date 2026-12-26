"""Optional manual-approval WordPress Draft Package Exporter (never auto-publishes)."""

from __future__ import annotations

import json
from pathlib import Path

from src.core.models import BlogResearchRecord, ResearchSession


def build_wordpress_draft_payload(blog: BlogResearchRecord) -> dict[str, object]:
    """Build a WordPress-compatible draft payload for manual import/review (status='draft')."""
    wp = blog.wordpress_readiness
    html_parts = [
        f"<!-- ZonqAI Blog Researcher Draft Outline | {blog.blog_id} | MANUAL REVIEW REQUIRED BEFORE PUBLISHING -->",
        f"<p><strong>Introduction Concept:</strong> {blog.outline.introduction_concept}</p>",
    ]
    for sec in blog.outline.sections:
        html_parts.append(f"<h2>{sec.h2_heading}</h2>")
        html_parts.append(f"<p><em>Editorial note: {sec.section_explanation}</em></p>")
        for h3 in sec.h3_subheadings:
            html_parts.append(f"<h3>{h3}</h3>")
            html_parts.append("<p>[Draft content grounded in verified sources]</p>")

    html_parts.append("<h2>Frequently Asked Questions</h2>")
    for faq in blog.outline.faqs:
        html_parts.append(f"<h3>{faq.question}</h3>")
        html_parts.append(f"<p>{faq.concise_answer}</p>")

    return {
        "blog_id": blog.blog_id,
        "status": "draft",  # Strictly draft only - never auto-publish
        "post_type": "page" if wp.content_object_type == "WordPress Page" else "post",
        "title": blog.recommended_title,
        "slug": blog.url_slug,
        "category": wp.wp_category,
        "tags": wp.suggested_tags,
        "content_html_outline": "\n".join(html_parts),
        "yoast_seo": {
            "focus_keyphrase": wp.yoast_focus_keyphrase,
            "seo_title": wp.yoast_seo_title,
            "meta_description": wp.yoast_meta_description,
        },
        "rank_math": {
            "focus_keywords": wp.rank_math_focus_keywords,
            "seo_title": wp.yoast_seo_title,
            "meta_description": wp.yoast_meta_description,
        },
        "schema_type": wp.schema_type,
        "featured_image": {
            "concept": wp.featured_image_concept,
            "alt_text": wp.featured_image_alt_text,
        },
        "human_verification_checklist": blog.writing_recommendations.human_verification_required,
        "sources": [s.model_dump() for s in blog.sources],
    }


def export_wordpress_drafts_json(session: ResearchSession, output_path: Path) -> Path:
    """Export all approved blog outlines as a local WordPress Draft JSON bundle (no remote publishing)."""
    payload = {
        "generator": "ZonqAI Blog Researcher",
        "session_id": session.session_id,
        "session_name": session.name,
        "auto_publish": False,
        "note": "Draft outlines only. Review, fact-check, and manually approve before publishing in WordPress.",
        "drafts": [build_wordpress_draft_payload(b) for b in session.blogs],
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return output_path
