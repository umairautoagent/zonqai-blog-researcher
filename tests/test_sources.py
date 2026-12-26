"""Tests for compliant HTTP helpers, CAPTCHA detection, URL validation, and HTML parsing."""

from __future__ import annotations

from src.sources.base import extract_domain, is_captcha_or_challenge, validate_url
from src.sources.web_extractor import _parse_html_document


def test_url_validation_and_domain_extraction() -> None:
    assert validate_url("https://example.com/blog/ai-seo")
    assert validate_url("http://sub.domain.co.uk/article")
    assert not validate_url("not-a-url")
    assert not validate_url("ftp://example.com/file")
    assert not validate_url("")
    assert extract_domain("https://www.techcrunch.com/2026/ai-agents") == "techcrunch.com"


def test_captcha_detection_flags_challenge_pages() -> None:
    assert is_captcha_or_challenge("<html><body>Please verify you are human with Cloudflare Turnstile</body></html>")
    assert is_captcha_or_challenge("<div class='g-recaptcha'></div>")
    assert not is_captcha_or_challenge("<html><body><h1>Clean Technical Blog Article</h1><p>Content</p></body></html>")


def test_html_extractor_parses_headings_dates_and_metrics() -> None:
    sample_html = """
    <html>
      <head>
        <title>AI Agents Guide 2026 | ExampleTech</title>
        <meta name="description" content="Complete guide to enterprise AI agent workflows." />
        <meta property="article:modified_time" content="2026-11-15T10:00:00Z" />
      </head>
      <body>
        <article>
          <h1>AI Agents Guide 2026</h1>
          <h2>What Are AI Agents?</h2>
          <p>Over 64% of surveyed engineering teams piloted automated workflows in 2026.</p>
          <h2>How to Implement AI Agents</h2>
          <h3>Step 1: Define Scope</h3>
          <ul><li>Item 1</li><li>Item 2</li><li>Item 3</li><li>Item 4</li><li>Item 5</li></ul>
          <h2>Frequently Asked Questions</h2>
          <p>Direct answers to common deployment questions.</p>
        </article>
      </body>
    </html>
    """
    info = _parse_html_document("https://exampletech.com/ai-agents-guide", sample_html)
    assert info.access_status == "Accessible"
    assert info.domain == "exampletech.com"
    assert info.published_date == "2026-11-15"
    assert info.has_faq is True
    assert info.has_table_or_list is True
    assert info.has_stats_numbers is True
    assert len(info.headings) >= 4
    assert info.content_type == "How-to / Guide"
