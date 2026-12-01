import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path


PROVIDERS = ("bm.md", "freeimage.host")
COPY_FORMATS = ("url", "markdown", "html", "bbcode")
DEFAULT_SETTINGS = {
    "provider": "bm.md",
    "copy_format": "markdown",
    "auto_copy": True,
    "paste_upload": True,
    "global_hotkey": True,
    "close_to_tray": True,
}


def app_dir():
    if getattr(__import__("sys"), "frozen", False):
        return Path(os.path.abspath(__import__("sys").executable)).parent
    return Path(__file__).resolve().parent.parent


def _read_json(path, fallback):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError):
        return fallback


@contextmanager
def _file_lock(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_name(path.name + ".lock")
    with open(lock_path, "a+b") as handle:
        handle.seek(0, os.SEEK_END)
        if handle.tell() == 0:
            handle.write(b"\0")
            handle.flush()
        handle.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            if os.name == "nt":
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle, fcntl.LOCK_UN)


def _write_json_unlocked(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _write_json(path, data):
    with _file_lock(path):
        _write_json_unlocked(path, data)


def _normalize_entry(entry):
    if not isinstance(entry, dict):
        return None
    url = entry.get("url")
    if not isinstance(url, str) or not url:
        return None
    service = entry.get("service", "bm.md")
    return {
        "time": entry.get("time", "") if isinstance(entry.get("time", ""), str) else "",
        "service": service if service in PROVIDERS else "bm.md",
        "name": entry.get("name", "") if isinstance(entry.get("name", ""), str) else "",
        "size": entry.get("size", "") if isinstance(entry.get("size", ""), str) else "",
        "url": url,
        "thumb": entry.get("thumb") if isinstance(entry.get("thumb"), str) else None,
    }


class HistoryStore:
    def __init__(self, path, max_items=200):
        self.path = Path(path)
        self.max_items = max_items
        self.entries = []
        self._reload()

    def _reload(self):
        self.entries = []
        data = _read_json(self.path, [])
        if isinstance(data, list):
            for raw in data:
                entry = _normalize_entry(raw)
                if entry:
                    self.entries.append(entry)
        del self.entries[self.max_items :]

    def save(self):
        with _file_lock(self.path):
            _write_json_unlocked(self.path, self.entries[: self.max_items])

    def add(self, entry):
        normalized = _normalize_entry(entry)
        if normalized is None:
            raise ValueError("历史记录缺少有效链接")
        with _file_lock(self.path):
            self._reload()
            self.entries.insert(0, normalized)
            del self.entries[self.max_items :]
            _write_json_unlocked(self.path, self.entries)

    def update_thumb(self, url, thumb):
        with _file_lock(self.path):
            self._reload()
            for entry in self.entries:
                if entry["url"] == url:
                    entry["thumb"] = thumb
                    break
            else:
                return False
            _write_json_unlocked(self.path, self.entries)
        return True

    def delete(self, url):
        with _file_lock(self.path):
            self._reload()
            self.entries = [entry for entry in self.entries if entry["url"] != url]
            _write_json_unlocked(self.path, self.entries)

    def clear(self):
        with _file_lock(self.path):
            self.entries.clear()
            _write_json_unlocked(self.path, self.entries)


class SettingsStore:
    def __init__(self, path):
        self.path = Path(path)

    def load(self):
        data = _read_json(self.path, {})
        if not isinstance(data, dict):
            data = {}
        merged = {**DEFAULT_SETTINGS, **data}
        if merged["provider"] not in PROVIDERS:
            merged["provider"] = DEFAULT_SETTINGS["provider"]
        if merged["copy_format"] not in COPY_FORMATS:
            merged["copy_format"] = DEFAULT_SETTINGS["copy_format"]
        for key in ("auto_copy", "paste_upload", "global_hotkey", "close_to_tray"):
            if not isinstance(merged[key], bool):
                merged[key] = DEFAULT_SETTINGS[key]
        return merged

    def update(self, changes):
        with _file_lock(self.path):
            settings = self.load()
            settings.update(changes)
            if settings["provider"] not in PROVIDERS:
                settings["provider"] = DEFAULT_SETTINGS["provider"]
            if settings["copy_format"] not in COPY_FORMATS:
                settings["copy_format"] = DEFAULT_SETTINGS["copy_format"]
            for key in ("auto_copy", "paste_upload", "global_hotkey", "close_to_tray"):
                if not isinstance(settings[key], bool):
                    settings[key] = DEFAULT_SETTINGS[key]
            _write_json_unlocked(self.path, settings)
            return settings
