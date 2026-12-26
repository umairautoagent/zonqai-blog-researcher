"""Title generation, complete 10-15 H2 blog outlines, FAQs, and writing recommendations."""

from __future__ import annotations

import re
from typing import Any

from src.ai.base import BaseAIProvider
from src.ai.prompts import SYSTEM_PROMPT, build_blog_enrichment_prompt
from src.core.models import (
    BlogOutline,
    CompetitorRecord,
    FAQItem,
    KeywordRecord,
    OutlineSection,
    ResearchConfig,
    SearchIntentAnalysis,
    WritingRecommendations,
)
from src.engine.discovery import DiscoveredTopicCandidate


def slugify(text: str, max_len: int = 62) -> str:
    s = re.sub(r"[^a-z0-9\s-]", "", text.lower())
    s = re.sub(r"[\s_-]+", "-", s).strip("-")
    if len(s) > max_len:
        s = s[:max_len].rsplit("-", 1)[0]
    return s or "blog-article"


def fit_length(text: str, min_len: int, max_len: int, pad_phrase: str = "") -> str:
    txt = re.sub(r"\s+", " ", text).strip()
    if len(txt) < min_len and pad_phrase:
        txt = f"{txt} {pad_phrase}".strip()
    if len(txt) > max_len:
        cut = txt[: max_len - 1].rsplit(" ", 1)[0].rstrip(" ,;:-")
        txt = cut if len(cut) >= min_len else txt[:max_len].rstrip(" ,;:-")
    return txt


def _deterministic_titles(
    topic: str, primary_kw: str, niche: str, audience: str, intent: str
) -> dict[str, str]:
    kw_title = primary_kw.title()
    aud_short = audience.split(",")[0].strip() or "Professionals"
    base_topic = topic.strip().rstrip(".")

    if intent == "Commercial Investigation":
        rec = f"{kw_title}: Complete Comparison, Key Trade-Offs, and Buyer Guide (2026)"
    elif intent == "Transactional":
        rec = f"{kw_title}: Practical Selection Checklist, Pricing Factors, and Setup Guide"
    else:
        rec = f"{kw_title}: Evidence-Based Guide, Strategy, and Key Takeaways (2026)"

    if len(base_topic) <= 68 and primary_kw.lower() in base_topic.lower():
        rec = f"{base_topic}: Complete Strategy & Practical Guide"

    alt1 = f"How {kw_title} Works: Step-by-Step Playbook for {aud_short}"
    alt2 = f"{kw_title} Explained: Trends, Challenges, and Proven Best Practices"
    alt3 = f"What You Need to Know About {kw_title} in {niche} Today"
    short_title = fit_length(f"{kw_title}: Practical 2026 Guide", 20, 54)
    meta_title = fit_length(f"{kw_title}: Complete Guide & Strategy (2026)", 48, 60)
    meta_desc = fit_length(
        f"Explore {primary_kw} with research-backed insights, step-by-step frameworks, competitor takeaways, and practical tips for {aud_short.lower()}.",
        138,
        160,
        pad_phrase="Read the full evidence-based guide.",
    )
    slug = slugify(primary_kw + "-guide")

    return {
        "recommended_title": rec[:110],
        "alternative_title_1": alt1[:110],
        "alternative_title_2": alt2[:110],
        "alternative_title_3": alt3[:110],
        "short_engaging_title": short_title,
        "meta_title": meta_title,
        "meta_description": meta_desc,
        "url_slug": slug,
        "evaluation_notes": (
            f"Evaluated for front-loaded primary keyword ('{primary_kw}'), {intent} intent alignment, "
            "clarity, zero clickbait, and audience relevance."
        ),
    }


