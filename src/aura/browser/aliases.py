"""Deterministic site aliases and smart URL resolution for AURA browser automation."""

import re
from typing import Optional
from urllib.parse import quote_plus, urlparse

# Canonical site aliases mapping human-friendly service names to verified HTTPS URLs
SITE_ALIASES: dict[str, str] = {
    # AI & Chat
    "chatgpt": "https://chatgpt.com",
    "chat gpt": "https://chatgpt.com",
    "chat": "https://chatgpt.com",
    "openai": "https://chatgpt.com",
    "claude": "https://claude.ai",
    "gemini": "https://gemini.google.com",
    # Google Suite
    "gmail": "https://mail.google.com",
    "google mail": "https://mail.google.com",
    "mail": "https://mail.google.com",
    "drive": "https://drive.google.com",
    "google drive": "https://drive.google.com",
    "gdrive": "https://drive.google.com",
    "youtube": "https://www.youtube.com",
    "yt": "https://www.youtube.com",
    "google": "https://www.google.com",
    "search": "https://www.google.com",
    "google search": "https://www.google.com",
    "calendar": "https://calendar.google.com",
    "google calendar": "https://calendar.google.com",
    "docs": "https://docs.google.com",
    "google docs": "https://docs.google.com",
    "sheets": "https://sheets.google.com",
    "google sheets": "https://sheets.google.com",
    "slides": "https://slides.google.com",
    "google slides": "https://slides.google.com",
    "meet": "https://meet.google.com",
    "google meet": "https://meet.google.com",
    "photos": "https://photos.google.com",
    "google photos": "https://photos.google.com",
    "maps": "https://maps.google.com",
    "google maps": "https://maps.google.com",
    # Development & Productivity
    "github": "https://github.com",
    "gh": "https://github.com",
    "notion": "https://www.notion.so",
    "stackoverflow": "https://stackoverflow.com",
    "stack overflow": "https://stackoverflow.com",
    "linkedin": "https://www.linkedin.com",
    "twitter": "https://x.com",
    "x": "https://x.com",
    "reddit": "https://www.reddit.com",
    "wikipedia": "https://www.wikipedia.org",
    # Messaging & Media
    "whatsapp": "https://web.whatsapp.com",
    "web whatsapp": "https://web.whatsapp.com",
    "spotify": "https://open.spotify.com",
    "netflix": "https://www.netflix.com",
}


def resolve_browser_target(target: str) -> tuple[str, str]:
    """Resolve user input (alias, URL, domain, or search phrase) into a verified HTTPS URL and site name.

    Returns:
        (resolved_url, display_site_name)
    """
    if not target or not target.strip():
        return "https://www.google.com", "Google"

    raw = target.strip()
    clean_lower = raw.lower()

    # 1. Direct match in site aliases
    if clean_lower in SITE_ALIASES:
        url = SITE_ALIASES[clean_lower]
        site_name = clean_lower.capitalize()
        return url, site_name

    # 2. Hindi / conversational prefix stripping (e.g. "mein gmail kholo", "pe youtube chalao", "open chatgpt")
    prefix_patterns = [
        r"^(?:open|launch|go to|navigate to|kholo|chalao)\s+",
        r"\s+(?:kholo|chalao|khol do|open karo)$",
    ]
    stripped = clean_lower
    for pat in prefix_patterns:
        stripped = re.sub(pat, "", stripped).strip()

    if stripped in SITE_ALIASES:
        url = SITE_ALIASES[stripped]
        return url, stripped.capitalize()

    # 3. Explicit search command ("search for XYZ" / "search XYZ on google")
    search_match = re.match(r"^(?:search(?:\s+for)?|google|dhoondo)\s+(.+)$", clean_lower)
    if search_match:
        query = search_match.group(1).strip()
        encoded = quote_plus(query)
        return f"https://www.google.com/search?q={encoded}", f"Search: {query}"

    # 4. Validated HTTP/HTTPS URL
    parsed = urlparse(raw)
    if parsed.scheme in ("http", "https") and parsed.netloc:
        site_name = parsed.netloc.replace("www.", "").split(".")[0].capitalize()
        return raw, site_name

    # 5. Domain-like input (e.g. "reddit.com", "news.ycombinator.com")
    if re.match(r"^[a-zA-Z0-9-]+\.[a-zA-Z]{2,}(/.*)?$", raw):
        url = f"https://{raw}"
        domain = raw.split("/")[0].replace("www.", "").split(".")[0].capitalize()
        return url, domain

    # 6. Fallback: Google search for general phrase
    encoded = quote_plus(raw)
    return f"https://www.google.com/search?q={encoded}", f"Search: {raw}"
