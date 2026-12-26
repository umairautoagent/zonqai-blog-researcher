"""Constants, enumerations, and preset registries for ZonqAI Blog Researcher."""

from __future__ import annotations

APP_NAME = "ZonqAI Blog Researcher"
APP_ORG = "ZonqAI"
APP_VERSION = "1.0.0"
KEYRING_SERVICE_NAME = "ZonqAI_Blog_Researcher"

PREDEFINED_NICHES: list[str] = [
    "Technology",
    "Artificial Intelligence",
    "Healthcare",
    "Human Resources",
    "Education",
    "Business",
    "Finance",
    "Digital Marketing",
    "Career Development",
    "Software",
    "Entrepreneurship",
    "Lifestyle",
    "Science",
    "Industry News",
]

CONTENT_TYPES: list[str] = [
    "Informational",
    "Commercial",
    "Transactional",
    "Educational",
    "News",
    "How-to",
]

RESEARCH_PERIODS: list[str] = [
    "Last 24 hours",
    "7 days",
    "30 days",
    "90 days",
    "12 months",
]

RESEARCH_PERIOD_DAYS: dict[str, int] = {
    "Last 24 hours": 1,
    "7 days": 7,
    "30 days": 30,
    "90 days": 90,
    "12 months": 365,
}

SEARCH_INTENTS: list[str] = [
    "Informational",
    "Commercial Investigation",
    "Transactional",
    "Navigational",
]

SEO_DIFFICULTY_PREFERENCES: list[str] = [
    "Any",
    "Low",
    "Low to Medium",
    "Medium",
    "Medium to High",
    "High",
]

PUBLISHING_FREQUENCIES: list[str] = [
    "Daily",
    "5 posts per week",
    "3 posts per week",
    "2 posts per week",
    "Weekly",
    "Bi-weekly",
]

RESEARCH_MODES: list[str] = [
    "both",       # Automatic discovery + manual seed topics/keywords
    "automatic",  # Fully automatic topic discovery
    "manual",     # Research user-supplied topics/keywords
]

TREND_CLASSIFICATIONS: list[str] = [
    "Breaking News",
    "Trending Topic",
    "Emerging Topic",
    "Evergreen Content",
    "Seasonal Topic",
    "Industry Update",
]

TREND_DIRECTIONS: list[str] = [
    "Increasing",
    "Stable",
    "Decreasing",
    "Unavailable",
]

PRIORITY_BANDS: list[tuple[float, str]] = [
    (80.0, "High Priority"),
    (60.0, "Good Opportunity"),
    (40.0, "Moderate Opportunity"),
    (0.0, "Low Priority"),
]

COUNTRIES: dict[str, dict[str, str]] = {
    "United States": {"gl": "US", "hl": "en-US", "ceid": "US:en"},
    "United Kingdom": {"gl": "GB", "hl": "en-GB", "ceid": "GB:en"},
    "Canada": {"gl": "CA", "hl": "en-CA", "ceid": "CA:en"},
    "Australia": {"gl": "AU", "hl": "en-AU", "ceid": "AU:en"},
    "Pakistan": {"gl": "PK", "hl": "en-PK", "ceid": "PK:en"},
    "India": {"gl": "IN", "hl": "en-IN", "ceid": "IN:en"},
    "United Arab Emirates": {"gl": "AE", "hl": "en-AE", "ceid": "AE:en"},
    "Germany": {"gl": "DE", "hl": "de-DE", "ceid": "DE:de"},
    "France": {"gl": "FR", "hl": "fr-FR", "ceid": "FR:fr"},
    "Singapore": {"gl": "SG", "hl": "en-SG", "ceid": "SG:en"},
    "Global": {"gl": "US", "hl": "en-US", "ceid": "US:en"},
}

LANGUAGES: dict[str, str] = {
    "English": "en",
    "Spanish": "es",
    "French": "fr",
    "German": "de",
    "Arabic": "ar",
    "Urdu": "ur",
    "Portuguese": "pt",
}

AI_PROVIDERS: dict[str, dict[str, object]] = {
    "gemini": {
        "label": "Google Gemini API",
        "models": [
            "gemini-2.5-flash",
            "gemini-2.5-pro",
            "gemini-2.0-flash",
        ],
        "key_name": "gemini_api_key",
    },
    "openai": {
        "label": "OpenAI API",
        "models": [
            "gpt-4o-mini",
            "gpt-4o",
            "gpt-4.1-mini",
        ],
        "key_name": "openai_api_key",
    },
    "openrouter": {
        "label": "OpenRouter API",
        "models": [
            "google/gemini-2.5-flash",
            "openai/gpt-4o-mini",
            "anthropic/claude-3.5-sonnet",
            "meta-llama/llama-3.3-70b-instruct",
        ],
        "key_name": "openrouter_api_key",
    },
    "ollama": {
        "label": "Local Ollama (Offline / Self-Hosted)",
        "models": [
            "llama3.2",
            "llama3.1",
            "qwen2.5:14b",
            "mistral",
            "gemma2",
        ],
        "key_name": "",
    },
    "none": {
        "label": "Non-AI Evidence Engine (No API Key Required)",
        "models": ["deterministic-evidence-v1"],
        "key_name": "",
    },
}

OPTIONAL_SEARCH_API_KEYS: dict[str, str] = {
    "serpapi_key": "SerpAPI Key (Optional - Live Google SERP / Trends / PAA)",
    "google_cse_api_key": "Google Custom Search API Key (Optional)",
    "google_cse_cx": "Google Custom Search Engine ID / CX (Optional)",
    "bing_search_api_key": "Bing Web Search API Key (Optional)",
    "youtube_api_key": "YouTube Data API Key (Optional)",
}

ALL_SOURCE_IDS: list[tuple[str, str]] = [
    ("google_news", "Google News RSS (Primary)"),
    ("google_autocomplete", "Google Autocomplete & Questions (Primary)"),
    ("google_trends", "Google Trends RSS & Interest (Primary)"),
    ("bing_news", "Bing News RSS (Secondary)"),
    ("bing_autocomplete", "Bing Autocomplete (Secondary)"),
    ("reddit", "Reddit Discussions & Questions (Secondary)"),
    ("wikipedia", "Wikipedia / Semantic Entities (Authoritative)"),
    ("youtube", "YouTube Search / Video Signals (Secondary)"),
    ("hackernews", "Hacker News Discussions (Tech / Industry)"),
    ("openalex", "OpenAlex / Scholarly Research (Academic)"),
    ("web_serp", "Web SERP & Competitor Page Analysis (Primary)"),
]

METRIC_UNAVAILABLE = "Unavailable (No Verified API Source)"