def _deterministic_sections(
    topic: str,
    primary_kw: str,
    niche: str,
    audience: str,
    secondary_kws: list[str],
    questions: list[str],
) -> list[OutlineSection]:
    """Generate 12 structured, non-repetitive H2 sections (strictly inside 10-15 H2s)."""
    kw = primary_kw.title()
    sec1 = secondary_kws[0].title() if len(secondary_kws) > 0 else f"{kw} Fundamentals"
    sec2 = secondary_kws[1].title() if len(secondary_kws) > 1 else f"{kw} Benefits"
    q1 = questions[0] if len(questions) > 0 else f"What is {primary_kw}?"
    q2 = questions[1] if len(questions) > 1 else f"How does {primary_kw} work?"
    q3 = questions[2] if len(questions) > 2 else f"How to implement {primary_kw}?"
    q4 = questions[3] if len(questions) > 3 else f"What are the main challenges of {primary_kw}?"

    return [
        OutlineSection(
            h2_heading=f"What Is {kw}? Clear Definition and Core Scope",
            h3_subheadings=[f"How {kw} Fits Into Modern {niche}", "Key Terminology Readers Should Know"],
            section_explanation=f"Provide a crisp, citation-ready definition of {primary_kw} and explain why it is gaining attention now.",
            key_information="Answer-first 50-word definition block, core scope, and how it differs from adjacent concepts.",
            questions_to_answer=[q1],
            suggested_examples=f"Plain-language real-world example of {primary_kw} in action.",
            statistics_required="Verify latest industry adoption percentage from a primary research report before publishing.",
        ),
        OutlineSection(
            h2_heading=f"Why {kw} Matters Now: Latest Market and Industry Signals",
            h3_subheadings=["Recent Developments and Shifting Expectations", f"Direct Impact on {audience.split(',')[0].strip()}"],
            section_explanation="Connect the topic to verified recent news, community discussions, and market drivers.",
            key_information="Summarize collected news/academic signals with dated source citations.",
            questions_to_answer=[f"Why is {primary_kw} trending right now?"],
            suggested_examples="Timeline of key shifts over the past 12 months.",
            statistics_required="Cite dated market growth or benchmark figures (human verification required).",
        ),
        OutlineSection(
            h2_heading=f"How {kw} Works in Practice: Architecture and Core Mechanics",
            h3_subheadings=["Essential Building Blocks", "End-to-End Workflow Breakdown"],
            section_explanation="Demystify how the process, technology, or methodology operates step by step.",
            key_information="Visual process flow, inputs/outputs, and operational prerequisites.",
            questions_to_answer=[q2],
            suggested_examples="Annotated workflow walkthrough showing input -> execution -> measurable output.",
            statistics_required="Operational efficiency or time-saved benchmarks from verifiable studies.",
        ),
        OutlineSection(
            h2_heading=f"Key Benefits and Strategic Advantages of {sec1}",
            h3_subheadings=["Short-Term Operational Gains", "Long-Term Strategic Value"],
            section_explanation="Detail concrete, non-hyped benefits supported by real-world observations.",
            key_information="Quantifiable vs qualitative advantages tailored to target reader goals.",
            questions_to_answer=[f"What tangible results can teams expect from {primary_kw}?"],
            suggested_examples="Before-and-after operational comparison table.",
            statistics_required="Verified ROI or productivity improvement metrics with named source.",
        ),
        OutlineSection(
            h2_heading=f"Step-by-Step Implementation Guide for {kw}",
            h3_subheadings=["Phase 1: Assessment and Readiness", "Phase 2: Execution and Pilot Launch", "Phase 3: Scaling and Optimization"],
            section_explanation="Deliver an actionable roadmap readers can execute immediately.",
            key_information="Ordered steps, owner roles, milestones, and decision gates.",
            questions_to_answer=[q3],
            suggested_examples="30-60-90 day rollout checklist.",
            statistics_required="Typical implementation timeline benchmarks.",
        ),
        OutlineSection(
            h2_heading=f"Comparing Top Approaches, Tools, and Solutions for {kw}",
            h3_subheadings=["Evaluation Criteria That Matter Most", "Side-by-Side Comparison Matrix"],
            section_explanation="Help readers evaluate options objectively without promotional bias.",
            key_information="Comparison table covering capabilities, complexity, cost model, and best-fit scenarios.",
            questions_to_answer=[f"Which approach or tool is best for {primary_kw}?"],
            suggested_examples="Structured comparison table across 3-4 distinct solution tiers.",
            statistics_required="Verify current pricing and feature tiers directly on vendor sites.",
        ),
        OutlineSection(
            h2_heading=f"Common Challenges, Risks, and Mistakes in {kw}",
            h3_subheadings=["Pitfalls Observed in Real Deployments", "How to Mitigate Risk Early"],
            section_explanation="Address real friction points raised in forums and competitor gaps.",
            key_information="Top 5 failure modes paired with concrete prevention tactics.",
            questions_to_answer=[q4],
            suggested_examples="Troubleshooting table mapping symptoms -> root cause -> fix.",
            statistics_required="Cite credible failure-rate or bottleneck surveys if available.",
        ),
        OutlineSection(
            h2_heading=f"Real-World Use Cases and Practical Applications of {sec2}",
            h3_subheadings=["Small & Mid-Market Team Scenarios", "Enterprise or High-Scale Scenarios"],
            section_explanation="Show how different segments apply the concepts in real workflows.",
            key_information="3 concrete scenarios highlighting context, action, and observed result.",
            questions_to_answer=[f"Where does {primary_kw} deliver the highest practical value?"],
            suggested_examples="Mini case studies referencing verifiable public deployments.",
            statistics_required="Documented outcome metrics from named public case studies (verify before publishing).",
        ),
        OutlineSection(
            h2_heading=f"KPIs, Metrics, and Measuring Success for {kw}",
            h3_subheadings=["Leading Indicators vs Lagging Outcomes", "Reporting Cadence and Dashboards"],
            section_explanation="Equip readers to measure performance and prove value to stakeholders.",
            key_information="5-7 core KPIs with clear formulas and review intervals.",
            questions_to_answer=[f"How do you measure ROI from {primary_kw}?"],
            suggested_examples="Sample KPI scorecard table.",
            statistics_required="Industry median target benchmarks (flag for human verification).",
        ),
        OutlineSection(
            h2_heading=f"Governance, Compliance, Quality, and Security Considerations",
            h3_subheadings=["Regulatory and Trust Requirements", "Human-in-the-Loop Quality Controls"],
            section_explanation="Cover trust, compliance, accuracy, and risk management often omitted by shallow competitors.",
            key_information="Checklist for data privacy, auditability, and E-E-A-T verification.",
            questions_to_answer=[f"What compliance or governance rules apply to {primary_kw}?"],
            suggested_examples="Pre-launch governance review checklist.",
            statistics_required="Verify applicable regional regulations for the target country.",
        ),
        OutlineSection(
            h2_heading=f"Expert Best Practices and Pro Tips to Outperform Standard Approaches",
            h3_subheadings=["High-Leverage Optimizations", "What Top Practitioners Do Differently"],
            section_explanation="Share nuanced editorial insights and practitioner-level guidance that differentiate the post.",
            key_information="Actionable advanced tips and opportunities to incorporate SME quotes.",
            questions_to_answer=[f"What separates high-performing {primary_kw} strategies from average ones?"],
            suggested_examples="Checklist of 5 advanced optimization tactics.",
            statistics_required="Solicit 1-2 original practitioner quotes or internal benchmarks.",
        ),
        OutlineSection(
            h2_heading=f"Future Outlook for {kw}: What to Watch Next",
            h3_subheadings=["Emerging Trends on the Horizon", "How to Future-Proof Your Strategy"],
            section_explanation="Provide a grounded forward-looking perspective without speculative hype.",
            key_information="Near-term developments to track and quarterly review triggers.",
            questions_to_answer=[f"How is {primary_kw} expected to evolve over the next 12-24 months?"],
            suggested_examples="Quarterly review checklist for keeping the article fresh.",
            statistics_required="Reference reputable analyst forecasts with publication dates.",
        ),
    ]


