import html
import re
from typing import Optional
from urllib.parse import urlparse

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_HTML_TAG_RE = re.compile(r"<\s*/?\s*(script|iframe|object|embed|form|svg|style|meta|link|base)[^>]*>", re.IGNORECASE)
_EVENT_HANDLER_RE = re.compile(r"\bon[a-z]{2,20}\s*=", re.IGNORECASE)


def sanitize_plain_text(value: object, max_len: int = 2000) -> str:
    """Strip control characters and dangerous HTML/script payloads from user text inputs."""
    if value is None:
        return ""
    text = _CONTROL_CHARS_RE.sub("", str(value)).strip()
    text = _HTML_TAG_RE.sub("", text)
    text = _EVENT_HANDLER_RE.sub("", text)
    return text[:max_len]


def escape_html_text(value: object, max_len: int = 2000) -> str:
    return html.escape(sanitize_plain_text(value, max_len=max_len), quote=True)


def sanitize_http_url(
    url: Optional[object],
    max_len: int = 500,
    allow_relative: bool = False,
) -> Optional[str]:
    """
    Validate and normalize user-supplied URLs to block javascript:, data:, vbscript:,
    and file: XSS vectors. Returns None for empty inputs or raises ValueError on unsafe schemes.
    """
    if url is None:
        return None
    raw = _CONTROL_CHARS_RE.sub("", str(url)).strip()
    if not raw:
        return None

    if allow_relative and raw.startswith("/") and not raw.startswith("//"):
        return raw[:max_len]

    parsed = urlparse(raw)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        raise ValueError("URLs must start with http:// or https://.")
    return raw[:max_len]


def validate_password_strength(password: str) -> Optional[str]:
    """Enforce strong password rules (8+ chars, upper, lower, digit)."""
    if len(password) < 8:
        return "Password must be at least 8 characters long."
    if len(password) > 128:
        return "Password must not exceed 128 characters."
    if not re.search(r"[A-Z]", password) or not re.search(r"[a-z]", password) or not re.search(r"[0-9]", password):
        return "Password must include uppercase, lowercase, and numeric characters."
    return None


def sanitize_csv_cell(val: object) -> object:
    """Neutralize Excel/CSV formula injection (=, +, -, @, tab, CR) on exported strings."""
    if val is None or isinstance(val, (int, float)):
        return val
    s = str(val)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{s}"
    return s


class SecurityHeadersMiddleware:
    """Attach hardened security response headers across every Django & Daphne response."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.setdefault("X-Content-Type-Options", "nosniff")
        response.setdefault("X-Frame-Options", "DENY")
        response.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.setdefault("Permissions-Policy", "camera=(), microphone=(self), geolocation=()")
        response.setdefault("Cross-Origin-Opener-Policy", "same-origin-allow-popups")
        response.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'self'",
        )
        return response
