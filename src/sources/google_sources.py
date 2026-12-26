"""Primary Google-ecosystem research connectors (News RSS, Autocomplete, Trends RSS, optional CSE/SerpAPI)."""

from __future__ import annotations

import json
import urllib.parse
from typing import Any

import feedparser

from src.core.constants import COUNTRIES, RESEARCH_PERIOD_DAYS
from src.core.logging_utils import get_logger
from src.sources.base import CollectedItem, CompliantHttpClient, validate_url

logger = get_logger("sources.google")


def _country_params(country: str) -> dict[str, str]:
    return COUNTRIES.get(country, COUNTRIES["United States"])


def _google_news_when_filter(period: str) -> str:
    days = RESEARCH_PERIOD_DAYS.get(period, 30)
    if days <= 1:
        return "when:1d"
    if days <= 7:
        return "when:7d"
    if days <= 30:
        return "when:30d"
    if days <= 90:
        return "when:90d"
    return "when:1y"


class GoogleNewsRSSSource:
    """Fetches real fresh headlines and publishers via Google News public RSS."""

    source_id = "google_news"
    source_name = "Google News RSS"

    def __init__(self, http: CompliantHttpClient) -> None:
        self.http = http

    def search(
        self,
        query: str,
        country: str = "United States",
        period: str = "30 days",
        limit: int = 20,
    ) -> tuple[list[CollectedItem], str]:
        cp = _country_params(country)
        when_clause = _google_news_when_filter(period)
        full_q = f"{query} {when_clause}".strip()
        url = "https://news.google.com/rss/search"
        params = {
            "q": full_q,
            "hl": cp["hl"],
            "gl": cp["gl"],
            "ceid": cp["ceid"],
        }
        resp, err = self.http.get(url, params=params, check_robots=False)
        if not resp:
            return [], err

        parsed = feedparser.parse(resp.text)
        items: list[CollectedItem] = []
        for entry in parsed.entries[:limit]:
            link = getattr(entry, "link", "")
            title = getattr(entry, "title", "").strip()
            if not title or not validate_url(link):
                continue
            source_obj = getattr(entry, "source", None)
            publisher = (
                getattr(source_obj, "title", "") if source_obj else ""
            ) or "Google News"
            published = getattr(entry, "published", "Not Available")
            # Strip trailing " - Publisher" from Google News titles for cleaner display
            clean_title = title.rsplit(" - ", 1)[0].strip() if " - " in title else title
            items.append(
                CollectedItem(
                    title=clean_title,
                    url=link,
                    snippet=getattr(entry, "summary", "")[:400],
                    source_name=f"Google News ({publisher})",
                    source_type="News",
                    published_at=published,
                    score_signal=1.0,
                    extra={"publisher": publisher, "raw_title": title},
                )
            )
        return items, ""


class GoogleAutocompleteSource:
    """Fetches real Google Search autocomplete suggestions & question queries."""

    source_id = "google_autocomplete"
    source_name = "Google Autocomplete"

    def __init__(self, http: CompliantHttpClient) -> None:
        self.http = http

    def suggest(
        self,
        query: str,
        country: str = "United States",
        ds: str = "",
    ) -> tuple[list[str], str]:
        cp = _country_params(country)
        url = "https://suggestqueries.google.com/complete/search"
        params: dict[str, Any] = {
            "client": "firefox",
            "hl": cp["hl"].split("-")[0],
            "gl": cp["gl"],
            "q": query,
        }
        if ds:
            params["ds"] = ds  # e.g., "yt" for YouTube autocomplete

        resp, err = self.http.get(url, params=params, check_robots=False)
        if not resp:
            return [], err
        try:
            payload = json.loads(resp.text)
            if isinstance(payload, list) and len(payload) >= 2 and isinstance(payload[1], list):
                return [str(s).strip() for s in payload[1] if str(s).strip()], ""
        except Exception as exc:
            return [], f"Parse error: {exc}"
        return [], ""

    def expand_topic_queries(
        self,
        seed: str,
        country: str = "United States",
    ) -> tuple[dict[str, list[str]], str]:
        """Expand a seed into general, long-tail, comparison, and question suggestions."""
        prefixes = {
            "general": [seed, f"{seed} guide", f"best {seed}", f"{seed} trends"],
            "questions": [f"how to {seed}", f"what is {seed}", f"why {seed}"],
            "comparisons": [f"{seed} vs", f"{seed} tools"],
        }
        results: dict[str, list[str]] = {"general": [], "questions": [], "comparisons": []}
        any_ok = False
        last_err = ""
        for bucket, queries in prefixes.items():
            seen: set[str] = set()
            for q in queries:
                suggestions, err = self.suggest(q, country=country)
                if suggestions:
                    any_ok = True
                    for s in suggestions:
                        low = s.lower()
                        if low not in seen:
                            seen.add(low)
                            results[bucket].append(s)
                elif err:
                    last_err = err
        return results, "" if any_ok else (last_err or "No suggestions returned")


