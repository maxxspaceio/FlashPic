from pathlib import Path
from types import SimpleNamespace

from PIL import Image

import build_portable
from flashpic import __version__
from flashpic import app as app_module
from flashpic.app import FlashPicApp
from flashpic.components import NavLink, enable_window_drag
from flashpic.pages.preferences import PreferencesWindow


def test_version_is_shared_with_portable_build():
    assert __version__ == "0.0.1"
    assert build_portable.VERSION == __version__
    assert build_portable.ZIP_PATH.name == "FlashPic_v0.0.1-portable.zip"


def test_paste_upload_removes_temp_image_when_upload_is_rejected(monkeypatch):
    app = FlashPicApp.__new__(FlashPicApp)
    app.settings = {"paste_upload": True}
    captured = {}

    def reject_upload(paths, cleanup=False):
        captured["path"] = paths[0]
        return False

    app.upload_files = reject_upload
    monkeypatch.setattr(app_module.ImageGrab, "grabclipboard", lambda: Image.new("RGB", (2, 2)))

    app.paste_upload()

    assert captured["path"]
    assert not Path(captured["path"]).exists()


def test_settings_save_failure_is_reported_without_raising():
    app = FlashPicApp.__new__(FlashPicApp)
    app.settings = {"provider": "bm.md", "global_hotkey": True}
    app.settings_store = SimpleNamespace(
        update=lambda _changes: (_ for _ in ()).throw(OSError("read-only directory"))
    )
    messages = []
    app.show_toast = lambda message, error=False: messages.append((message, error))

    assert app.save_settings({"provider": "freeimage.host"}) is False
    assert messages[0][1] is True
    assert "可写目录" in messages[0][0]


def test_preferences_window_stays_open_when_save_fails():
    window = PreferencesWindow.__new__(PreferencesWindow)
    window.provider_var = SimpleNamespace(get=lambda: "bm.md")
    window.format_var = SimpleNamespace(get=lambda: "markdown")
    window.auto_copy_var = SimpleNamespace(get=lambda: True)
    window.paste_var = SimpleNamespace(get=lambda: True)
    window.hotkey_var = SimpleNamespace(get=lambda: True)
    window.tray_var = SimpleNamespace(get=lambda: True)
    window.app = SimpleNamespace(save_settings=lambda _changes: False)
    destroyed = []
    window.destroy = lambda: destroyed.append(True)

    window._save()

    assert destroyed == []


def test_show_toast_replaces_previous_toast(monkeypatch):
    app = FlashPicApp.__new__(FlashPicApp)
    app.toast_job = None
    app.toast_widget = None
    app.root = SimpleNamespace(after_cancel=lambda _job: None, after=lambda _delay, _callback: 1)
    labels = []

    class FakeLabel:
        def __init__(self, *_args, **_kwargs):
            self.destroyed = False
            labels.append(self)

        def place(self, **_kwargs):
            pass

        def destroy(self):
            self.destroyed = True

    monkeypatch.setattr(app_module.ctk, "CTkLabel", FakeLabel)
    monkeypatch.setattr(app_module, "font", lambda *_args, **_kwargs: None)

    app.show_toast("first")
    app.show_toast("second")

    assert labels[0].destroyed is True
    assert labels[1].destroyed is False


def test_center_window_uses_minimum_size_and_screen_center():
    app = FlashPicApp.__new__(FlashPicApp)
    calls = []

    class FakeRoot:
        def update_idletasks(self):
            calls.append("update")

        def winfo_x(self):
            return 0

        def winfo_y(self):
            return 0

        def winfo_rootx(self):
            return 8

        def winfo_rooty(self):
            return 31

        def winfo_screenwidth(self):
            return 1920

        def winfo_screenheight(self):
            return 1080

        def geometry(self, value):
            calls.append(value)

    app.root = FakeRoot()

    app._center_window(980, 680)

    assert calls == ["update", "980x680+462+169"]


def test_center_window_keeps_window_on_small_screen():
    app = FlashPicApp.__new__(FlashPicApp)
    geometries = []
    app.root = SimpleNamespace(
        update_idletasks=lambda: None,
        winfo_x=lambda: 0,
        winfo_y=lambda: 0,
        winfo_rootx=lambda: 8,
        winfo_rooty=lambda: 31,
        winfo_screenwidth=lambda: 800,
        winfo_screenheight=lambda: 600,
        geometry=geometries.append,
    )

    app._center_window(980, 680)

    assert geometries == ["980x680+0+0"]


