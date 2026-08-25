"""Unit tests for site aliases and browser target resolution."""

import pytest
from aura.browser.aliases import resolve_browser_target, SITE_ALIASES


def test_site_aliases_deterministic_expansion() -> None:
    """Test standard service name expansions."""
    url, name = resolve_browser_target("chatgpt")
    assert url == "https://chatgpt.com"
    assert name == "Chatgpt"

    url, name = resolve_browser_target("gmail")
    assert url == "https://mail.google.com"
    assert name == "Gmail"

    url, name = resolve_browser_target("drive")
    assert url == "https://drive.google.com"
    assert name == "Drive"

    url, name = resolve_browser_target("youtube")
    assert url == "https://www.youtube.com"
    assert name == "Youtube"

    url, name = resolve_browser_target("google")
    assert url == "https://www.google.com"
    assert name == "Google"

    url, name = resolve_browser_target("github")
    assert url == "https://github.com"
    assert name == "Github"

    url, name = resolve_browser_target("whatsapp")
    assert url == "https://web.whatsapp.com"
    assert name == "Whatsapp"


def test_conversational_and_hindi_phrases() -> None:
    """Test conversational phrases like 'open chatgpt' or 'gmail kholo'."""
    url, name = resolve_browser_target("open chatgpt")
    assert url == "https://chatgpt.com"

    url, name = resolve_browser_target("gmail kholo")
    assert url == "https://mail.google.com"

    url, name = resolve_browser_target("drive open karo")
    assert url == "https://drive.google.com"


def test_search_queries() -> None:
    """Test search query formulation."""
    url, name = resolve_browser_target("search for quantum computing")
    assert "https://www.google.com/search?q=quantum+computing" in url
    assert "quantum computing" in name

    url, name = resolve_browser_target("google best python practices")
    assert "https://www.google.com/search?q=best+python+practices" in url


def test_explicit_urls_and_domains() -> None:
    """Test full URLs and domain strings."""
    url, name = resolve_browser_target("https://news.ycombinator.com")
    assert url == "https://news.ycombinator.com"

    url, name = resolve_browser_target("reddit.com/r/python")
    assert url == "https://reddit.com/r/python"
