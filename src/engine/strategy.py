"""SEO, GEO, AEO, E-E-A-T, WordPress Readiness, and Source Verification engine."""

from __future__ import annotations

from typing import Any

from src.core.models import (
    AEOStrategy,
    AnswerEngineQA,
    BlogOutline,
    CompetitorRecord,
    GEOStrategy,
    KeywordRecord,
    ResearchConfig,
    SEOStrategy,
    SourceEvidence,
    WordPressReadiness,
)
from src.engine.discovery import DiscoveredTopicCandidate
from src.sources.base import CollectedItem, validate_url


class StrategyEngine:
    """Produces comprehensive SEO, GEO, AEO, WordPress readiness, and verified source records."""

    def build_strategies(
        self,
        *,
        blog_id: str,
        candidate: DiscoveredTopicCandidate,
        config: ResearchConfig,
        titles: dict[str, str],
        keywords: list[KeywordRecord],
        outline: BlogOutline,
        competitors: list[CompetitorRecord],
        extra_ai: dict[str, Any],
        topic_sources: list[CollectedItem],
        suggested_word_count: int,
    ) -> tuple[SEOStrategy, GEOStrategy, AEOStrategy, WordPressReadiness, list[SourceEvidence]]:
        primary_kw = candidate.primary_keyword
        niche = config.effective_niche
        secondary_kws = [k.keyword for k in keywords if k.keyword_type == "Secondary"][:8]
        semantic_kws = [k.keyword for k in keywords if k.keyword_type == "Semantic"][:8]
        question_kws = [k.keyword for k in keywords if k.keyword_type == "Question"][:6]

        # Build deduplicated, URL-validated SourceEvidence list
        sources: list[SourceEvidence] = []
        seen_urls: set[str] = set()

        for s in candidate.initial_sources:
            if validate_url(s.source_url) and s.source_url not in seen_urls:
                seen_urls.add(s.source_url)
                s_copy = s.model_copy(update={"blog_id": blog_id})
                sources.append(s_copy)

        for item in topic_sources:
            if len(sources) >= 10:
                break
            if validate_url(item.url) and item.url not in seen_urls:
                seen_urls.add(item.url)
                reliability = (
                    "High"
                    if item.source_type in ("Academic Publication", "Authoritative Reference")
                    or any(item.domain.endswith(tld) for tld in (".gov", ".edu", ".org"))
                    else "Medium"
                )
                sources.append(
                    SourceEvidence(
                        blog_id=blog_id,
                        source_name=item.source_name or item.domain,
                        source_url=item.url,
                        source_type=item.source_type,
                        publication_date=item.published_at,
                        access_date=item.access_date,
                        relevant_findings=(item.snippet or item.title)[:300],
                        evidence_quote=item.title[:220],
                        reliability_assessment=reliability,
                        verification_status=(
                            "Authoritative Source Collected - Verify Exact Citation"
                            if reliability == "High"
                            else "Web Source Collected - Human Fact Check Required"
                        ),
                    )
                )

        # Guarantee at least 1 valid source record per blog
        if not sources:
            fallback_url = f"https://en.wikipedia.org/wiki/Special:Search?search={primary_kw.replace(' ', '+')}"
            sources.append(
                SourceEvidence(
                    blog_id=blog_id,
                    source_name="Wikipedia Search Reference (Manual Verification Needed)",
                    source_url=fallback_url,
                    source_type="Authoritative Reference",
                    publication_date="Not Available",
                    relevant_findings=f"Baseline reference starting point for '{primary_kw}' when live web feeds returned limited URLs.",
                    evidence_quote=candidate.topic,
                    reliability_assessment="Needs Verification",
                    verification_status="Needs Primary Source Verification",
                )
            )

        external_links = [
            f"{s.source_name} ({s.source_url})" for s in sources[:5]
        ]
        slug = titles["url_slug"]
        base_url = config.website_url.rstrip("/") or "https://example.com"
        permalink = f"{base_url}/{slug}/"

        # 1. SEO Strategy
        seo = SEOStrategy(
            primary_keyword=primary_kw,
            secondary_keywords=secondary_kws,
            keyword_placement_strategy=(
                f"Place '{primary_kw}' naturally in H1, SEO title (front-loaded), URL slug, first 100 words, "
                "at least 2 H2 headings, one image alt attribute, and conclusion. Distribute secondary and semantic "
                "keywords naturally across H2/H3 sections without keyword stuffing."
            ),
            seo_title=titles["meta_title"],
            meta_description=titles["meta_description"],
            url_slug=slug,
            h1_recommendation=outline.h1_title,
            h2_h3_structure_notes=(
                f"{len(outline.sections)} logical H2 sections with structured H3 subheadings and "
                f"{len(outline.faqs)} FAQs aligned to {candidate.trend_classification} intent."
            ),
            suggested_word_count=suggested_word_count,
            internal_linking_opportunities=[
                f"Link up to main {niche} pillar page using descriptive anchor text",
                f"Cross-link to 2-3 related cluster posts in {config.industry_category or niche}",
                "Link to glossary, tools comparison, or downloadable checklist pages",
            ],
            external_authoritative_links=external_links,
            image_suggestions=[
                f"Custom featured hero graphic illustrating {primary_kw}",
                f"Step-by-step workflow diagram for {primary_kw}",
                "Comparison table infographic summarizing key trade-offs",
            ],
            image_alt_text_suggestions=[
                f"{primary_kw} strategy overview diagram for {config.target_audience.split(',')[0].strip().lower()}",
                f"Step-by-step {primary_kw} implementation workflow chart",
                f"{primary_kw} comparison matrix and key evaluation criteria",
            ],
            featured_image_concept=(
                f"Clean editorial illustration on a modern grid highlighting '{titles['short_engaging_title']}' "
                f"with crisp typography and high-contrast {niche} visual cues."
            ),
            schema_markup_recommendation="Article (or BlogPosting), FAQPage, BreadcrumbList",
            faq_schema_opportunity=(
                f"High — add valid FAQPage JSON-LD matching the {len(outline.faqs)} visible FAQ items."
            ),
            article_schema_opportunity=(
                "Include Article/BlogPosting JSON-LD with author, author.url, datePublished, dateModified, and publisher."
            ),
            breadcrumb_recommendation=f"Home > {config.industry_category or niche} > {titles['short_engaging_title']}",
            readability_recommendations=(
                "Keep paragraphs to 2-4 lines, target Flesch Reading Ease 60+, use bulleted lists, summary callouts, "
                "and comparison tables every 300-400 words."
            ),
            content_freshness_requirements=(
                "Review and refresh every 30-60 days for breaking/trending updates, or every 6 months for evergreen guides."
                if candidate.trend_classification in ("Breaking News", "Trending Topic", "Industry Update")
                else "Schedule semi-annual freshness audit to update statistics, screenshots, and references."
            ),
            on_page_seo_checklist=[
                f"Primary keyword '{primary_kw}' in Title, H1, URL slug, and opening paragraph",
                "Meta title 50-60 chars and meta description 140-160 chars",
                f"Clean H1 -> {len(outline.sections)} H2 -> H3 hierarchy with zero skipped levels",
                "Compressed WebP images with descriptive alt text",
                "3+ internal links and 3+ authoritative outbound citations",
                "Valid Article + FAQPage + BreadcrumbList schema markup",
                "Visible author byline, publication date, and last-updated date",
            ],
            technical_seo_notes=(
                "Ensure canonical self-reference, Core Web Vitals (LCP < 2.5s, CLS < 0.1), mobile-friendly table wrapping, "
                "and indexable HTML (no critical content locked behind unrendered scripts)."
            ),
        )

        # 2. GEO Strategy (Generative Engine Optimization)
        raw_ae_qas = extra_ai.get("answer_engine_qas") or []
        ae_qas: list[AnswerEngineQA] = []
        for item in raw_ae_qas[:5]:
            if isinstance(item, dict) and item.get("question") and item.get("concise_answer"):
                ae_qas.append(
                    AnswerEngineQA(
                        question=str(item["question"]).strip(),
                        concise_answer=str(item["concise_answer"]).strip(),
                    )
                )
        if len(ae_qas) < 3:
            for faq in outline.faqs[:4]:
                ae_qas.append(
                    AnswerEngineQA(
                        question=faq.question,
                        concise_answer=(
                            faq.concise_answer
                            or f"Directly answer '{faq.question}' in 40-60 words with clear terminology and a dated citation."
                        ),
                    )
                )
        ae_qas = ae_qas[:5]

        citation_statements = extra_ai.get("citation_worthy_statements") or [
            f"Clear one-sentence definition: '{primary_kw.title()}' refers to [concise verified definition grounded in primary sources].",
            f"Key takeaway table comparing top {primary_kw} approaches by cost, speed, and best-fit team size.",
            f"Dated summary callout box highlighting the 3 most verifiable {niche} developments from {candidate.discovery_date}.",
        ]

        geo_opp = (
            "High"
            if len(question_kws) >= 4 or candidate.trend_classification in ("Evergreen Content", "Emerging Topic", "Trending Topic")
            else "Medium"
        )
        geo = GEOStrategy(
            opportunity_level=geo_opp,
            answer_first_intro=(
                f"Place a 45-65 word direct answer block immediately below the H1 summarizing what {primary_kw} is, "
                "who it affects, and the single clearest takeaway so Google AI Overviews, ChatGPT Search, Perplexity, "
                "Microsoft Copilot, and Gemini can extract it accurately."
            ),
            direct_answers_plan=(
                "Start each major H2 section with a 2-sentence direct answer before expanding into nuance, examples, and tables."
            ),
            authoritative_references_plan=(
                f"Cite at least 3-5 primary sources (academic, institutional, official docs) inline with clear publication years: "
                + ", ".join(s.source_name for s in sources[:4])
            ),
            facts_and_statistics_needed=[
                f"Primary dated adoption/usage statistic for {primary_kw} (human verified)",
                f"Comparative benchmark metric relevant to {config.target_country}",
                "Official policy, standard, or specification reference where applicable",
            ],
            named_entities=semantic_kws[:6] or [niche, primary_kw.title(), config.target_country],
            clear_definitions_needed=[
                f"Concise definition of {primary_kw}",
                f"Key sub-concepts: {', '.join(secondary_kws[:3])}",
            ],
            expert_insights_plan=(
                f"Include 1-2 attributed quotes or editorial commentary from a qualified {niche} practitioner with credentials."
            ),
            original_analysis_angle=extra_ai.get("unique_value_proposition", ""),
            citation_worthy_statements=citation_statements,
            author_credentials_requirement=(
                f"Publish under a named author profile with verifiable {niche} experience, LinkedIn/author schema sameAs links, "
                "and an editorial review note."
            ),
            transparent_dates_requirement=(
                "Display visible 'Published' and 'Last Updated' dates matching JSON-LD datePublished/dateModified."
            ),
            answer_engine_qas=ae_qas,
            disclaimer=(
                "GEO best practices improve clarity, entity grounding, and citation eligibility across AI search systems; "
                "rankings or AI citations are never guaranteed."
            ),
        )

        # 3. AEO & E-E-A-T Strategy
        aeo_opp = "High" if len(question_kws) >= 5 else "Medium"
        aeo = AEOStrategy(
            opportunity_level=aeo_opp,
            featured_snippet_opportunities=[
                f"Paragraph snippet: 'What is {primary_kw}?' (40-55 word definition box)",
                f"Ordered list snippet: 'How to implement {primary_kw}' (numbered H3 steps)",
                f"Table snippet: '{primary_kw} comparison matrix' (clean HTML <table>)",
            ],
            definition_queries=[f"what is {primary_kw}", f"{primary_kw} meaning in {niche.lower()}"],
            list_queries=[f"best {primary_kw} practices", f"top {primary_kw} challenges"],
            comparison_queries=[f"{primary_kw} vs alternatives", f"comparing {primary_kw} approaches"],
            howto_queries=[f"how to implement {primary_kw}", f"how to measure {primary_kw} roi"],
            qa_opportunities=question_kws[:5],
            structured_data_opportunities=[
                "FAQPage JSON-LD",
                "Article / BlogPosting JSON-LD",
                "HowTo structure (where step-by-step applies)",
                "BreadcrumbList JSON-LD",
            ],
            eeat_considerations=(
                f"Experience: include real walkthrough examples; Expertise: named {niche} author/reviewer; "
                "Authoritativeness: link to peer-reviewed/official sources; Trustworthiness: transparent dates, "
                "no fabricated claims, clear methodology disclosures."
            ),
            topical_authority_notes=(
                f"Connect this article to a cohesive {niche} topic cluster covering foundational guides, comparisons, "
                "case studies, and timely industry updates."
            ),
            semantic_seo_notes=(
                f"Cover contextual terms naturally: {', '.join(semantic_kws[:6])}."
            ),
            entity_seo_notes=(
                f"Disambiguate primary entity '{primary_kw}' alongside related entities ({niche}, {config.target_country}) "
                "in introductory copy and schema about/mentions fields."
            ),
            internal_topic_cluster=f"{niche} Core Topic Cluster -> {config.industry_category or niche}",
            content_originality_plan=(
                "Add original comparison matrix, practical checklists, and human-verified commentary rather than summarizing competitors."
            ),
            content_usefulness_plan=(
                f"Ensure {config.target_audience} can complete a concrete decision or action using only this guide."
            ),
        )

        # 4. WordPress Readiness (Planning only - NEVER auto-publishes)
        is_pillar_page = (
            candidate.trend_classification == "Evergreen Content"
            and any(w in candidate.topic.lower() for w in ("glossary", "hub", "complete guide", "roadmap", "framework"))
            and config.content_type in ("Educational", "Commercial", "Transactional")
        )
        wp_type = "WordPress Page" if is_pillar_page else "WordPress Post"
        wp_rationale = (
            "Recommended as a WordPress Page because it serves as a timeless, evergreen cornerstone/pillar resource "
            "meant for top-level navigation and internal topic cluster linking."
            if is_pillar_page
            else (
                f"Recommended as a WordPress Post because it fits chronological editorial publishing "
                f"({candidate.trend_classification}), category/tag taxonomies, RSS syndication, and BlogPosting schema."
            )
        )
        wp_tags = list(dict.fromkeys([primary_kw] + secondary_kws[:4] + [niche.lower()]))[:6]
        wp = WordPressReadiness(
            content_object_type=wp_type,
            type_rationale=wp_rationale,
            wp_category=config.industry_category or niche,
            suggested_tags=wp_tags,
            suggested_permalink=permalink,
            featured_image_concept=seo.featured_image_concept,
            featured_image_alt_text=seo.image_alt_text_suggestions[0],
            yoast_focus_keyphrase=primary_kw,
            yoast_seo_title=seo.seo_title,
            yoast_meta_description=seo.meta_description,
            rank_math_focus_keywords=", ".join([primary_kw] + secondary_kws[:4]),
            schema_type=seo.schema_markup_recommendation,
            internal_linking_plan="; ".join(seo.internal_linking_opportunities),
        )

        return seo, geo, aeo, wp, sources
