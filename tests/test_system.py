from types import SimpleNamespace

from flashpic import system


def test_hotkey_start_returns_false_when_registration_fails(monkeypatch):
    class FakeUser32:
        def RegisterHotKey(self, *_args):
            return 0

    monkeypatch.setattr(system.ctypes, "windll", SimpleNamespace(user32=FakeUser32()))
    hotkey = system.WindowsHotkey(lambda: None)

    assert hotkey.start() is False
    assert hotkey.registered is False
