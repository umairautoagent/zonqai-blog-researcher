"""Shared HTTP client with robots.txt compliance, rate limiting, retries, and URL validation."""

from __future__ import annotations

import time
import urllib.parse
import urllib.robotparser
from dataclasses import dataclass, field
from typing import Any

import httpx
import tldextract

from src.core.logging_utils import get_logger
from src.core.models import today_iso

logger = get_logger("sources.base")

USER_AGENT = "ZonqAIBlogResearcher/1.0 (+https://zonqai.local/research-bot; compliant-research)"

CAPTCHA_MARKERS = (
    "captcha",
    "verify you are human",
    "are you a robot",
    "cf-turnstile",
    "g-recaptcha",
    "hcaptcha",
    "unusual traffic from your computer network",
    "access denied | cloudflare",
)


@dataclass
class CollectedItem:
    """Raw evidence item retrieved from a real external research source."""

    title: str
    url: str
    snippet: str = ""
    source_name: str = ""
    source_type: str = "Web Article"
    published_at: str = "Not Available"
    access_date: str = field(default_factory=today_iso)
    domain: str = ""
    score_signal: float = 0.0
    extra: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.domain and self.url:
            self.domain = extract_domain(self.url)


def validate_url(url: str) -> bool:
    """Return True if URL is a valid http(s) URL with a non-empty network location."""
    if not url or not isinstance(url, str):
        return False
    try:
        parsed = urllib.parse.urlparse(url.strip())
        return parsed.scheme in ("http", "https") and bool(parsed.netloc) and "." in parsed.netloc
    except Exception:
        return False


def extract_domain(url: str) -> str:
    """Extract clean registered domain (e.g., techcrunch.com)."""
    if not url:
        return ""
    try:
        ext = tldextract.extract(url)
        if ext.domain and ext.suffix:
            return f"{ext.domain}.{ext.suffix}".lower()
        return urllib.parse.urlparse(url).netloc.lower()
    except Exception:
        return ""


def is_captcha_or_challenge(html_text: str) -> bool:
    """Detect CAPTCHA or bot-verification gates so we stop politely without bypassing."""
    if not html_text:
        return False
    sample = html_text[:12000].lower()
    return any(marker in sample for marker in CAPTCHA_MARKERS)


class RobotsCache:
    """Caches robots.txt rules per origin and enforces polite access checks."""

    def __init__(self, client: httpx.Client, enabled: bool = True) -> None:
        self._client = client
        self.enabled = enabled
        self._parsers: dict[str, urllib.robotparser.RobotFileParser | None] = {}

    def can_fetch(self, url: str, user_agent: str = USER_AGENT) -> bool:
        if not self.enabled:
            return True
        if not validate_url(url):
            return False
        parsed = urllib.parse.urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self._parsers:
            robots_url = f"{origin}/robots.txt"
            rp = urllib.robotparser.RobotFileParser()
            try:
                resp = self._client.get(robots_url, timeout=6.0)
                if resp.status_code == 200 and resp.text:
                    rp.parse(resp.text.splitlines())
                    self._parsers[origin] = rp
                else:
                    self._parsers[origin] = None
            except Exception:
                self._parsers[origin] = None

        parser = self._parsers[origin]
        if parser is None:
            return True
        try:
            return parser.can_fetch(user_agent, url)
        except Exception:
            return True


class CompliantHttpClient:
    """Rate-limited, retry-capable, robots.txt-respecting HTTP client."""

    def __init__(
        self,
        respect_robots_txt: bool = True,
        delay_seconds: float = 0.5,
        timeout_seconds: float = 12.0,
        max_retries: int = 2,
    ) -> None:
        self.delay_seconds = max(0.0, delay_seconds)
        self.timeout_seconds = timeout_seconds
        self.max_retries = max(0, max_retries)
        self._last_request_by_host: dict[str, float] = {}
        self.client = httpx.Client(
            headers={
                "User-Agent": USER_AGENT,
                "Accept-Language": "en-US,en;q=0.9",
            },
            timeout=timeout_seconds,
            follow_redirects=True,
        )
        self.robots = RobotsCache(self.client, enabled=respect_robots_txt)

    def close(self) -> None:
        self.client.close()

    def _throttle(self, url: str) -> None:
        host = urllib.parse.urlparse(url).netloc.lower()
        now = time.monotonic()
        last = self._last_request_by_host.get(host, 0.0)
        wait = self.delay_seconds - (now - last)
        if wait > 0:
            time.sleep(min(wait, 2.0))
        self._last_request_by_host[host] = time.monotonic()

    def get(
        self,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        check_robots: bool = False,
    ) -> tuple[httpx.Response | None, str]:
        """Fetch URL politely. Returns (response, error_reason)."""
        if not validate_url(url):
            return None, "Invalid URL"
        if check_robots and not self.robots.can_fetch(url):
            return None, "Blocked by robots.txt"

        last_err = ""
        for attempt in range(self.max_retries + 1):
            self._throttle(url)
            try:
                resp = self.client.get(url, params=params, headers=headers)
                if resp.status_code == 200:
                    if "text/html" in resp.headers.get("content-type", "").lower():
                        if is_captcha_or_challenge(resp.text):
                            return None, "CAPTCHA or bot verification gate detected (not bypassed)"
                    return resp, ""
                if resp.status_code in (401, 403):
                    return None, f"Access restricted (HTTP {resp.status_code})"
                if resp.status_code == 429:
                    last_err = "Rate limited (HTTP 429)"
                    if attempt < self.max_retries:
                        time.sleep(1.5 * (attempt + 1))
                        continue
                    return None, last_err
                last_err = f"HTTP {resp.status_code}"
            except httpx.TimeoutException:
                last_err = "Request timed out"
            except Exception as exc:
                last_err = str(exc)

            if attempt < self.max_retries:
                time.sleep(0.8 * (attempt + 1))

        return None, last_err or "Request failed"
