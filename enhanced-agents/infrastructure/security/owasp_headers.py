"""
owasp_headers.py — OWASP Security Response Headers Engine
=========================================================
Applies mandatory OWASP security headers to all HTTP API responses.
"""

from typing import Dict

OWASP_SECURITY_HEADERS: Dict[str, str] = {
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store, max-age=0",
    "Pragma": "no-cache",
    "X-XSS-Protection": "0",
}


def apply_owasp_security_headers(headers_dict: Dict[str, str]) -> Dict[str, str]:
    """Inject mandatory OWASP security headers into response headers dict."""
    updated = dict(headers_dict)
    updated.update(OWASP_SECURITY_HEADERS)
    return updated