class BlogOutlineEngine:
    """Builds evaluated titles, 10-15 H2 outlines, 5-8 FAQs, and writing briefs (AI + fallback)."""

    def __init__(self, ai_provider: BaseAIProvider) -> None:
        self.ai_provider = ai_provider

    def build_outline_and_titles(
        self,
        candidate: DiscoveredTopicCandidate,
        config: ResearchConfig,
        keywords: list[KeywordRecord],
        intent_analysis: SearchIntentAnalysis,
        competitors: list[CompetitorRecord],
        content_gap_summary: str,
    ) -> tuple[dict[str, str], BlogOutline, WritingRecommendations, dict[str, Any]]:
        """Returns (title_bundle, blog_outline, writing_recs, extra_ai_fields)."""
        primary_kw = candidate.primary_keyword
        niche = config.effective_niche
        secondary_kws = [k.keyword for k in keywords if k.keyword_type == "Secondary"]
        question_kws = [k.keyword for k in keywords if k.keyword_type == "Question"]

        # Deterministic baseline first (guaranteed compliant structure)
        titles = _deterministic_titles(
            candidate.topic,
            primary_kw,
            niche,
            config.target_audience,
            intent_analysis.primary_intent,
        )
        sections = _deterministic_sections(
            candidate.topic,
            primary_kw,
            niche,
            config.target_audience,
            secondary_kws,
            question_kws,
        )
        faqs = [
            FAQItem(
                question=q.capitalize() if not q.endswith("?") else q[0].upper() + q[1:],
                concise_answer=(
                    f"Provide a direct, 2-sentence evidence-based answer addressing '{q}' "
                    f"with clear definitions and a verified reference."
                ),
            )
            for q in question_kws[:6]
        ]
        while len(faqs) < 5:
            idx = len(faqs) + 1
            faqs.append(
                FAQItem(
                    question=f"What should readers know about {primary_kw} (key point {idx})?",
                    concise_answer=f"Summarize practical, verified guidance on {primary_kw} tailored to {config.target_audience}.",
                )
            )

        intro_concept = (
            f"Open with a concise 2-3 sentence answer-first summary defining {primary_kw} and its immediate relevance "
            f"in {config.target_country}, followed by a quick preview of the framework, comparison, and checklist inside."
        )
        conclusion_idea = (
            f"Synthesize the 3 highest-impact actions for {primary_kw}, point readers to a logical next step, "
            "and invite them to bookmark/share or explore related pillar resources."
        )
        main_idea = (
            f"Deliver an authoritative, evidence-backed guide to {candidate.topic} that bridges the gaps left by "
            f"surface-level coverage and equips {config.target_audience} with actionable frameworks."
        )
        uvp = (
            f"Combines verified {config.research_period} developments, competitor gap coverage, structured comparison tables, "
            "and answer-ready GEO/AEO summaries in one practical guide."
        )

        extra_ai: dict[str, Any] = {
            "main_idea": main_idea,
            "unique_value_proposition": uvp,
            "content_gap_summary": content_gap_summary,
            "answer_engine_qas": [],
            "citation_worthy_statements": [],
            "human_verification_required": [],
            "ai_enhanced": False,
        }

        # Optional AI enrichment using strictly collected evidence
        if self.ai_provider.is_available:
            ev_snippets = [
                f"[{e.source_name}] {e.title} ({e.published_at}): {e.snippet}"
                for e in candidate.evidence_items[:8]
            ]
            comp_summaries = [
                f"{c.website_name} ({c.content_depth}): {c.page_title} | Missing: {c.missing_information}"
                for c in competitors[:6]
            ]
            prompt = build_blog_enrichment_prompt(
                topic=candidate.topic,
                primary_keyword=primary_kw,
                niche=niche,
                country=config.target_country,
                audience=config.target_audience,
                content_type=config.content_type,
                min_words=config.min_word_count,
                max_words=config.max_word_count,
                evidence_snippets=ev_snippets,
                competitor_summaries=comp_summaries,
                question_queries=question_kws,
            )
            ai_data = self.ai_provider.generate_json(SYSTEM_PROMPT, prompt)
            if isinstance(ai_data, dict):
                extra_ai["ai_enhanced"] = True
                for key in (
                    "recommended_title",
                    "alternative_title_1",
                    "alternative_title_2",
                    "alternative_title_3",
                    "short_engaging_title",
                ):
                    if isinstance(ai_data.get(key), str) and len(ai_data[key].strip()) >= 10:
                        titles[key] = ai_data[key].strip()[:120]
                if isinstance(ai_data.get("meta_title"), str) and ai_data["meta_title"].strip():
                    titles["meta_title"] = fit_length(ai_data["meta_title"], 45, 60)
                if isinstance(ai_data.get("meta_description"), str) and ai_data["meta_description"].strip():
                    titles["meta_description"] = fit_length(ai_data["meta_description"], 130, 160)
                if isinstance(ai_data.get("main_idea"), str) and ai_data["main_idea"].strip():
                    extra_ai["main_idea"] = ai_data["main_idea"].strip()
                if isinstance(ai_data.get("unique_value_proposition"), str) and ai_data["unique_value_proposition"].strip():
                    extra_ai["unique_value_proposition"] = ai_data["unique_value_proposition"].strip()
                if isinstance(ai_data.get("content_gap_summary"), str) and ai_data["content_gap_summary"].strip():
                    extra_ai["content_gap_summary"] = ai_data["content_gap_summary"].strip()
                if isinstance(ai_data.get("intro_concept"), str) and ai_data["intro_concept"].strip():
                    intro_concept = ai_data["intro_concept"].strip()
                if isinstance(ai_data.get("conclusion_idea"), str) and ai_data["conclusion_idea"].strip():
                    conclusion_idea = ai_data["conclusion_idea"].strip()

                raw_secs = ai_data.get("sections")
                if isinstance(raw_secs, list) and len(raw_secs) >= 10:
                    parsed_secs: list[OutlineSection] = []
                    for s in raw_secs[:15]:
                        if isinstance(s, dict) and s.get("h2_heading"):
                            parsed_secs.append(
                                OutlineSection(
                                    h2_heading=str(s["h2_heading"]).strip(),
                                    h3_subheadings=[str(x).strip() for x in (s.get("h3_subheadings") or [])[:4] if str(x).strip()],
                                    section_explanation=str(s.get("section_explanation") or "").strip(),
                                    key_information=str(s.get("key_information") or "").strip(),
                                    questions_to_answer=[str(x).strip() for x in (s.get("questions_to_answer") or [])[:3] if str(x).strip()],
                                    suggested_examples=str(s.get("suggested_examples") or "").strip(),
                                    statistics_required=str(s.get("statistics_required") or "").strip(),
                                )
                            )
                    if 10 <= len(parsed_secs) <= 15:
                        sections = parsed_secs

                raw_faqs = ai_data.get("faqs")
                if isinstance(raw_faqs, list) and len(raw_faqs) >= 5:
                    parsed_faqs = [
                        FAQItem(
                            question=str(f.get("question", "")).strip(),
                            concise_answer=str(f.get("concise_answer", "")).strip(),
                        )
                        for f in raw_faqs[:8]
                        if isinstance(f, dict) and f.get("question")
                    ]
                    if 5 <= len(parsed_faqs) <= 8:
                        faqs = parsed_faqs

                if isinstance(ai_data.get("answer_engine_qas"), list):
                    extra_ai["answer_engine_qas"] = ai_data["answer_engine_qas"][:5]
                if isinstance(ai_data.get("citation_worthy_statements"), list):
                    extra_ai["citation_worthy_statements"] = [
                        str(x).strip() for x in ai_data["citation_worthy_statements"][:5] if str(x).strip()
                    ]
                if isinstance(ai_data.get("human_verification_required"), list):
                    extra_ai["human_verification_required"] = [
                        str(x).strip() for x in ai_data["human_verification_required"][:6] if str(x).strip()
                    ]

        # Enforce strictly 10-15 H2 sections and 5-8 FAQs
        sections = sections[:15]
        faqs = faqs[:8]

        suggested_wc = int(round((config.min_word_count + config.max_word_count) / 2.0 / 100.0) * 100)
        if candidate.trend_classification == "Breaking News":
            suggested_wc = max(config.min_word_count, min(suggested_wc, 1600))
        elif candidate.trend_classification == "Evergreen Content":
            suggested_wc = min(config.max_word_count, max(suggested_wc, 2200))

        outline = BlogOutline(
            h1_title=titles["recommended_title"],
            introduction_concept=intro_concept,
            sections=sections,
            case_studies=[
                f"Documented real-world adoption example of {primary_kw} in {niche} (verify primary source before publication).",
                f"Comparative before/after operational scenario tailored to {config.target_audience.split(',')[0].strip()}.",
            ],
            conclusion_idea=conclusion_idea,
            faqs=faqs,
        )

        human_checks = extra_ai["human_verification_required"] or [
            f"Verify all current statistics, dates, and regulatory details for '{primary_kw}' in {config.target_country}.",
            "Confirm pricing, product features, and official vendor documentation on primary websites.",
            "Review all source URLs to ensure citations match the exact factual claims in the final draft.",
            "Add original author bio/credentials and editorial review timestamp for E-E-A-T compliance.",
        ]

        writing_recs = WritingRecommendations(
            recommended_tone="Authoritative, clear, practical, and evidence-based (zero hype or fluff)",
            target_audience=config.target_audience,
            reader_knowledge_level="Intermediate (with clear foundational definitions for beginners)",
            suggested_word_count=suggested_wc,
            main_message=extra_ai["main_idea"],
            unique_selling_proposition=extra_ai["unique_value_proposition"],
            recommended_examples=[
                f"Step-by-step walkthrough of implementing {primary_kw}",
                "Side-by-side comparison table contrasting leading approaches",
                "Real troubleshooting checklist covering common implementation mistakes",
            ],
            suggested_original_research=(
                f"Run a quick 5-question practitioner poll or audit 5-10 live {niche} examples to include original data."
            ),
            expert_commentary_opportunities=(
                f"Request 2-3 brief quotes from practitioners or subject-matter specialists in {niche}."
            ),
            supporting_statistics_required=[
                f"Current {niche} adoption or usage rate from a dated primary study",
                f"Measurable efficiency, cost, or outcome benchmark related to {primary_kw}",
                "Regional market context relevant to " + config.target_country,
            ],
            potential_visual_content=[
                f"Process flow diagram illustrating how {primary_kw} works",
                "Structured comparison matrix graphic",
                "Downloadable / printable readiness checklist visual",
            ],
            recommended_cta=(
                f"Invite readers to download a related {niche} checklist, subscribe to {config.website_name} updates, "
                "or explore the pillar guide."
            ),
            potential_internal_links=[
                f"{config.website_name} {niche} Pillar Guide",
                f"Related {niche} Tools & Resources Hub",
                f"{niche} Case Studies / Templates Archive",
            ],
            human_verification_required=human_checks,
        )

        return titles, outline, writing_recs, extra_ai