def test_window_drag_ignores_interactive_widgets_but_not_tk_root_command():
    app = FlashPicApp.__new__(FlashPicApp)
    nav_link = NavLink.__new__(NavLink)
    nav_link.master = None
    root_like = SimpleNamespace(
        command=lambda: None,
        bind=lambda _sequence: "",
        winfo_toplevel=lambda: root_like,
        master=None,
    )
    drop_zone = SimpleNamespace(bind=lambda _sequence: "choose_files", master=None)
    passive_label = SimpleNamespace(master=None)

    assert app._is_interactive_widget(nav_link) is True
    assert app._is_interactive_widget(root_like) is False
    assert app._is_interactive_widget(drop_zone) is True
    assert app._is_interactive_widget(passive_label) is False


def test_main_window_drag_posts_native_move_without_blocking(monkeypatch):
    app = FlashPicApp.__new__(FlashPicApp)
    app.root = SimpleNamespace(state=lambda: "normal")
    app._window_handle = lambda _window: 123
    calls = []
    fake_user32 = SimpleNamespace(
        ReleaseCapture=lambda: calls.append("release"),
        PostMessageW=lambda *args: calls.append(("post", args)) or True,
        SendMessageW=lambda *_args: (_ for _ in ()).throw(AssertionError("blocking drag")),
    )
    monkeypatch.setattr(app_module.ctypes.windll, "user32", fake_user32)
    event = SimpleNamespace(widget=SimpleNamespace(master=None), x_root=158, y_root=151)

    app.window_drag_start(event)

    assert calls == ["release", ("post", (123, 0x00A1, 2, 0))]
    assert app._drag_offset is None


def test_modal_window_drag_moves_by_client_offset(monkeypatch):
    app = FlashPicApp.__new__(FlashPicApp)
    app.root = object()
    geometries = []
    window = SimpleNamespace(
        state=lambda: "normal",
        winfo_x=lambda: 0,
        winfo_y=lambda: 0,
        winfo_rootx=lambda: 8,
        winfo_rooty=lambda: 31,
        geometry=geometries.append,
    )
    fake_user32 = SimpleNamespace(
        PostMessageW=lambda *_args: (_ for _ in ()).throw(AssertionError("modal native drag"))
    )
    monkeypatch.setattr(app_module.ctypes.windll, "user32", fake_user32)
    press = SimpleNamespace(widget=SimpleNamespace(master=None), x_root=158, y_root=151)

    app.window_drag_start(press, window=window)
    app.window_drag_move(SimpleNamespace(x_root=238, y_root=181), window=window)

    assert app._drag_offset == (150, 120)
    assert geometries == ["+80+30"]


def test_recursive_drag_binding_skips_root_to_avoid_double_toggle():
    calls = []

    class FakeWidget:
        def __init__(self, children=()):
            self.children = children
            self.bindings = []

        def winfo_children(self):
            return self.children

        def bind(self, sequence, callback, add=False):
            self.bindings.append((sequence, callback, add))

    child = FakeWidget()
    root = FakeWidget([child])
    app = SimpleNamespace(
        root=root,
        window_drag_start=lambda *_args, **_kwargs: calls.append("start"),
        window_drag_move=lambda *_args, **_kwargs: calls.append("move"),
        window_drag_toggle=lambda *_args, **_kwargs: calls.append("toggle"),
    )

    enable_window_drag(app, root, recursive=True)
    event = object()
    for _sequence, callback, _add in child.bindings:
        callback(event)

    assert root.bindings == []
    assert calls == ["start", "move", "toggle"]


def test_hotkey_registration_failure_is_reported(monkeypatch):
    app = FlashPicApp.__new__(FlashPicApp)
    app.settings = {"global_hotkey": True}
    app.hotkey = SimpleNamespace(start=lambda: False)
    messages = []
    app.show_toast = lambda message, error=False: messages.append((message, error))

    app._apply_hotkey_setting()

    assert messages
    assert messages[0][1] is True
    assert "快捷键" in messages[0][0]
