"""Privacy and secret sanitization for specialist model prompts and context payloads."""

import re
from typing import Any, Optional

# Secret detection patterns (API keys, bearer tokens, passwords, private keys, credit cards)
SECRET_PATTERNS = [
    # Generic API Keys / Tokens (e.g., AIza..., sk-..., key-...)
    re.compile(r"(?i)(?:api[_-]?key|secret|token|password|auth|bearer)\s*[:=]\s*['\"]?([A-Za-z0-9_\-\.]{16,})['\"]?"),
    re.compile(r"AIza[0-9A-Za-z\-_]{35}"),
    re.compile(r"sk-[a-zA-Z0-9]{20,}"),
    # Bearer tokens
    re.compile(r"(?i)bearer\s+[A-Za-z0-9_\-\.]{20,}"),
    # Credit Card numbers (13 to 19 digits)
    re.compile(r"\b(?:\d[ -]*?){13,19}\b"),
    # Private Key blocks
    re.compile(r"-----BEGIN (?:RSA )?PRIVATE KEY-----[^-]+-----END (?:RSA )?PRIVATE KEY-----", re.DOTALL),
]


def redact_secrets(text: str) -> str:
    """Scan and redact sensitive tokens, credentials, and payment details from text."""
    if not text:
        return text

    sanitized = text
    for pattern in SECRET_PATTERNS:
        sanitized = pattern.sub("[REDACTED_SECRET]", sanitized)

    return sanitized


def sanitize_specialist_context(context: Optional[dict[str, Any]]) -> dict[str, Any]:
    """Sanitize and filter context dictionary to ensure only task-relevant, secret-free fields are sent."""
    if not context:
        return {}

    sanitized_ctx: dict[str, Any] = {}
    for key, value in context.items():
        # Strip internal secrets / auth keys directly
        lower_key = str(key).lower()
        if any(sec_term in lower_key for sec_term in ("secret", "password", "api_key", "token", "auth", "credential", "cookie", "session_id")):
            continue

        if isinstance(value, str):
            sanitized_ctx[key] = redact_secrets(value)
        elif isinstance(value, (int, float, bool)):
            sanitized_ctx[key] = value
        elif isinstance(value, list):
            sanitized_ctx[key] = [
                redact_secrets(v) if isinstance(v, str) else v
                for v in value
                if not (isinstance(v, str) and any(p.search(v) for p in SECRET_PATTERNS))
            ]
        elif isinstance(value, dict):
            sanitized_ctx[key] = sanitize_specialist_context(value)

    return sanitized_ctx


def prepare_sanitized_prompt(prompt: str, context: Optional[dict[str, Any]] = None) -> tuple[str, dict[str, Any]]:
    """Return sanitized prompt text and sanitized task context ready for specialist model transmission."""
    clean_prompt = redact_secrets(prompt)
    clean_context = sanitize_specialist_context(context)
    return clean_prompt, clean_context
