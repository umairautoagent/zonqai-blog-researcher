"""Pydantic domain models covering the full AI Blog Research & SEO/GEO specification."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from pydantic import BaseModel, Field

from src.core.constants import METRIC_UNAVAILABLE


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def today_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


class ResearchConfig(BaseModel):
    """User configuration for a blog research session."""

    session_name: str = ""
    mode: str = "both"  # automatic | manual | both
    website_name: str = "ZonqAI Blog"
    website_url: str = "https://example.com"
    niche: str = "Artificial Intelligence"
    custom_niche: str = ""
    target_country: str = "United States"
    target_region: str = ""
    target_audience: str = "Tech founders, marketers, and business decision-makers"
    language: str = "English"
    industry_category: str = "Technology & AI"
    content_type: str = "Informational"
    research_period: str = "30 days"
    topic_count: int = Field(default=20, ge=1, le=50)
    min_word_count: int = Field(default=1500, ge=300, le=10000)
    max_word_count: int = Field(default=2800, ge=500, le=15000)
    seo_difficulty_preference: str = "Low to Medium"
    target_search_intent: str = "Informational"
    publishing_frequency: str = "3 posts per week"
    manual_topics: list[str] = Field(default_factory=list)
    enabled_sources: list[str] = Field(
        default_factory=lambda: [
            "google_news",
            "google_autocomplete",
            "google_trends",
            "bing_news",
            "bing_autocomplete",
            "reddit",
            "wikipedia",
            "youtube",
            "hackernews",
            "openalex",
            "web_serp",
        ]
    )
    ai_provider: str = "gemini"
    ai_model: str = "gemini-2.5-flash"
    use_ai: bool = True

    @property
    def effective_niche(self) -> str:
        return self.custom_niche.strip() if self.custom_niche.strip() else self.niche.strip()


class SourceHealthRecord(BaseModel):
    """Tracks whether each research source was accessible or unavailable."""

    source_id: str
    source_name: str
    status: str  # Available | Partial | Unavailable | Disabled
    items_collected: int = 0
    message: str = ""
    checked_at: str = Field(default_factory=utc_now_iso)


class SourceEvidence(BaseModel):
    """Verified research source record attached to a blog topic."""

    blog_id: str = ""
    source_name: str
    source_url: str
    source_type: str = "Web Article"  # News, Official, Academic, Forum, Search Suggest, Trends, Competitor
    publication_date: str = "Not Available"
    access_date: str = Field(default_factory=today_iso)
    relevant_findings: str = ""
    evidence_quote: str = ""
    reliability_assessment: str = "Medium"  # High | Medium | Low | Needs Verification
    verification_status: str = "Source Collected - Human Fact Check Recommended"


class KeywordRecord(BaseModel):
    """Individual keyword entry for Sheet 3 (Keyword Research)."""

    blog_id: str = ""
    keyword: str
    keyword_type: str  # Primary | Secondary | Long-tail | Semantic | Question
    search_intent: str = "Informational"
    search_volume: str = METRIC_UNAVAILABLE
    search_volume_source: str = "Unavailable (No Paid Volume API Configured)"
    keyword_difficulty: str = METRIC_UNAVAILABLE
    cpc: str = METRIC_UNAVAILABLE
    country: str = "United States"
    trend_direction: str = "Unavailable"
    data_retrieval_date: str = Field(default_factory=today_iso)
    is_estimated: bool = False
    notes: str = ""


class SearchIntentAnalysis(BaseModel):
    """Deep search intent profile for a blog topic."""

    primary_intent: str = "Informational"
    search_reason: str = ""
    user_main_problem: str = ""
    user_expectations: str = ""
    information_wanted: list[str] = Field(default_factory=list)
    questions_to_answer: list[str] = Field(default_factory=list)
    desired_outcome: str = ""


class CompetitorRecord(BaseModel):
    """Analyzed competitor SERP page for Sheet 6 (Competitor Analysis)."""

    blog_id: str = ""
    website_name: str
    page_title: str
    page_url: str
    content_type: str = "Article"
    main_topic_coverage: str = ""
    content_strengths: str = ""
    content_weaknesses: str = ""
    missing_information: str = ""
    content_depth: str = "Medium"  # Shallow | Medium | Comprehensive | Unavailable
    word_count_observed: int = 0
    headings_observed: list[str] = Field(default_factory=list)
    publication_update_date: str = "Not Disclosed"
    access_status: str = "Accessible"  # Accessible | Snippet Only | Blocked by robots.txt | Unavailable


class OutlineSection(BaseModel):
    """One H2 section with nested H3 subheadings and editorial notes."""

    h2_heading: str
    h3_subheadings: list[str] = Field(default_factory=list)
    section_explanation: str = ""
    key_information: str = ""
    questions_to_answer: list[str] = Field(default_factory=list)
    suggested_examples: str = ""
    statistics_required: str = ""


class FAQItem(BaseModel):
    """FAQ entry for blog outlines and FAQ schema."""

    question: str
    concise_answer: str = ""


class BlogOutline(BaseModel):
    """Complete article outline (strictly 10-15 H2s and 5-8 FAQs)."""

    h1_title: str = ""
    introduction_concept: str = ""
    sections: list[OutlineSection] = Field(default_factory=list)
    case_studies: list[str] = Field(default_factory=list)
    conclusion_idea: str = ""
    faqs: list[FAQItem] = Field(default_factory=list)


class AnswerEngineQA(BaseModel):
    """GEO answer-engine Q&A pair."""

    question: str
    concise_answer: str
    target_engines: str = "Google AI Overviews, ChatGPT Search, Perplexity, Copilot, Gemini"


class SEOStrategy(BaseModel):
    """Complete on-page and technical SEO strategy."""

    primary_keyword: str = ""
    secondary_keywords: list[str] = Field(default_factory=list)
    keyword_placement_strategy: str = ""
    seo_title: str = ""
    meta_description: str = ""
    url_slug: str = ""
    h1_recommendation: str = ""
    h2_h3_structure_notes: str = ""
    suggested_word_count: int = 1800
    internal_linking_opportunities: list[str] = Field(default_factory=list)
    external_authoritative_links: list[str] = Field(default_factory=list)
    image_suggestions: list[str] = Field(default_factory=list)
    image_alt_text_suggestions: list[str] = Field(default_factory=list)
    featured_image_concept: str = ""
    schema_markup_recommendation: str = "Article, FAQPage, BreadcrumbList"
    faq_schema_opportunity: str = ""
    article_schema_opportunity: str = ""
    breadcrumb_recommendation: str = ""
    readability_recommendations: str = ""
    content_freshness_requirements: str = ""
    on_page_seo_checklist: list[str] = Field(default_factory=list)
    technical_seo_notes: str = ""


class GEOStrategy(BaseModel):
    """Generative Engine Optimization strategy."""

    opportunity_level: str = "High"  # High | Medium | Low
    answer_first_intro: str = ""
    direct_answers_plan: str = ""
    authoritative_references_plan: str = ""
    facts_and_statistics_needed: list[str] = Field(default_factory=list)
    named_entities: list[str] = Field(default_factory=list)
    clear_definitions_needed: list[str] = Field(default_factory=list)
    expert_insights_plan: str = ""
    original_analysis_angle: str = ""
    citation_worthy_statements: list[str] = Field(default_factory=list)
    author_credentials_requirement: str = ""
    transparent_dates_requirement: str = "Display original publication date and visible 'Last Updated' timestamp."
    answer_engine_qas: list[AnswerEngineQA] = Field(default_factory=list)
    disclaimer: str = (
        "GEO recommendations improve discoverability and citation readiness; "
        "no rankings or AI citations are guaranteed."
    )


class AEOStrategy(BaseModel):
    """Answer Engine Optimization & E-E-A-T strategy."""

    opportunity_level: str = "High"
    featured_snippet_opportunities: list[str] = Field(default_factory=list)
    definition_queries: list[str] = Field(default_factory=list)
    list_queries: list[str] = Field(default_factory=list)
    comparison_queries: list[str] = Field(default_factory=list)
    howto_queries: list[str] = Field(default_factory=list)
    qa_opportunities: list[str] = Field(default_factory=list)
    structured_data_opportunities: list[str] = Field(default_factory=list)
    eeat_considerations: str = ""
    topical_authority_notes: str = ""
    semantic_seo_notes: str = ""
    entity_seo_notes: str = ""
    internal_topic_cluster: str = ""
    content_originality_plan: str = ""
    content_usefulness_plan: str = ""


class WritingRecommendations(BaseModel):
    """Editorial guidance and human verification flags."""

    recommended_tone: str = "Authoritative, clear, practical, evidence-driven"
    target_audience: str = ""
    reader_knowledge_level: str = "Intermediate"
    suggested_word_count: int = 1800
    main_message: str = ""
    unique_selling_proposition: str = ""
    recommended_examples: list[str] = Field(default_factory=list)
    suggested_original_research: str = ""
    expert_commentary_opportunities: str = ""
    supporting_statistics_required: list[str] = Field(default_factory=list)
    potential_visual_content: list[str] = Field(default_factory=list)
    recommended_cta: str = ""
    potential_internal_links: list[str] = Field(default_factory=list)
    human_verification_required: list[str] = Field(default_factory=list)


class WordPressReadiness(BaseModel):
    """WordPress publishing readiness (never auto-publishes)."""

    content_object_type: str = "WordPress Post"  # WordPress Post | WordPress Page
    type_rationale: str = ""
    wp_category: str = ""
    suggested_tags: list[str] = Field(default_factory=list)
    suggested_permalink: str = ""
    featured_image_concept: str = ""
    featured_image_alt_text: str = ""
    yoast_focus_keyphrase: str = ""
    yoast_seo_title: str = ""
    yoast_meta_description: str = ""
    rank_math_focus_keywords: str = ""
    schema_type: str = "Article + FAQPage"
    internal_linking_plan: str = ""


class OpportunityScoreBreakdown(BaseModel):
    """Transparent 0-100 opportunity score breakdown."""

    search_demand_score: float = 0.0           # max 20
    trend_momentum_score: float = 0.0          # max 15
    search_intent_relevance_score: float = 0.0 # max 15
    competition_opportunity_score: float = 0.0 # max 15
    content_gap_opportunity_score: float = 0.0 # max 15
    audience_relevance_score: float = 0.0      # max 10
    evergreen_potential_score: float = 0.0     # max 10
    total_score: float = 0.0                   # 0-100
    priority_label: str = "Moderate Opportunity"
    is_provisional: bool = False
    missing_metrics_notes: list[str] = Field(default_factory=list)
    methodology_explanation: str = ""


class BlogResearchRecord(BaseModel):
    """Master record for one completely researched blog topic."""

    blog_id: str  # e.g., BLOG-01 .. BLOG-20
    research_date: str = Field(default_factory=today_iso)
    research_timestamp: str = Field(default_factory=utc_now_iso)
    discovery_date: str = Field(default_factory=today_iso)
    research_period: str = "30 days"

    blog_category: str = ""
    topic: str = ""
    recommended_title: str = ""
    alternative_title_1: str = ""
    alternative_title_2: str = ""
    alternative_title_3: str = ""
    short_engaging_title: str = ""
    title_evaluation_notes: str = ""

    primary_keyword: str = ""
    search_intent: str = "Informational"
    target_country: str = "United States"
    target_audience: str = ""

    trend_classification: str = "Trending Topic"
    trend_direction: str = "Unavailable"
    trend_alert: bool = False
    trend_alert_reason: str = ""
    relevance_score: float = 0.0
    supporting_evidence: str = ""

    search_volume_display: str = METRIC_UNAVAILABLE
    keyword_difficulty_display: str = METRIC_UNAVAILABLE
    competition_level: str = "Medium (Observed SERP)"
    content_gap_summary: str = ""
    main_idea: str = ""
    unique_value_proposition: str = ""
    suggested_word_count: int = 1800

    recommended_seo_title: str = ""
    meta_description: str = ""
    url_slug: str = ""

    opportunity_score: OpportunityScoreBreakdown = Field(default_factory=OpportunityScoreBreakdown)
    priority: str = "Good Opportunity"
    geo_opportunity: str = "High"
    aeo_opportunity: str = "High"
    publication_priority: int = 1
    suggested_publish_date: str = ""
    research_status: str = "Completed"
    data_provenance_note: str = ""

    intent_analysis: SearchIntentAnalysis = Field(default_factory=SearchIntentAnalysis)
    keywords: list[KeywordRecord] = Field(default_factory=list)
    competitors: list[CompetitorRecord] = Field(default_factory=list)
    outline: BlogOutline = Field(default_factory=BlogOutline)
    seo_strategy: SEOStrategy = Field(default_factory=SEOStrategy)
    geo_strategy: GEOStrategy = Field(default_factory=GEOStrategy)
    aeo_strategy: AEOStrategy = Field(default_factory=AEOStrategy)
    writing_recommendations: WritingRecommendations = Field(default_factory=WritingRecommendations)
    wordpress_readiness: WordPressReadiness = Field(default_factory=WordPressReadiness)
    sources: list[SourceEvidence] = Field(default_factory=list)


class ContentCalendarEntry(BaseModel):
    """Publishing schedule row for Sheet 8 (Content Calendar)."""

    blog_id: str
    recommended_title: str
    category: str
    suggested_publication_date: str
    priority: str
    publishing_sequence: int
    wordpress_type: str = "WordPress Post"
    status: str = "Planned (Awaiting Human Approval)"
    notes: str = ""


class ValidationIssue(BaseModel):
    """Single validation rule check before Excel export."""

    rule_name: str
    passed: bool
    severity: str = "error"  # error | warning | info
    details: str = ""


class ValidationReport(BaseModel):
    """Aggregate pre-export validation report."""

    is_valid: bool
    blog_count: int
    unique_topics: int
    issues: list[ValidationIssue] = Field(default_factory=list)
    checked_at: str = Field(default_factory=utc_now_iso)


class ResearchSession(BaseModel):
    """Persistent research session holding config, state, sources, and 20 blog records."""

    session_id: str
    name: str
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)
    status: str = "Initialized"  # Initialized | Running | Paused | Completed | Cancelled | Failed
    current_stage: str = "Pending"
    progress_percent: int = 0
    config: ResearchConfig = Field(default_factory=ResearchConfig)
    source_health: list[SourceHealthRecord] = Field(default_factory=list)
    blogs: list[BlogResearchRecord] = Field(default_factory=list)
    calendar: list[ContentCalendarEntry] = Field(default_factory=list)
    export_paths: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
