"""Secondary & authoritative research connectors: Bing, Reddit, Wikipedia, YouTube, HN, OpenAlex."""

from __future__ import annotations

import json
import urllib.parse

import feedparser

from src.core.constants import RESEARCH_PERIOD_DAYS
from src.core.logging_utils import get_logger
from src.sources.base import CollectedItem, CompliantHttpClient, validate_url

logger = get_logger("sources.secondary")


class BingNewsRSSSource:
    """Fetches real news & competitor articles via Bing News RSS."""

    source_id = "bing_news"
    source_name = "Bing News RSS"

    def __init__(self, http: CompliantHttpClient, bing_api_key: str = "") -> None:
        self.http = http
        self.bing_api_key = bing_api_key.strip()

    def search(self, query: str, limit: int = 15) -> tuple[list[CollectedItem], str]:
        if self.bing_api_key:
            resp, err = self.http.get(
                "https://api.bing.microsoft.com/v7.0/search",
                params={"q": query, "count": limit},
                headers={"Ocp-Apim-Subscription-Key": self.bing_api_key},
                check_robots=False,
            )
            if resp:
                try:
                    data = resp.json()
                    items: list[CollectedItem] = []
                    for page in data.get("webPages", {}).get("value", [])[:limit]:
                        url = page.get("url", "")
                        if validate_url(url):
                            items.append(
                                CollectedItem(
                                    title=page.get("name", "").strip(),
                                    url=url,
                                    snippet=page.get("snippet", ""),
                                    source_name="Bing Web Search API",
                                    source_type="Competitor",
                                    published_at=page.get("dateLastCrawled", "Not Disclosed"),
                                )
                            )
                    if items:
                        return items, ""
                except Exception:
                    pass

        resp, err = self.http.get(
            "https://www.bing.com/news/search",
            params={"q": query, "format": "rss"},
            check_robots=False,
        )
        if not resp:
            return [], err

        parsed = feedparser.parse(resp.text)
        items = []
        for entry in parsed.entries[:limit]:
            title = getattr(entry, "title", "").strip()
            link = getattr(entry, "link", "")
            # Extract target URL from Bing News redirect if present
            if "bing.com/news/apiclick" in link:
                qs = urllib.parse.parse_qs(urllib.parse.urlparse(link).query)
                if qs.get("url"):
                    link = qs["url"][0]
            if not title or not validate_url(link):
                continue
            items.append(
                CollectedItem(
                    title=title,
                    url=link,
                    snippet=getattr(entry, "summary", "")[:400],
                    source_name="Bing News RSS",
                    source_type="News",
                    published_at=getattr(entry, "published", "Not Available"),
                    score_signal=0.9,
                )
            )
        return items, ""


class BingAutocompleteSource:
    """Fetches real Bing search suggestions."""

    source_id = "bing_autocomplete"
    source_name = "Bing Autocomplete"

    def __init__(self, http: CompliantHttpClient) -> None:
        self.http = http

    def suggest(self, query: str) -> tuple[list[str], str]:
        resp, err = self.http.get(
            "https://api.bing.com/osjson.aspx",
            params={"query": query},
            check_robots=False,
        )
        if not resp:
            return [], err
        try:
            payload = json.loads(resp.text)
            if isinstance(payload, list) and len(payload) >= 2 and isinstance(payload[1], list):
                return [str(s).strip() for s in payload[1] if str(s).strip()], ""
        except Exception as exc:
            return [], f"Parse error: {exc}"
        return [], ""


