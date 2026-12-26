"""Strict evidence-grounded prompt templates for AI blog synthesis and SEO/GEO/AEO planning."""

from __future__ import annotations

SYSTEM_PROMPT = """You are a senior Blog Research Strategist, SEO Architect, GEO (Generative Engine Optimization) Specialist, and AEO Specialist.
CRITICAL RULES:
1. Analyze ONLY the supplied research evidence. Never fabricate Google Search volumes, Google Trends scores, CPC, keyword difficulty, or competitor rankings.
2. Distinguish clearly between collected evidence and editorial recommendations.
3. Never guarantee search rankings or AI citations.
4. Avoid clickbait, misleading claims, and keyword stuffing.
5. Output ONLY valid JSON matching the requested schema. No extra prose outside JSON."""


def build_blog_enrichment_prompt(
    *,
    topic: str,
    primary_keyword: str,
    niche: str,
    country: str,
    audience: str,
    content_type: str,
    min_words: int,
    max_words: int,
    evidence_snippets: list[str],
    competitor_summaries: list[str],
    question_queries: list[str],
) -> str:
    ev_block = "\n".join(f"- {s[:260]}" for s in evidence_snippets[:10]) or "- Limited public snippets collected."
    comp_block = "\n".join(f"- {c[:240]}" for c in competitor_summaries[:8]) or "- No full competitor pages accessible."
    q_block = "\n".join(f"- {q}" for q in question_queries[:10]) or "- None collected."

    return f"""Prepare an evidence-based blog strategy and complete article outline in JSON for:
Topic: {topic}
Primary Keyword: {primary_keyword}
Niche: {niche}
Target Country: {country}
Target Audience: {audience}
Content Type: {content_type}
Word Count Range: {min_words}-{max_words}

Collected Real Evidence:
{ev_block}

Observed Competitor Coverage:
{comp_block}

Real User Questions / Suggestions:
{q_block}

Return strictly valid JSON with these keys:
{{
  "recommended_title": "Clear, non-clickbait SEO title containing primary keyword",
  "alternative_title_1": "Alternative title 1",
  "alternative_title_2": "Alternative title 2",
  "alternative_title_3": "Alternative title 3",
  "short_engaging_title": "Short title under 55 chars",
  "meta_title": "50-60 character SEO title",
  "meta_description": "140-160 character meta description",
  "main_idea": "2-3 sentence thesis grounded in the collected evidence",
  "unique_value_proposition": "Specific angle that fills competitor content gaps",
  "content_gap_summary": "What observed competitors miss and how this article solves it",
  "intro_concept": "Answer-first introduction concept (3-4 sentences)",
  "sections": [
    {{
      "h2_heading": "Logical H2 section heading (provide 11 to 13 total sections)",
      "h3_subheadings": ["H3 subheading 1", "H3 subheading 2"],
      "section_explanation": "What to discuss under this heading",
      "key_information": "Key evidence-backed points",
      "questions_to_answer": ["Specific reader question"],
      "suggested_examples": "Practical example to include",
      "statistics_required": "Type of verified statistic to cite (flag human verification)"
    }}
  ],
  "conclusion_idea": "Actionable conclusion & next steps",
  "faqs": [
    {{"question": "Reader question 1?", "concise_answer": "Direct 2-sentence answer"}}
  ],
  "answer_engine_qas": [
    {{"question": "Direct AI answer-engine question?", "concise_answer": "Concise citation-ready answer"}}
  ],
  "citation_worthy_statements": ["Factual, structured framing statement"],
  "human_verification_required": ["Specific claims/stats a human editor must verify before publishing"]
}}
Ensure sections has between 10 and 14 entries and faqs has between 5 and 7 entries and answer_engine_qas has between 3 and 5 entries."""
