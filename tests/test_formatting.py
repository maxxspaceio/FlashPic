import pytest

from flashpic.formatting import format_links


@pytest.mark.parametrize(
    ("fmt", "expected"),
    [
        ("url", "https://example.com/a.png\nhttps://example.com/b.png"),
        ("markdown", "![](https://example.com/a.png)\n![](https://example.com/b.png)"),
        ("html", '<img src="https://example.com/a.png" alt="">\n<img src="https://example.com/b.png" alt="">'),
        ("bbcode", "[img]https://example.com/a.png[/img]\n[img]https://example.com/b.png[/img]"),
    ],
)
def test_format_links_returns_one_item_per_line(fmt, expected):
    entries = [
        {"url": "https://example.com/a.png"},
        {"url": "https://example.com/b.png"},
    ]

    assert format_links(entries, fmt) == expected


def test_format_links_escapes_html_attributes():
    entry = {"url": 'https://example.com/a.png?x=1&y="2"'}

    assert format_links([entry], "html") == '<img src="https://example.com/a.png?x=1&amp;y=&quot;2&quot;" alt="">'


def test_format_links_skips_entries_without_urls():
    assert format_links([{"name": "missing.png"}, {"url": ""}], "markdown") == ""


def test_format_links_rejects_unknown_format():
    import pytest

    with pytest.raises(ValueError, match="不支持的复制格式"):
        format_links([{"url": "https://example.com/a.png"}], "pdf")