class RedditSource:
    """Fetches real community discussions and user pain points via Reddit JSON."""

    source_id = "reddit"
    source_name = "Reddit Discussions"

    def __init__(self, http: CompliantHttpClient) -> None:
        self.http = http

    def search(
        self, query: str, period: str = "30 days", limit: int = 12
    ) -> tuple[list[CollectedItem], str]:
        days = RESEARCH_PERIOD_DAYS.get(period, 30)
        t_param = "day" if days <= 1 else "week" if days <= 7 else "month" if days <= 30 else "year"
        resp, err = self.http.get(
            "https://www.reddit.com/search.json",
            params={"q": query, "sort": "relevance", "t": t_param, "limit": limit},
            headers={"User-Agent": "desktop:zonqai.blog.researcher:v1.0 (by /u/zonqai_research)"},
            check_robots=False,
        )
        if not resp:
            return [], err
        try:
            data = resp.json()
            children = data.get("data", {}).get("children", [])
            items: list[CollectedItem] = []
            for child in children[:limit]:
                post = child.get("data", {})
                title = str(post.get("title", "")).strip()
                permalink = post.get("permalink", "")
                url = f"https://www.reddit.com{permalink}" if permalink else ""
                if not title or not validate_url(url):
                    continue
                sub = post.get("subreddit_name_prefixed", "Reddit")
                score = float(post.get("score", 0) or 0)
                num_comments = int(post.get("num_comments", 0) or 0)
                selftext = str(post.get("selftext", "")).strip()[:300]
                items.append(
                    CollectedItem(
                        title=title,
                        url=url,
                        snippet=selftext or f"Discussion in {sub} ({score:.0f} upvotes, {num_comments} comments)",
                        source_name=f"Reddit ({sub})",
                        source_type="Forum",
                        published_at="Recent Reddit Thread",
                        score_signal=min(2.0, 0.5 + (score / 200.0)),
                        extra={"upvotes": score, "comments": num_comments, "subreddit": sub},
                    )
                )
            return items, ""
        except Exception as exc:
            return [], f"Reddit parse error: {exc}"


class WikipediaSource:
    """Fetches authoritative entities, definitions, and related concepts via MediaWiki API."""

    source_id = "wikipedia"
    source_name = "Wikipedia / Semantic Entities"

    def __init__(self, http: CompliantHttpClient) -> None:
        self.http = http

    def search_entities(self, query: str, limit: int = 8) -> tuple[list[CollectedItem], str]:
        resp, err = self.http.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "list": "search",
                "srsearch": query,
                "srlimit": limit,
                "format": "json",
                "utf8": 1,
            },
            check_robots=False,
        )
        if not resp:
            return [], err
        try:
            data = resp.json()
            hits = data.get("query", {}).get("search", [])
            items: list[CollectedItem] = []
            for hit in hits[:limit]:
                title = hit.get("title", "").strip()
                if not title:
                    continue
                slug = urllib.parse.quote(title.replace(" ", "_"))
                url = f"https://en.wikipedia.org/wiki/{slug}"
                snippet = (
                    str(hit.get("snippet", ""))
                    .replace('<span class="searchmatch">', "")
                    .replace("</span>", "")
                )
                items.append(
                    CollectedItem(
                        title=title,
                        url=url,
                        snippet=snippet,
                        source_name="Wikipedia",
                        source_type="Authoritative Reference",
                        published_at=hit.get("timestamp", "Updated Continuously")[:10],
                        score_signal=0.8,
                    )
                )
            return items, ""
        except Exception as exc:
            return [], f"Wikipedia parse error: {exc}"


class HackerNewsSource:
    """Fetches real tech/business/industry discussions via official HN Algolia API."""

    source_id = "hackernews"
    source_name = "Hacker News (Algolia API)"

    def __init__(self, http: CompliantHttpClient) -> None:
        self.http = http

    def search(self, query: str, limit: int = 12) -> tuple[list[CollectedItem], str]:
        resp, err = self.http.get(
            "https://hn.algolia.com/api/v1/search",
            params={"query": query, "tags": "story", "hitsPerPage": limit},
            check_robots=False,
        )
        if not resp:
            return [], err
        try:
            data = resp.json()
            items: list[CollectedItem] = []
            for hit in data.get("hits", [])[:limit]:
                title = (hit.get("title") or "").strip()
                url = hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID', '')}"
                if not title or not validate_url(url):
                    continue
                pts = float(hit.get("points") or 0)
                comments = int(hit.get("num_comments") or 0)
                created = str(hit.get("created_at", "Not Available"))[:10]
                items.append(
                    CollectedItem(
                        title=title,
                        url=url,
                        snippet=f"Hacker News discussion: {pts:.0f} points, {comments} comments",
                        source_name="Hacker News",
                        source_type="Industry Community",
                        published_at=created,
                        score_signal=min(2.0, 0.6 + pts / 150.0),
                        extra={"points": pts, "comments": comments},
                    )
                )
            return items, ""
        except Exception as exc:
            return [], f"HN parse error: {exc}"


