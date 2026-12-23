"""Check parsing, the HTTP boundary and CLI behavior without network access."""

from unittest.mock import Mock

import pytest
import requests

from web_info_extractor import FetchError, WebInfoExtractor, parse_html
from web_info_extractor.cli import main

BASE = "https://example.com/guide/start"


@pytest.fixture(autouse=True)
def get(monkeypatch):
    # Prevent all real HTTP requests, including accidental calls during parsing.
    monkeypatch.delattr(requests.sessions.Session, "request")
    fake = Mock(spec=requests.get)
    monkeypatch.setattr(requests, "get", fake)
    return fake


def make_response(html, status=200, url=BASE):
    response = requests.Response()
    response.url = url
    response.status_code = status
    response._content = html.encode()
    return response


def test_assignment_example(get):
    html = """
    <title> Example Page </title>
    <a href="/docs">Documentation</a>
    <a href="https://example.com/about">About</a>
    <a href="/docs">Again</a>
    """
    info = parse_html(html, "https://example.com/")
    assert info.title == "Example Page"
    assert info.links == ["https://example.com/docs", "https://example.com/about"]
    assert info.count == 2
    get.assert_not_called()


def test_missing_title_and_resolution_order():
    html = """
    <a href=" ../z ">Z</a><a href="//cdn.example.net/a">CDN</a>
    <a href="/z">same</a><a href="https://example.com/z">also same</a>
    <a href="./a#part">part</a><a href="?q=1&amp;p=2">search</a>
    <a href="http://other.org:8080/">other</a>
    """
    info = parse_html(html, BASE)
    assert info.title == ""
    assert info.links == [
        "https://example.com/z",
        "https://cdn.example.net/a",
        "https://example.com/guide/a#part",
        BASE + "?q=1&p=2",
        "http://other.org:8080/",
    ]
    assert info.count == 5


@pytest.mark.parametrize(
    "html",
    [
        "",
        "<a>no href</a><a href=' '>empty</a><a href='#part'>anchor</a>",
        "<a href='mailto:a@b'>mail</a><a href='javascript:void(0)'>JS</a>",
        "<a href='ftp://host/file'>ftp</a><a href='tel:123'>phone</a>",
        "<a href='http:///missing'>no host</a><a href='//'>empty host</a>",
        "<a href='http://[bad'>broken</a><a href='https://host:65536'>port</a>",
        "<a href='https://bad host/'>space</a>",
    ],
)
def test_no_usable_links(html):
    info = parse_html(html, BASE)
    assert info.links == []
    assert info.count == 0


def test_redirect_timeout_and_unicode(get):
    get.return_value = make_response(
        '<meta charset="utf-8"><title>中文 &amp; HTML</title><a href="intro">go</a>',
        url="https://docs.example.org/new/",
    )
    info = WebInfoExtractor(timeout=2.5).extract(BASE)
    get.assert_called_once_with(BASE, timeout=2.5)
    assert info.title == "中文 & HTML"
    assert info.links == ["https://docs.example.org/new/intro"]


@pytest.mark.parametrize("url", ["ftp://file.org", "/local", "https://", ""])
def test_invalid_input_never_sends_request(url, get):
    with pytest.raises(FetchError, match="absolute HTTP"):
        WebInfoExtractor().extract(url)
    get.assert_not_called()


@pytest.mark.parametrize("error", [requests.Timeout, requests.ConnectionError])
def test_network_failure_keeps_reason(get, error):
    get.side_effect = error("unavailable")
    with pytest.raises(FetchError, match="unavailable") as caught:
        WebInfoExtractor().extract(BASE)
    assert caught.value.__cause__ is get.side_effect
    get.assert_called_once_with(BASE, timeout=10.0)


def test_http_error_before_parsing(get):
    get.return_value = make_response("<title>Error</title>", status=404)
    with pytest.raises(FetchError, match="404") as caught:
        WebInfoExtractor().extract(BASE)
    assert isinstance(caught.value.__cause__, requests.HTTPError)


@pytest.mark.parametrize(
    ("html", "expected"),
    [
        ("<p>Empty</p>", "Title: \nLinks: 0\n"),
        (
            "<title>T</title><a href='/a'>A</a><a href='/a'>again</a>",
            "Title: T\nLinks: 1\n- https://example.com/a\n",
        ),
    ],
)
def test_cli_output(monkeypatch, get, capsys, html, expected):
    get.return_value = make_response(html)
    monkeypatch.setattr("sys.argv", ["web-info-extractor", BASE])
    assert main() == 0
    assert capsys.readouterr() == (expected, "")


def test_cli_error(monkeypatch, get, capsys):
    get.return_value = make_response("unavailable", status=503)
    monkeypatch.setattr("sys.argv", ["web-info-extractor", BASE])
    assert main() == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert "Error: Request failed" in err
    assert "503" in err
