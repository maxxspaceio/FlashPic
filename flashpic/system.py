import ctypes
import threading
from ctypes import wintypes

from .theme import asset_path


class WindowsHotkey:
    MOD_CONTROL = 0x0002
    MOD_SHIFT = 0x0004
    WM_HOTKEY = 0x0312
    WM_QUIT = 0x0012
    HOTKEY_ID = 0xF1A5

    def __init__(self, callback):
        self.callback = callback
        self.thread = None
        self.thread_id = None
        self.registered = False
        self._stop_event = threading.Event()
        self._ready_event = threading.Event()
        self._lock = threading.Lock()

    def start(self):
        with self._lock:
            if self.registered:
                return True
            self._stop_event.clear()
            self._ready_event.clear()
            self.thread = threading.Thread(target=self._run, name="FlashPicHotkey", daemon=True)
            self.thread.start()
        self._ready_event.wait(timeout=2)
        return self.registered

    def _run(self):
        user32 = ctypes.windll.user32
        self.thread_id = threading.get_native_id()
        registered = user32.RegisterHotKey(
            None, self.HOTKEY_ID, self.MOD_CONTROL | self.MOD_SHIFT, ord("U")
        )
        self.registered = bool(registered)
        self._ready_event.set()
        if not self.registered:
            return
        message = wintypes.MSG()
        try:
            while not self._stop_event.is_set() and user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
                if message.message == self.WM_HOTKEY:
                    self.callback()
        finally:
            user32.UnregisterHotKey(None, self.HOTKEY_ID)
            self.registered = False

    def stop(self):
        self._stop_event.set()
        with self._lock:
            thread_id = self.thread_id
            thread = self.thread
        if thread_id:
            ctypes.windll.user32.PostThreadMessageW(thread_id, self.WM_QUIT, 0, 0)
        if thread and thread.is_alive():
            thread.join(timeout=0.5)
        self.thread = None
        self.thread_id = None


class TrayManager:
    def __init__(self, dispatcher, on_show, on_upload, on_preferences, on_quit):
        self.dispatcher = dispatcher
        self.icon = None
        self.thread = None
        self._stopping = False
        self._callbacks = {
            "show": on_show,
            "upload": on_upload,
            "preferences": on_preferences,
            "quit": on_quit,
        }

    def _schedule(self, name):
        self.dispatcher.post(self._callbacks[name])

    def start(self):
        if self.icon is not None or self.thread is not None:
            return
        self._stopping = False
        # pystray import and icon creation are slow, so keep them off the UI thread.
        self.thread = threading.Thread(target=self._run, name="FlashPicTray", daemon=True)
        self.thread.start()

    def _run(self):
        try:
            import pystray
            from PIL import Image

            image = Image.open(asset_path("logo.png"))
            menu = pystray.Menu(
                pystray.MenuItem("打开 FlashPic", lambda _icon, _item: self._schedule("show"), default=True),
                pystray.MenuItem("选择图片上传", lambda _icon, _item: self._schedule("upload")),
                pystray.MenuItem("偏好设置", lambda _icon, _item: self._schedule("preferences")),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("退出", lambda _icon, _item: self._schedule("quit")),
            )
            icon = pystray.Icon("FlashPic", image, "FlashPic · MaxxSpace", menu)
        except Exception:
            self.icon = None
            self.thread = None
            return
        if self._stopping:
            self.icon = None
            self.thread = None
            return
        self.icon = icon
        icon.run()

    def stop(self):
        self._stopping = True
        if self.icon is not None:
            self.icon.stop()
            self.icon = None
        self.thread = None

    def stop(self):
        if self.icon is not None:
            self.icon.stop()
            self.icon = None
            self.thread = None
