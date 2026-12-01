import ctypes
import datetime
import io
import os
import sys
import tempfile
import threading
import webbrowser
from ctypes import wintypes
from pathlib import Path

import customtkinter as ctk
from PIL import Image, ImageGrab, ImageTk
from tkinter import filedialog, messagebox
from tkinterdnd2 import TkinterDnD

from .components import (
    NavLink,
    StatusPill,
    WindowControls,
    enable_window_drag,
    icon_button,
)
from .dispatch import UiDispatcher
from .formatting import format_links
from .imaging import image_from_b64, make_thumbnail_b64, thumbnail_b64
from .pages.about import AboutWindow
from .pages.detail import DetailPage
from .pages.history import HistoryPage
from .pages.preferences import PreferencesWindow
from .pages.workspace import WorkspacePage
from .services import UPLOADERS, UploadError
from .single_instance import claim_single_instance
from .storage import HistoryStore, SettingsStore, app_dir
from .system import TrayManager, WindowsHotkey
from .theme import (
    COLORS,
    asset_path,
    configure_theme,
    display_font,
    font,
    latin_display_font,
    logo_image,
)


IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg", ".ico"}
MIN_WINDOW_WIDTH = 980
MIN_WINDOW_HEIGHT = 680


def human_size(num):
    for unit in ("B", "KB", "MB", "GB"):
        if num < 1024 or unit == "GB":
            return f"{num} B" if unit == "B" else f"{num:.1f} {unit}"
        num /= 1024


def _set_app_user_model_id():
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MaxxSpace.FlashPic")
    except Exception:
        pass


