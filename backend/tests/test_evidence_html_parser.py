import pytest

from app.pipeline_api import EvidenceUrlCreate, _EvidenceHTML


def test_html_parser_excludes_nested_navigation_and_script_content():
    parser = _EvidenceHTML()
    parser.feed(
        "<html><head><title>Useful page</title></head><body>"
        "<main><p>Visible factual content belongs in the evidence index.</p>"
        "<nav><div><footer>Nested navigation noise must stay hidden.</footer></div></nav>"
        "<script><div>Script payload must stay hidden.</div></script>"
        "<p>More visible content for the evidence index.</p></main>"
        "</body></html>"
    )

    extracted = " ".join(parser.text_parts)
    assert "Visible factual content" in extracted
    assert "More visible content" in extracted
    assert "Nested navigation noise" not in extracted
    assert "Script payload" not in extracted
    assert "Useful page" in " ".join(parser.title_parts)


def test_html_parser_does_not_leak_text_after_nested_ignored_elements():
    parser = _EvidenceHTML()
    parser.feed(
        "<body><nav><div><footer>hidden</footer></div></nav>"
        "<p>Visible paragraph after ignored elements.</p></body>"
    )

    assert "Visible paragraph after ignored elements." in " ".join(parser.text_parts)
    assert "hidden" not in " ".join(parser.text_parts)


def test_url_ingestion_accepts_standard_https_port():
    payload = EvidenceUrlCreate(source_url="https://example.org/article")
    assert payload.source_url == "https://example.org/article"


@pytest.mark.parametrize(
    "url",
    [
        "https://example.org:8443/article",
        "https://example.org:444/article",
        "http://example.org/article",
        "https://user:password@example.org/article",
    ],
)
def test_url_ingestion_rejects_nonstandard_or_unsafe_urls(url):
    with pytest.raises(ValueError):
        EvidenceUrlCreate(source_url=url)
