from __future__ import annotations

from google_proxy.serp_scraper import SERPScraper
from tests.mocks import MockNode, MockPage


def test_extract_results_deduplicates_and_filters_links(monkeypatch) -> None:
    scraper = SERPScraper()
    monkeypatch.setattr(scraper, "_find_snippet_for_link", lambda link: "snippet")

    valid_a = MockNode(
        attrs={"href": "https://example.com/a"},
        children={"h3": [MockNode(text="Result A")]},
    )
    duplicate_a = MockNode(
        attrs={"href": "https://example.com/a"},
        children={"h3": [MockNode(text="Duplicate A")]},
    )
    google_redirect = MockNode(
        attrs={"href": "https://www.google.com/url?abc=1"},
        children={"h3": [MockNode(text="Filtered")]},
    )
    valid_b = MockNode(
        attrs={"href": "https://example.com/b"},
        children={"h3": [MockNode(text="Result B")]},
    )

    page = MockPage({"a:has(h3)": [valid_a, duplicate_a, google_redirect, valid_b]})

    results = scraper.extract_results(page, max_results=10, seen_urls=set())

    assert [result.url for result in results] == ["https://example.com/a", "https://example.com/b"]
    assert [result.position for result in results] == [1, 2]


def test_extract_ai_overview_summary_and_sources() -> None:
    scraper = SERPScraper()

    source1 = MockNode(text="Source 1", attrs={"href": "https://source.one"})
    source_dup = MockNode(text="Source 1 dup", attrs={"href": "https://source.one"})
    source2 = MockNode(text="", attrs={"href": "https://source.two"})
    container = MockNode(
        text="AI Overview\nA concise explanation of the topic.\nSource 1",
        children={
            "div[data-attrid='wa:/description'] span": [MockNode(text="A concise explanation of the topic.")],
            "div[data-attrid='kc:/common/topic_overview'] a[href]": [source1, source_dup, source2],
        },
    )
    page = MockPage({"div:has(h1:has-text('AI Overview'))": [container]})

    overview = scraper.extract_ai_overview(page)

    assert overview is not None
    assert overview.summary == "A concise explanation of the topic."
    assert [src.url for src in overview.sources] == ["https://source.one", "https://source.two"]
    assert [src.title for src in overview.sources] == ["Source 1", "https://source.two"]