class FlashPicApp:
    def __init__(self):
        configure_theme()
        _set_app_user_model_id()
        self.root = TkinterDnD.Tk()
        self.root.title("FlashPic · MaxxSpace")
        self.root.minsize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        self.root.withdraw()
        self.root.update_idletasks()
        self._apply_window_chrome()
        self.root.configure(bg=COLORS["background"])
        self._set_window_icon()
        self.root.geometry(f"{MIN_WINDOW_WIDTH}x{MIN_WINDOW_HEIGHT}")
        self.dispatcher = UiDispatcher(self.root)
        self.dispatcher.start()

        self._zoomed = False
        self._drag_offset = None
        self.window_controls = []
        self._thumb_refresh_job = None

        base = app_dir()
        self.history_store = HistoryStore(base / "upload_history.json", max_items=200)
        self.settings_store = SettingsStore(base / "settings.json")
        self.settings = self.settings_store.load()
        self.uploading = False
        self.current_results = []
        self.preferences_window = None
        self.about_window = None
        self.toast_job = None
        self.toast_widget = None

        self._build_shell()
        self.workspace = WorkspacePage(self.page_host, self)
        self._history_page = None
        self._detail_page = None
        self.pages = {"workspace": self.workspace}
        self.show_page("workspace")

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.bind("<Control-v>", self._on_paste)
        self.tray = TrayManager(
            self.dispatcher,
            self._tray_show,
            self._tray_upload,
            self.open_preferences,
            self.quit,
        )
        self.hotkey = WindowsHotkey(self._global_hotkey)
        self._show_centered(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        # pystray and RegisterHotKey together cost about a second, so they run
        # only after the first frame is on screen.
        self.root.after(400, self._start_background_services)
        self.root.after(1200, self._prewarm_pages)
        self.root.after(1500, self._start_thumb_upgrades)

    def _start_background_services(self):
        self.tray.start()
        self._apply_hotkey_setting()

    def _prewarm_pages(self):
        # Building and painting the history page costs about 1.4s, which is far
        # too long to spend inside a tab click, so both pages are prepared while
        # the workspace is still on screen.
        if self._history_page is None:
            self.history_page.refresh()
        if self._detail_page is None:
            _ = self.detail_page

    def _show_centered(self, width, height):
        # Mapping the window off-screen first lets the frame metrics settle,
        # so the recenter lands exactly and no frame is ever shown moving.
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        self.root.geometry(f"{width}x{height}+{screen_width + 320}+{screen_height + 240}")
        self.root.deiconify()
        self.root.update_idletasks()
        self._center_window(width, height)

    def _center_window(self, width, height):
        self.root.update_idletasks()
        frame_x = max(0, self.root.winfo_rootx() - self.root.winfo_x())
        frame_y = max(0, self.root.winfo_rooty() - self.root.winfo_y())
        outer_width = width + frame_x * 2
        outer_height = height + frame_y * 2
        x = max(0, (self.root.winfo_screenwidth() - outer_width) // 2)
        y = max(0, (self.root.winfo_screenheight() - outer_height) // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def _apply_window_chrome(self):
        if sys.platform != "win32":
            return
        try:
            user32 = ctypes.windll.user32
            user32.GetParent.argtypes = [wintypes.HWND]
            user32.GetParent.restype = wintypes.HWND
            hwnd = user32.GetParent(self.root.winfo_id())
            if not hwnd:
                return
            gwl_style = -16
            ws_caption = 0x00C00000
            style = user32.GetWindowLongW(hwnd, gwl_style)
            style &= ~ws_caption
            style |= 0x00040000 | 0x00020000 | 0x00010000 | 0x00080000
            user32.SetWindowLongW(hwnd, gwl_style, style)
            user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0020 | 0x0002 | 0x0001 | 0x0004)
        except Exception:
            pass

    def _set_window_icon(self):
        if sys.platform == "win32":
            try:
                # The multi-size .ico yields crisp taskbar/title icons; Tk's
                # iconphoto would rasterize a single bitmap over it (blurry).
                self.root.iconbitmap(str(asset_path("flashpic.ico")))
                self._set_exact_size_icons()
                return
            except Exception:
                pass
        try:
            image = Image.open(asset_path("logo.png"))
        except OSError:
            return
        self._icon_photo = ImageTk.PhotoImage(image)
        try:
            self.root.iconphoto(True, self._icon_photo)
        except Exception:
            pass

    def _set_exact_size_icons(self):
        # Tk fills both icon slots from one frame; load the frame matching each
        # slot's system metric so high-DPI shells never resample a wrong size.
        try:
            user32 = ctypes.windll.user32
            user32.LoadImageW.restype = ctypes.c_void_p
            user32.LoadImageW.argtypes = [
                ctypes.c_void_p,
                ctypes.c_wchar_p,
                ctypes.c_uint,
                ctypes.c_int,
                ctypes.c_int,
                ctypes.c_uint,
            ]
            user32.SetWindowLongPtrW.restype = ctypes.c_void_p
            user32.SetWindowLongPtrW.argtypes = [
                ctypes.c_void_p,
                ctypes.c_int,
                ctypes.c_void_p,
            ]
            hwnd = user32.GetParent(self.root.winfo_id())
            if not hwnd:
                return
            path = str(asset_path("flashpic.ico"))
            for slot, metric in ((0, 49), (1, 11)):  # ICON_SMALL, ICON_BIG
                size = user32.GetSystemMetrics(metric)
                hicon = user32.LoadImageW(None, path, 1, size, size, 0x10)
                if hicon:
                    user32.SetWindowLongPtrW(hwnd, 0x80 + slot, hicon)
        except Exception:
            pass

    def register_window_controls(self, controls):
        self.window_controls.append(controls)

    def minimize_window(self):
        self.root.iconify()

    def close_window(self):
        self._on_close()

    def toggle_maximize(self):
        self._drag_offset = None
        self.root.state("normal" if self.root.state() == "zoomed" else "zoomed")
        self.root.after(60, self._sync_window_state)

    def _on_root_configure(self, event):
        if event.widget is self.root:
            self._sync_window_state()

    def _sync_window_state(self):
        zoomed = self.root.state() == "zoomed"
        if zoomed == self._zoomed:
            return
        self._zoomed = zoomed
        for controls in self.window_controls:
            controls.set_zoomed(zoomed)

    def _window_handle(self, window):
        user32 = ctypes.windll.user32
        user32.GetParent.argtypes = [wintypes.HWND]
        user32.GetParent.restype = wintypes.HWND
        return user32.GetParent(window.winfo_id()) or window.winfo_id()

    def _is_interactive_widget(self, widget):
        interactive_types = (
            NavLink,
            ctk.CTkButton,
            ctk.CTkRadioButton,
            ctk.CTkCheckBox,
            ctk.CTkSwitch,
            ctk.CTkOptionMenu,
            ctk.CTkComboBox,
            ctk.CTkEntry,
            ctk.CTkTextbox,
            ctk.CTkSlider,
        )
        while widget is not None:
            if isinstance(widget, interactive_types):
                return True
            bind = getattr(widget, "bind", None)
            toplevel = getattr(widget, "winfo_toplevel", None)
            if (
                bind is not None
                and (toplevel is None or toplevel() is not widget)
                and not getattr(widget, "_flashpic_drag_bound", False)
                and bind("<Button-1>")
            ):
                return True
            widget = getattr(widget, "master", None)
        return False

    def window_drag_start(self, event, window=None):
        if self._is_interactive_widget(event.widget):
            self._drag_offset = None
            return
        window = window or self.root
        if window.state() == "zoomed":
            self._drag_offset = None
            return
        if window is self.root and sys.platform == "win32":
            user32 = ctypes.windll.user32
            user32.ReleaseCapture.restype = wintypes.BOOL
            user32.PostMessageW.argtypes = [
                wintypes.HWND,
                wintypes.UINT,
                ctypes.c_size_t,
                ctypes.c_ssize_t,
            ]
            user32.PostMessageW.restype = wintypes.BOOL
            self._drag_offset = None
            user32.ReleaseCapture()
            user32.PostMessageW(self._window_handle(window), 0x00A1, 2, 0)
            return
        self._drag_offset = (
            event.x_root - window.winfo_rootx(),
            event.y_root - window.winfo_rooty(),
        )

    def window_drag_move(self, event, window=None):
        window = window or self.root
        if window is self.root:
            return
        if self._drag_offset is None:
            return
        if window.state() == "zoomed":
            return
        frame_x = window.winfo_rootx() - window.winfo_x()
        frame_y = window.winfo_rooty() - window.winfo_y()
        x = event.x_root - self._drag_offset[0] - frame_x
        y = event.y_root - self._drag_offset[1] - frame_y
        window.geometry(f"+{x}+{y}")

    def window_drag_toggle(self, event=None, window=None):
        if event is not None and self._is_interactive_widget(event.widget):
            return
        window = window or self.root
        self._drag_offset = None
        window.state("normal" if window.state() == "zoomed" else "zoomed")
        self.root.after(60, self._sync_window_state)

    def _build_shell(self):
        self.root.grid_rowconfigure(2, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        self.header = ctk.CTkFrame(self.root, fg_color=COLORS["card"], height=64, corner_radius=0)
        self.header.grid(row=0, column=0, sticky="ew")
        self.header.grid_propagate(False)
        self.header_inner = ctk.CTkFrame(self.header, fg_color="transparent")
        self.header_inner.place(relx=0.5, y=0, anchor="n", relwidth=1, relheight=1)
        self.header.bind("<Configure>", self._resize_header)
        self._resize_header()

        left = ctk.CTkFrame(self.header_inner, fg_color="transparent")
        left.pack(side="left")
        self.brand_logo = ctk.CTkLabel(left, image=logo_image(36), text="")
        self.brand_logo.pack(side="left")
        brand = ctk.CTkFrame(left, fg_color="transparent")
        brand.pack(side="left", padx=(8, 0))
        self.brand_title = ctk.CTkLabel(
            brand,
            text="FlashPic",
            font=latin_display_font(18, "semibold"),
            text_color=COLORS["text"],
        )
        self.brand_title.pack(anchor="w")

        nav = ctk.CTkFrame(self.header_inner, fg_color="transparent")
        nav.pack(side="left", padx=(32, 0))
        self.nav_links = {
            "workspace": NavLink(
                nav, "cloud_upload", "上传工作台", lambda: self.show_page("workspace")
            ),
            "history": NavLink(
                nav,
                "history",
                "本地记录",
                lambda: self.show_page("history"),
                show_badge=True,
            ),
        }
        for link in self.nav_links.values():
            link.pack(side="left", padx=2)
        self.nav_links["history"].set_badge(len(self.history_store.entries))

        right = ctk.CTkFrame(self.header_inner, fg_color="transparent")
        right.pack(side="right")
        self.status_badge = StatusPill(right, self._status_text())
        self.status_badge.pack(side="left", padx=(0, 12))
        icon_button(
            right,
            "tune",
            command=self.open_preferences,
            size=36,
            icon_size=18,
            color=COLORS["muted"],
        ).pack(side="left")
        ctk.CTkFrame(right, fg_color=COLORS["border"], width=1, height=22).pack(
            side="left", padx=(12, 8)
        )
        WindowControls(right, self).pack(side="left")

        enable_window_drag(self, self.header, recursive=True)

        self.root.bind("<Configure>", self._on_root_configure, add="+")

        self.header_border = ctk.CTkFrame(self.root, fg_color=COLORS["border"], height=1)
        self.header_border.grid(row=1, column=0, sticky="ew")

        self.content = ctk.CTkFrame(self.root, fg_color=COLORS["background"], corner_radius=0)
        self.content.grid(row=2, column=0, sticky="nsew")
        self.page_host = ctk.CTkFrame(
            self.content, fg_color=COLORS["background"], corner_radius=0
        )
        self.page_host.place(relx=0.5, rely=0, anchor="n", relwidth=1, relheight=1)
        self.content.bind("<Configure>", self._resize_page_host)

    def _resize_header(self, _event=None):
        width = self.header.winfo_width() or MIN_WINDOW_WIDTH
        self.header_inner.place_configure(
            relwidth=min(1160, max(0, width - 64)) / max(1, width)
        )

    def _resize_page_host(self, event):
        self.page_host.place_configure(
            relwidth=min(1160, max(1, event.width)) / max(1, event.width)
        )

    def _status_text(self):
        return f"服务就绪 · {self.settings['provider']}"

    def _refresh_header(self, active_page):
        for name, link in self.nav_links.items():
            link.set_selected(name == active_page)
        self.nav_links["history"].set_badge(len(self.history_store.entries))
        self.status_badge.set_text(self._status_text())

    def _set_shell_chrome(self, visible):
        for widget in (self.header, self.header_border):
            if visible:
                widget.grid()
            else:
                widget.grid_remove()

    @property
    def history_page(self):
        # Built on first visit: constructing it costs ~0.8s of startup time.
        if self._history_page is None:
            self._history_page = HistoryPage(self.page_host, self)
            self.pages["history"] = self._history_page
        return self._history_page

    @property
    def detail_page(self):
        if self._detail_page is None:
            self._detail_page = DetailPage(self.page_host, self)
            self.pages["detail"] = self._detail_page
        return self._detail_page

    def show_page(self, name):
        if name == "history":
            page = self.history_page
        elif name == "detail":
            page = self.detail_page
        else:
            page = self.workspace
        self.active_page = name
        for existing in self.pages.values():
            existing.pack_forget()
        page.pack(fill="both", expand=True)
        self._set_shell_chrome(name != "detail")
        if name == "history":
            page.refresh()
        elif name == "workspace":
            self.workspace.refresh_recent()
        self._refresh_header(name)

    def show_toast(self, message, error=False):
        if self.toast_job:
            self.root.after_cancel(self.toast_job)
            self.toast_job = None
        if self.toast_widget is not None:
            self.toast_widget.destroy()
            self.toast_widget = None
        toast = ctk.CTkLabel(
            self.root,
            text=message,
            font=font(12),
            text_color="#FFFFFF",
            fg_color=COLORS["danger"] if error else COLORS["brand_dark"],
            corner_radius=10,
            padx=16,
            pady=10,
        )
        toast.place(relx=0.5, rely=0.93, anchor="center")
        self.toast_widget = toast
        self.toast_job = self.root.after(2400, self._destroy_toast)

    def _destroy_toast(self):
        if self.toast_widget is not None:
            self.toast_widget.destroy()
            self.toast_widget = None
        self.toast_job = None

    def choose_files(self):
        paths = filedialog.askopenfilenames(
            title="选择要上传的图片（可多选）",
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.gif *.webp *.bmp *.svg *.ico"), ("所有文件", "*.*")],
        )
        if paths:
            self.upload_files(list(paths))

    def parse_dnd_paths(self, data):
        try:
            values = self.root.splitlist(data)
        except Exception:
            values = str(data).split()
        paths = []
        for value in values:
            path = str(value).strip()
            if path and os.path.isfile(path):
                paths.append(path)
        return paths

    def paste_upload(self):
        if not self.settings["paste_upload"]:
            self.show_toast("粘贴上传已在偏好设置中关闭")
            return
        try:
            clipboard = ImageGrab.grabclipboard()
        except Exception:
            clipboard = None
        if isinstance(clipboard, list):
            paths = [str(path) for path in clipboard if os.path.isfile(str(path))]
            if paths:
                self.upload_files(paths)
                return
        if clipboard is not None and not isinstance(clipboard, (str, bytes)):
            handle = tempfile.NamedTemporaryFile(prefix="flashpic-", suffix=".png", delete=False)
            path = handle.name
            handle.close()
            clipboard.save(path, "PNG")
            if not self.upload_files([path], cleanup=True):
                try:
                    os.remove(path)
                except OSError:
                    pass
            return
        try:
            text = self.root.clipboard_get()
        except Exception:
            self.show_toast("剪贴板中没有可上传的图片")
            return
        paths = [line.strip() for line in text.splitlines() if line.strip() and os.path.isfile(line.strip())]
        if paths:
            self.upload_files(paths)
        else:
            self.show_toast("剪贴板中没有可上传的图片")

    def _on_paste(self, event):
        focused = self.root.focus_get()
        if focused is not None and focused.winfo_class() in ("Text", "Entry", "TEntry"):
            return None
        self.paste_upload()
        return "break"

    def upload_files(self, paths, service=None, cleanup=False):
        if self.uploading:
            self.show_toast("正在上传，请等待当前批次完成")
            return False
        paths = [str(path) for path in paths if os.path.isfile(str(path))]
        if not paths:
            self.show_toast("没有找到可上传的图片")
            return False
        service = service or self.settings["provider"]
        if service not in UPLOADERS:
            self.show_toast("未知的上传服务", error=True)
            return False
        self.uploading = True
        self.current_results = []
        self.workspace.show_results([])
        self.workspace.status_var.set(f"准备上传 {len(paths)} 张图片（{service}）…")
        threading.Thread(
            target=self._upload_worker,
            args=(paths, service, cleanup),
            name="FlashPicUploader",
            daemon=True,
        ).start()
        return True

    def _upload_worker(self, paths, service, cleanup):
        import requests  # deferred: keep startup imports lean

        errors = []
        for index, path in enumerate(paths, 1):
            name = os.path.basename(path)
            self.dispatcher.post(
                self.workspace.status_var.set,
                f"正在上传 {index}/{len(paths)}：{name}（{service}）…",
            )
            try:
                url = UPLOADERS[service](path)
                entry = {
                    "time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "service": service,
                    "name": name,
                    "size": human_size(os.path.getsize(path)),
                    "url": url,
                    "thumb": make_thumbnail_b64(path),
                }
                self.dispatcher.post(self._on_upload_success, entry)
            except requests.RequestException as exc:
                errors.append(f"{name}：网络请求失败（{exc}）")
            except UploadError as exc:
                errors.append(f"{name}：{exc}")
            except (OSError, ValueError) as exc:
                errors.append(f"{name}：处理失败（{exc}）")
            finally:
                if cleanup:
                    try:
                        os.remove(path)
                    except OSError:
                        pass
        self.dispatcher.post(self._on_upload_done, len(paths) - len(errors), len(paths), errors)

    def _on_upload_success(self, entry):
        try:
            self.history_store.add(entry)
        except OSError as exc:
            self.show_toast(f"上传成功，但历史记录保存失败：{exc}\n请将 FlashPic 放在可写目录", error=True)
        self.current_results.append(entry)
        self.workspace.show_results(self.current_results)
        if self._history_page is not None:
            self._history_page.refresh()

    def _on_upload_done(self, done, total, errors):
        self.uploading = False
        if done:
            self.workspace.status_var.set(f"上传完成：成功 {done}/{total}")
            if self.settings["auto_copy"] and self.current_results:
                self.copy_entries(self.current_results, self.settings["copy_format"], notify=False)
                self.show_toast(f"上传完成，已复制 {done} 条链接")
        else:
            self.workspace.status_var.set(f"上传失败：成功 0/{total}")
        if errors:
            messagebox.showwarning(
                "部分上传失败" if done else "上传失败",
                "\n".join(errors[:10]) + ("\n…" if len(errors) > 10 else ""),
            )

    def _start_thumb_upgrades(self):
        pending = []
        for entry in self.history_store.entries:
            if not entry.get("url"):
                continue
            image = image_from_b64(entry.get("thumb"))
            if image is None or max(image.size) < 160:
                pending.append(entry)
        if pending:
            threading.Thread(
                target=self._thumb_upgrade_worker,
                args=(pending,),
                name="FlashPicThumbs",
                daemon=True,
            ).start()

    def _thumb_upgrade_worker(self, entries):
        import requests  # deferred: keep startup imports lean

        for entry in entries:
            try:
                response = requests.get(entry["url"], timeout=15)
                response.raise_for_status()
                with Image.open(io.BytesIO(response.content)) as image:
                    thumb = thumbnail_b64(image)
            except Exception:
                continue
            if thumb:
                self.dispatcher.post(self._apply_thumb_upgrade, entry["url"], thumb)

    def _apply_thumb_upgrade(self, url, thumb):
        try:
            if not self.history_store.update_thumb(url, thumb):
                return
        except OSError:
            return
        if self._thumb_refresh_job is not None:
            self.root.after_cancel(self._thumb_refresh_job)
        self._thumb_refresh_job = self.root.after(400, self._refresh_after_thumbs)

    def _refresh_after_thumbs(self):
        self._thumb_refresh_job = None
        if self.uploading:
            return
        self.workspace.refresh_recent()
        if getattr(self, "active_page", "") == "history" and self._history_page is not None:
            self._history_page.refresh()

    def copy_entry(self, entry):
        if entry:
            self.copy_entries([entry], self.settings["copy_format"])

    def copy_entries(self, entries, fmt, notify=True):
        text = format_links(entries, fmt)
        if not text:
            self.show_toast("没有可复制的链接")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        if notify:
            self.show_toast(f"已复制 {len(entries)} 条 {fmt.upper()} 链接")

    def open_detail(self, entry):
        self.detail_page.set_entry(entry)
        self.show_page("detail")

    def delete_history(self, urls):
        if not urls:
            return
        if not messagebox.askyesno("确认删除", f"确定删除选中的 {len(urls)} 条本地记录？\n不会删除图床上的图片。"):
            return
        for url in urls:
            self.history_store.delete(url)
        if self._history_page is not None:
            self._history_page.refresh()
        self.workspace.refresh_recent()
        self.show_toast("已删除选中记录")
        if self._detail_page is not None and self._detail_page.entry and self._detail_page.entry["url"] in urls:
            self.show_page("history")

    def download_entry(self, entry):
        if not entry:
            return
        target = filedialog.asksaveasfilename(
            title="下载原图",
            initialfile=entry.get("name") or "image.png",
            defaultextension=Path(entry.get("name") or "image.png").suffix,
        )
        if not target:
            return

        def worker():
            import requests  # deferred: keep startup imports lean

            try:
                with requests.get(entry["url"], stream=True, timeout=60) as response:
                    response.raise_for_status()
                    with open(target, "wb") as handle:
                        for chunk in response.iter_content(1024 * 64):
                            if chunk:
                                handle.write(chunk)
                self.dispatcher.post(self.show_toast, "图片已下载")
            except Exception as exc:
                self.dispatcher.post(self.show_toast, f"下载失败：{exc}", True)

        threading.Thread(target=worker, name="FlashPicDownloader", daemon=True).start()

    def update_setting(self, key, value):
        try:
            self.settings = self.settings_store.update({key: value})
        except OSError as exc:
            self.show_toast(f"设置保存失败：{exc}\n请将 FlashPic 放在可写目录", error=True)
            return False
        if key == "global_hotkey":
            self._apply_hotkey_setting()
        self._refresh_header(getattr(self, "active_page", "workspace"))
        return True

    def save_settings(self, changes):
        previous_hotkey = self.settings["global_hotkey"]
        try:
            self.settings = self.settings_store.update(changes)
        except OSError as exc:
            self.show_toast(f"设置保存失败：{exc}\n请将 FlashPic 放在可写目录", error=True)
            return False
        self.workspace.apply_settings()
        self._refresh_header(getattr(self, "active_page", "workspace"))
        if previous_hotkey != self.settings["global_hotkey"]:
            self._apply_hotkey_setting()
        self.show_toast("设置已保存")
        return True

    def _apply_hotkey_setting(self):
        if self.settings["global_hotkey"]:
            if not self.hotkey.start():
                self.show_toast("全局快捷键注册失败，可能已被其他程序占用", error=True)
        else:
            self.hotkey.stop()

    def open_preferences(self):
        if self.preferences_window is None or not self.preferences_window.winfo_exists():
            self.preferences_window = PreferencesWindow(self.root, self)
        else:
            self.preferences_window.focus()

    def open_about(self):
        parent = self.root
        if self.preferences_window is not None and self.preferences_window.winfo_exists():
            parent = self.preferences_window
        if self.about_window is None or not self.about_window.winfo_exists():
            self.about_window = AboutWindow(parent, self)
        else:
            self.about_window.focus()

    def _global_hotkey(self):
        self.dispatcher.post(self._hotkey_action)

    def _hotkey_action(self):
        self.root.deiconify()
        self.root.lift()
        self.show_page("workspace")
        self.choose_files()

    def _tray_show(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def _tray_upload(self):
        self._tray_show()
        self.show_page("workspace")
        self.choose_files()

    def _on_close(self):
        if self.settings["close_to_tray"] and self.tray.icon is not None:
            self.root.withdraw()
        else:
            self.quit()

    def quit(self):
        self.dispatcher.stop()
        self.hotkey.stop()
        self.tray.stop()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


_instance_handle = None


def main():
    global _instance_handle
    _instance_handle = claim_single_instance()
    if not _instance_handle:
        return
    FlashPicApp().run()


if __name__ == "__main__":
    main()
