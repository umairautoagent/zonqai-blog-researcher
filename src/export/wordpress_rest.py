"""Optional WordPress REST API Draft-Only Transfer Module.

STRICT SAFEGUARD:
- Always sends status="draft" (never "publish", "future", or "pending").
- Requires explicit manual user approval before every transfer.
- Credentials (WordPress Application Password) live exclusively in OS Credential Manager.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass
from typing import Any

import httpx

from src.core.logging_utils import get_logger
from src.core.models import BlogResearchRecord
from src.export.wordpress_draft import build_wordpress_draft_payload
from src.sources.base import validate_url

logger = get_logger("export.wordpress_rest")


@dataclass
class WordPressDraftResult:
    success: bool
    blog_id: str
    wp_post_id: int | None = None
    edit_url: str = ""
    message: str = ""


class WordPressDraftClient:
    """Transfers approved blog outlines to WordPress strictly as DRAFTS via WP REST API v2."""

    def __init__(
        self,
        site_url: str,
        username: str,
        app_password: str,
        timeout_seconds: float = 20.0,
    ) -> None:
        self.site_url = site_url.strip().rstrip("/")
        self.username = username.strip()
        self._app_password = app_password.strip()
        self.timeout = timeout_seconds

    @property
    def is_configured(self) -> bool:
        return bool(validate_url(self.site_url) and self.username and self._app_password)

    def _auth_headers(self) -> dict[str, str]:
        token = base64.b64encode(f"{self.username}:{self._app_password}".encode("utf-8")).decode("ascii")
        return {
            "Authorization": f"Basic {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def build_rest_request_body(self, blog: BlogResearchRecord) -> tuple[str, dict[str, Any]]:
        """Construct the exact WP REST endpoint and draft-locked payload."""
        draft = build_wordpress_draft_payload(blog)
        post_type = "pages" if draft["post_type"] == "page" else "posts"
        endpoint = f"{self.site_url}/wp-json/wp/v2/{post_type}"
        body: dict[str, Any] = {
            "title": str(draft["title"]),
            "slug": str(draft["slug"]),
            "status": "draft",  # Hardcoded draft-only safeguard — never auto-publishes
            "content": str(draft["content_html_outline"]),
            "excerpt": blog.meta_description,
            "meta": {
                "_yoast_wpseo_focuskw": blog.wordpress_readiness.yoast_focus_keyphrase,
                "_yoast_wpseo_title": blog.wordpress_readiness.yoast_seo_title,
                "_yoast_wpseo_metadesc": blog.wordpress_readiness.yoast_meta_description,
                "rank_math_focus_keyword": blog.wordpress_readiness.rank_math_focus_keywords,
            },
        }
        return endpoint, body

    def test_connection(self) -> tuple[bool, str]:
        if not self.is_configured:
            return False, "Configure a valid WordPress Site URL, Username, and Application Password first."
        url = f"{self.site_url}/wp-json/wp/v2/users/me"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.get(url, headers=self._auth_headers())
                if resp.status_code == 200:
                    name = resp.json().get("name", self.username)
                    return True, f"Authenticated with WordPress as '{name}' (draft-only mode active)."
                return False, f"WordPress REST API returned HTTP {resp.status_code}."
        except Exception as exc:
            return False, f"Could not connect to WordPress: {exc}"

    def push_as_draft(self, blog: BlogResearchRecord) -> WordPressDraftResult:
        if not self.is_configured:
            return WordPressDraftResult(
                success=False,
                blog_id=blog.blog_id,
                message="WordPress REST credentials are not configured in Settings.",
            )

        endpoint, body = self.build_rest_request_body(blog)
        # Double-assert draft status right before sending
        assert body["status"] == "draft", "Refusing non-draft WordPress transfer."

        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(endpoint, headers=self._auth_headers(), json=body)
                if resp.status_code in (200, 201):
                    data = resp.json()
                    post_id = data.get("id")
                    edit_url = f"{self.site_url}/wp-admin/post.php?post={post_id}&action=edit" if post_id else ""
                    logger.info("Transferred %s to WordPress as DRAFT (id=%s)", blog.blog_id, post_id)
                    return WordPressDraftResult(
                        success=True,
                        blog_id=blog.blog_id,
                        wp_post_id=post_id,
                        edit_url=edit_url,
                        message=f"Created WordPress DRAFT #{post_id} (unpublished; awaiting manual review).",
                    )
                return WordPressDraftResult(
                    success=False,
                    blog_id=blog.blog_id,
                    message=f"WordPress rejected request (HTTP {resp.status_code}): {resp.text[:200]}",
                )
        except Exception as exc:
            return WordPressDraftResult(
                success=False,
                blog_id=blog.blog_id,
                message=f"Transfer error: {exc}",
            )
