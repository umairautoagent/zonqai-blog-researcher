"""Compliant competitor web page extractor using BeautifulSoup and optional Playwright."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from bs4 import BeautifulSoup

from src.core.logging_utils import get_logger
from src.sources.base import CompliantHttpClient, extract_domain, is_captcha_or_challenge, validate_url

logger = get_logger("sources.web_extractor")


@dataclass
class ExtractedPageInfo:
    url: str
    domain: str
    title: str = ""
    meta_description: str = ""
    h1: str = ""
    headings: list[str] = field(default_factory=list)
    word_count: int = 0
    published_date: str = "Not Disclosed"
    content_type: str = "Article"
    has_faq: bool = False
    has_table_or_list: bool = False
    has_stats_numbers: bool = False
    access_status: str = "Accessible"
    error_reason: str = ""


def _parse_html_document(url: str, html: str) -> ExtractedPageInfo:
    domain = extract_domain(url)
    soup = BeautifulSoup(html, "lxml")

    title_tag = soup.find("title")
    title = title_tag.get_text(" ", strip=True) if title_tag else ""

    meta_desc = ""
    meta_el = soup.find("meta", attrs={"name": re.compile(r"^description$", re.I)})
    if meta_el and meta_el.get("content"):
        meta_desc = str(meta_el["content"]).strip()

    # Extract publication or modified date from standard meta tags / JSON-LD / <time>
    pub_date = "Not Disclosed"
    for attr_name in (
        {"property": "article:modified_time"},
        {"property": "article:published_time"},
        {"name": "publish-date"},
        {"name": "date"},
    ):
        el = soup.find("meta", attrs=attr_name)
        if el and el.get("content"):
            pub_date = str(el["content"]).strip()[:10]
            break

    if pub_date == "Not Disclosed":
        for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
            try:
                raw = json.loads(script.string or "")
                candidates = raw if isinstance(raw, list) else [raw]
                for c in candidates:
                    if isinstance(c, dict):
                        d = c.get("dateModified") or c.get("datePublished")
                        if d:
                            pub_date = str(d)[:10]
                            break
                if pub_date != "Not Disclosed":
                    break
            except Exception:
                continue

    if pub_date == "Not Disclosed":
        time_el = soup.find("time")
        if time_el:
            pub_date = (time_el.get("datetime") or time_el.get_text(" ", strip=True))[:16] or "Not Disclosed"

    # Extract H1 and H2/H3 outline
    h1_el = soup.find("h1")
    h1 = h1_el.get_text(" ", strip=True) if h1_el else ""

    headings: list[str] = []
    for tag in soup.find_all(["h2", "h3"]):
        txt = tag.get_text(" ", strip=True)
        if txt and 3 <= len(txt) <= 160 and txt not in headings:
            headings.append(txt)
        if len(headings) >= 20:
            break

    # Strip non-content elements for clean word count
    for noise in soup(["script", "style", "noscript", "nav", "footer", "header", "aside"]):
        noise.decompose()

    main_container = soup.find("article") or soup.find("main") or soup.body
    text = main_container.get_text(" ", strip=True) if main_container else ""
    words = re.findall(r"\b\w+\b", text)
    word_count = len(words)

    lower_text = text.lower()
    has_faq = "frequently asked questions" in lower_text or any("faq" in h.lower() for h in headings)
    has_table_or_list = bool(main_container and (main_container.find("table") or len(main_container.find_all("li")) >= 5))
    has_stats = bool(re.search(r"\b\d+(?:\.\d+)?%", text))

    # Content type heuristic
    low_title = (title + " " + h1).lower()
    if any(k in low_title for k in ("how to", "step-by-step", "tutorial", "guide")):
        ctype = "How-to / Guide"
    elif any(k in low_title for k in ("vs", "comparison", "best ", "top ", "review")):
        ctype = "Comparison / Listicle"
    elif any(k in low_title for k in ("report", "study", "statistics", "research", "survey")):
        ctype = "Research / Data Report"
    elif "news" in url.lower() or word_count < 650:
        ctype = "News / Brief"
    else:
        ctype = "Informational Article"

    return ExtractedPageInfo(
        url=url,
        domain=domain,
        title=title or h1,
        meta_description=meta_desc,
        h1=h1,
        headings=headings,
        word_count=word_count,
        published_date=pub_date,
        content_type=ctype,
        has_faq=has_faq,
        has_table_or_list=has_table_or_list,
        has_stats_numbers=has_stats,
        access_status="Accessible",
    )


class CompliantWebExtractor:
    """Fetches and parses public competitor pages while obeying robots.txt and rate limits."""

    def __init__(self, http: CompliantHttpClient, use_playwright_fallback: bool = False) -> None:
        self.http = http
        self.use_playwright_fallback = use_playwright_fallback

    def inspect_url(self, url: str) -> ExtractedPageInfo:
        domain = extract_domain(url)
        if not validate_url(url):
            return ExtractedPageInfo(
                url=url,
                domain=domain,
                access_status="Unavailable",
                error_reason="Invalid URL",
            )

        # Skip redirect-only Google News wrapper URLs (analyze snippet instead)
        if "news.google.com/rss/articles" in url:
            return ExtractedPageInfo(
                url=url,
                domain=domain,
                access_status="Snippet Only",
                error_reason="Google News redirect wrapper",
            )

        resp, err = self.http.get(url, check_robots=True)
        if resp and resp.text:
            parsed = _parse_html_document(url, resp.text)
            if parsed.word_count >= 120 or not self.use_playwright_fallback:
                return parsed

        # Optional Playwright fallback for JS-rendered public pages (still respects robots.txt!)
        if self.use_playwright_fallback and self.http.robots.can_fetch(url):
            pw_info = self._try_playwright(url)
            if pw_info is not None:
                return pw_info

        status = "Blocked by robots.txt" if "robots.txt" in err else "Snippet Only"
        return ExtractedPageInfo(
            url=url,
            domain=domain,
            access_status=status,
            error_reason=err or "Could not extract page HTML",
        )

    def _try_playwright(self, url: str) -> ExtractedPageInfo | None:
        try:
            from playwright.sync_api import sync_playwright

            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                try:
                    page = browser.new_page()
                    page.goto(url, wait_until="domcontentloaded", timeout=12000)
                    html = page.content()
                finally:
                    browser.close()
            if is_captcha_or_challenge(html):
                return ExtractedPageInfo(
                    url=url,
                    domain=extract_domain(url),
                    access_status="Unavailable",
                    error_reason="CAPTCHA / anti-bot challenge detected",
                )
            return _parse_html_document(url, html)
        except Exception as exc:
            logger.debug("Playwright fallback skipped for %s: %s", url, exc)
            return None
