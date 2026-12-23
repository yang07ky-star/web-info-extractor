"""Fetch a page and extract its title and links."""

from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup


@dataclass
class PageInfo:
    title: str
    links: list[str]

    @property
    def count(self) -> int:
        return len(self.links)


def _resolve(base_url: str, href: str) -> str | None:
    """Reject empty anchors and malformed addresses before they become links."""
    href = href.strip()
    if not href or href.startswith("#") or any(c.isspace() for c in href):
        return None
    try:
        raw = urlsplit(href)
        if (raw.scheme or href.startswith("//")) and not raw.hostname:
            return None
        url = urljoin(base_url, href)
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            return None
        # Reading .port also validates its syntax and range.
        _ = parts.port
    except ValueError:
        return None
    return url


def parse_html(html: str | bytes, base_url: str) -> PageInfo:
    """Parse without making HTTP requests. Keep the first occurrence of each URL."""
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(strip=True) if soup.title else ""
    links = {}
    for anchor in soup.find_all("a", href=True):
        url = _resolve(base_url, anchor["href"])
        if url is not None:
            links[url] = None
    return PageInfo(title, list(links))


class FetchError(Exception):
    """A page could not be fetched."""


class WebInfoExtractor:
    def __init__(self, timeout: float = 10.0) -> None:
        self.timeout = timeout

    def extract(self, url: str) -> PageInfo:
        """Resolve relative links against the final URL after redirects."""
        if _resolve("", url) is None:
            raise FetchError("Expected an absolute HTTP or HTTPS URL.")
        try:
            response = requests.get(url.strip(), timeout=self.timeout)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise FetchError(f"Request failed: {exc}") from exc
        return parse_html(response.content, response.url)
