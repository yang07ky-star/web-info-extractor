"""Public API for the web page extractor."""

from .extractor import FetchError, PageInfo, WebInfoExtractor, parse_html

__all__ = ["FetchError", "PageInfo", "WebInfoExtractor", "parse_html"]
