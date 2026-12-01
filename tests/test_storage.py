import json
import threading
from concurrent.futures import ThreadPoolExecutor

from flashpic.storage import HistoryStore, SettingsStore


def test_history_loads_legacy_entries_with_defaults(tmp_path):
    path = tmp_path / "upload_history.json"
    path.write_text(
        json.dumps([{"time": "2026-01-02 03:04:05", "name": "old.png", "url": "https://tmp.bm.md/file/1"}]),
        encoding="utf-8",
    )

    history = HistoryStore(path).entries

    assert history == [
        {
            "time": "2026-01-02 03:04:05",
            "service": "bm.md",
            "name": "old.png",
            "size": "",
            "url": "https://tmp.bm.md/file/1",
            "thumb": None,
        }
    ]


def test_history_add_persists_newest_first_and_limits_size(tmp_path):
    path = tmp_path / "upload_history.json"
    store = HistoryStore(path, max_items=2)
    store.add({"name": "one.png", "url": "https://example.com/1"})
    store.add({"name": "two.png", "url": "https://example.com/2"})
    store.add({"name": "three.png", "url": "https://example.com/3"})

    reloaded = HistoryStore(path).entries

    assert [item["name"] for item in reloaded] == ["three.png", "two.png"]
    assert reloaded[0]["service"] == "bm.md"


def test_history_delete_removes_only_matching_url(tmp_path):
    path = tmp_path / "upload_history.json"
    store = HistoryStore(path)
    store.add({"name": "one.png", "url": "https://example.com/1"})
    store.add({"name": "two.png", "url": "https://example.com/2"})

    store.delete("https://example.com/1")

    assert [item["url"] for item in HistoryStore(path).entries] == ["https://example.com/2"]


def test_history_update_thumb_replaces_only_matching_url(tmp_path):
    path = tmp_path / "upload_history.json"
    store = HistoryStore(path)
    store.add({"name": "one.png", "url": "https://example.com/1"})
    store.add({"name": "two.png", "url": "https://example.com/2"})

    assert store.update_thumb("https://example.com/2", "abc") is True
    assert store.update_thumb("https://example.com/missing", "abc") is False

    reloaded = HistoryStore(path).entries
    assert [entry["thumb"] for entry in reloaded] == ["abc", None]


def test_history_ignores_corrupt_file_and_can_recover(tmp_path):
    path = tmp_path / "upload_history.json"
    path.write_text("{broken", encoding="utf-8")
    store = HistoryStore(path)

    assert store.entries == []
    store.add({"name": "recovered.png", "url": "https://example.com/ok"})
    assert HistoryStore(path).entries[0]["name"] == "recovered.png"


def test_settings_merge_defaults_and_round_trip(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"provider": "freeimage.host", "auto_copy": False}), encoding="utf-8")
    store = SettingsStore(path)

    settings = store.load()

    assert settings["provider"] == "freeimage.host"
    assert settings["auto_copy"] is False
    assert settings["copy_format"] == "markdown"
    assert settings["close_to_tray"] is True
    assert settings["global_hotkey"] is True
    store.update({"provider": "bm.md", "copy_format": "url"})
    assert SettingsStore(path).load()["provider"] == "bm.md"
    assert SettingsStore(path).load()["copy_format"] == "url"


def test_settings_ignore_invalid_values(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(
        json.dumps({"provider": "unknown", "copy_format": "pdf", "auto_copy": "yes"}),
        encoding="utf-8",
    )

    settings = SettingsStore(path).load()

    assert settings["provider"] == "bm.md"
    assert settings["copy_format"] == "markdown"
    assert settings["auto_copy"] is True


def test_concurrent_history_instances_preserve_both_entries(tmp_path):
    path = tmp_path / "upload_history.json"
    stores = [HistoryStore(path), HistoryStore(path)]
    barrier = threading.Barrier(2)

    def add(store, name, url):
        barrier.wait()
        store.add({"name": name, "url": url})

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(
            pool.map(
                lambda args: add(*args),
                [(stores[0], "one.png", "https://example.com/1"), (stores[1], "two.png", "https://example.com/2")],
            )
        )

    assert {entry["url"] for entry in HistoryStore(path).entries} == {
        "https://example.com/1",
        "https://example.com/2",
    }