class OpenAlexSource:
    """Fetches authoritative peer-reviewed research publications via OpenAlex public API."""

    source_id = "openalex"
    source_name = "OpenAlex Scholarly Publications"

    def __init__(self, http: CompliantHttpClient) -> None:
        self.http = http

    def search(self, query: str, limit: int = 8) -> tuple[list[CollectedItem], str]:
        resp, err = self.http.get(
            "https://api.openalex.org/works",
            params={
                "search": query,
                "per-page": limit,
                "sort": "cited_by_count:desc",
            },
            check_robots=False,
        )
        if not resp:
            return [], err
        try:
            data = resp.json()
            items: list[CollectedItem] = []
            for work in data.get("results", [])[:limit]:
                title = (work.get("display_name") or "").strip()
                doi = work.get("doi") or ""
                landing = (work.get("primary_location") or {}).get("landing_page_url") or ""
                url = doi if validate_url(doi) else (landing if validate_url(landing) else work.get("id", ""))
                if not title or not validate_url(url):
                    continue
                cited = int(work.get("cited_by_count") or 0)
                pub_date = str(work.get("publication_date") or work.get("publication_year") or "Not Available")
                items.append(
                    CollectedItem(
                        title=title,
                        url=url,
                        snippet=f"Peer-reviewed scholarly work ({cited} citations, published {pub_date})",
                        source_name="OpenAlex Academic Research",
                        source_type="Academic Publication",
                        published_at=pub_date,
                        score_signal=1.1,
                        extra={"cited_by_count": cited},
                    )
                )
            return items, ""
        except Exception as exc:
            return [], f"OpenAlex parse error: {exc}"


class YouTubeSource:
    """Fetches YouTube video topics via official Data API v3 (if key set) or YouTube autocomplete."""

    source_id = "youtube"
    source_name = "YouTube Search / Suggestions"

    def __init__(self, http: CompliantHttpClient, youtube_api_key: str = "") -> None:
        self.http = http
        self.youtube_api_key = youtube_api_key.strip()

    def search(self, query: str, limit: int = 8) -> tuple[list[CollectedItem], list[str], str]:
        items: list[CollectedItem] = []
        suggestions: list[str] = []

        if self.youtube_api_key:
            resp, err = self.http.get(
                "https://www.googleapis.com/youtube/v3/search",
                params={
                    "part": "snippet",
                    "q": query,
                    "type": "video",
                    "maxResults": limit,
                    "key": self.youtube_api_key,
                },
                check_robots=False,
            )
            if resp:
                try:
                    data = resp.json()
                    for entry in data.get("items", []):
                        vid = entry.get("id", {}).get("videoId", "")
                        snip = entry.get("snippet", {})
                        title = snip.get("title", "").strip()
                        if vid and title:
                            items.append(
                                CollectedItem(
                                    title=title,
                                    url=f"https://www.youtube.com/watch?v={vid}",
                                    snippet=snip.get("description", "")[:300],
                                    source_name=f"YouTube ({snip.get('channelTitle', 'Channel')})",
                                    source_type="Video",
                                    published_at=str(snip.get("publishedAt", "Not Available"))[:10],
                                )
                            )
                except Exception:
                    pass

        # Public YouTube search suggestions (real viewer search intent)
        resp_s, err_s = self.http.get(
            "https://suggestqueries.google.com/complete/search",
            params={"client": "firefox", "ds": "yt", "q": query},
            check_robots=False,
        )
        if resp_s:
            try:
                payload = json.loads(resp_s.text)
                if isinstance(payload, list) and len(payload) >= 2 and isinstance(payload[1], list):
                    suggestions = [str(s).strip() for s in payload[1] if str(s).strip()]
            except Exception:
                pass

        if not items and not suggestions:
            return [], [], err_s or "YouTube signals unavailable"
        return items, suggestions, ""