class GoogleTrendsSource:
    """Fetches public Google Trends daily trending RSS and optional SerpAPI trend interest.

    Strictly refuses to fabricate Google Trends scores when unavailable.
    """

    source_id = "google_trends"
    source_name = "Google Trends"

    def __init__(self, http: CompliantHttpClient, serpapi_key: str = "") -> None:
        self.http = http
        self.serpapi_key = serpapi_key.strip()

    def fetch_trending_rss(self, country: str = "United States") -> tuple[list[CollectedItem], str]:
        cp = _country_params(country)
        url = "https://trends.google.com/trending/rss"
        resp, err = self.http.get(url, params={"geo": cp["gl"]}, check_robots=False)
        if not resp:
            return [], err

        parsed = feedparser.parse(resp.text)
        items: list[CollectedItem] = []
        for entry in parsed.entries[:25]:
            title = getattr(entry, "title", "").strip()
            link = getattr(entry, "link", "") or f"https://trends.google.com/trends/explore?q={urllib.parse.quote(title)}&geo={cp['gl']}"
            traffic = getattr(entry, "ht_approx_traffic", "")
            published = getattr(entry, "published", "Not Available")
            if title:
                items.append(
                    CollectedItem(
                        title=title,
                        url=link if validate_url(link) else "https://trends.google.com/trending",
                        snippet=f"Google Trends RSS item (Approx traffic: {traffic or 'Not disclosed'})",
                        source_name="Google Trends RSS",
                        source_type="Trends",
                        published_at=published,
                        score_signal=1.5,
                        extra={"approx_traffic": traffic},
                    )
                )
        return items, ""

    def query_serpapi_interest(
        self, keyword: str, country: str = "United States"
    ) -> tuple[dict[str, Any] | None, str]:
        """Query Google Trends via SerpAPI if the user configured a SerpAPI key."""
        if not self.serpapi_key:
            return None, "SerpAPI key not configured"
        cp = _country_params(country)
        resp, err = self.http.get(
            "https://serpapi.com/search.json",
            params={
                "engine": "google_trends",
                "q": keyword,
                "geo": cp["gl"],
                "data_type": "TIMESERIES",
                "api_key": self.serpapi_key,
            },
            check_robots=False,
        )
        if not resp:
            return None, err
        try:
            data = resp.json()
            timeline = data.get("interest_over_time", {}).get("timeline_data", [])
            values = []
            for pt in timeline:
                vals = pt.get("values", [])
                if vals and isinstance(vals[0].get("extracted_value"), (int, float)):
                    values.append(float(vals[0]["extracted_value"]))
            if len(values) >= 4:
                early = sum(values[: len(values) // 2]) / (len(values) // 2)
                late = sum(values[len(values) // 2 :]) / (len(values) - len(values) // 2)
                if late > early * 1.12:
                    direction = "Increasing"
                elif late < early * 0.88:
                    direction = "Decreasing"
                else:
                    direction = "Stable"
                return {
                    "direction": direction,
                    "latest_interest": values[-1],
                    "average_interest": round(sum(values) / len(values), 1),
                    "source": "Google Trends via SerpAPI",
                }, ""
            return None, "No timeseries returned"
        except Exception as exc:
            return None, f"SerpAPI trends parse error: {exc}"


class OptionalOfficialSERPSource:
    """Uses official Google Custom Search JSON API or SerpAPI when configured by the user."""

    source_id = "web_serp"
    source_name = "Official SERP API (Google CSE / SerpAPI)"

    def __init__(
        self,
        http: CompliantHttpClient,
        serpapi_key: str = "",
        google_cse_key: str = "",
        google_cse_cx: str = "",
    ) -> None:
        self.http = http
        self.serpapi_key = serpapi_key.strip()
        self.google_cse_key = google_cse_key.strip()
        self.google_cse_cx = google_cse_cx.strip()

    @property
    def is_configured(self) -> bool:
        return bool(self.serpapi_key or (self.google_cse_key and self.google_cse_cx))

    def search(
        self, query: str, country: str = "United States", num: int = 8
    ) -> tuple[list[CollectedItem], dict[str, list[str]], str]:
        """Returns (organic_results, {'paa': [...], 'related': [...]}, error)."""
        cp = _country_params(country)
        extras: dict[str, list[str]] = {"paa": [], "related": []}

        if self.serpapi_key:
            resp, err = self.http.get(
                "https://serpapi.com/search.json",
                params={
                    "engine": "google",
                    "q": query,
                    "gl": cp["gl"].lower(),
                    "hl": cp["hl"].split("-")[0],
                    "num": num,
                    "api_key": self.serpapi_key,
                },
                check_robots=False,
            )
            if not resp:
                return [], extras, err
            try:
                data = resp.json()
                items: list[CollectedItem] = []
                for res in data.get("organic_results", [])[:num]:
                    link = res.get("link", "")
                    if validate_url(link):
                        items.append(
                            CollectedItem(
                                title=res.get("title", "").strip(),
                                url=link,
                                snippet=res.get("snippet", ""),
                                source_name="Google SERP (SerpAPI)",
                                source_type="Competitor",
                                published_at=res.get("date", "Not Disclosed"),
                            )
                        )
                for q in data.get("related_questions", []):
                    if q.get("question"):
                        extras["paa"].append(str(q["question"]).strip())
                for rel in data.get("related_searches", []):
                    if rel.get("query"):
                        extras["related"].append(str(rel["query"]).strip())
                return items, extras, ""
            except Exception as exc:
                return [], extras, f"SerpAPI parse error: {exc}"

        if self.google_cse_key and self.google_cse_cx:
            resp, err = self.http.get(
                "https://www.googleapis.com/customsearch/v1",
                params={
                    "key": self.google_cse_key,
                    "cx": self.google_cse_cx,
                    "q": query,
                    "gl": cp["gl"].lower(),
                    "num": min(num, 10),
                },
                check_robots=False,
            )
            if not resp:
                return [], extras, err
            try:
                data = resp.json()
                items = []
                for res in data.get("items", [])[:num]:
                    link = res.get("link", "")
                    if validate_url(link):
                        items.append(
                            CollectedItem(
                                title=res.get("title", "").strip(),
                                url=link,
                                snippet=res.get("snippet", ""),
                                source_name="Google Custom Search API",
                                source_type="Competitor",
                                published_at="Not Disclosed",
                            )
                        )
                return items, extras, ""
            except Exception as exc:
                return [], extras, f"Google CSE parse error: {exc}"

        return [], extras, "No official Google SERP API key configured (using public RSS/API sources)"
