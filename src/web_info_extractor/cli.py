"""Command-line interface."""

import argparse
import sys

from .extractor import FetchError, WebInfoExtractor


def main() -> int:
    parser = argparse.ArgumentParser(description="List a page title and unique links.")
    parser.add_argument("url", help="HTTP or HTTPS page URL")
    args = parser.parse_args()
    try:
        page = WebInfoExtractor().extract(args.url)
    except FetchError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Title: {page.title}")
    print(f"Links: {page.count}")
    for url in page.links:
        print(f"- {url}")
    return 0
