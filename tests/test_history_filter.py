from flashpic.pages.history import filter_history


def test_filter_history_matches_name_url_and_service_case_insensitively():
    entries = [
        {"name": "Screen Shot.PNG", "url": "https://tmp.bm.md/file/1", "service": "bm.md"},
        {"name": "photo.jpg", "url": "https://i.example.com/2", "service": "freeimage.host"},
    ]

    assert filter_history(entries, "screen", "all") == [entries[0]]
    assert filter_history(entries, "EXAMPLE.COM/2", "all") == [entries[1]]
    assert filter_history(entries, "", "freeimage.host") == [entries[1]]
    assert filter_history(entries, "photo", "bm.md") == []
