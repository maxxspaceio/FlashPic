import tkinter as tk

import customtkinter as ctk

from ..components import (
    SegmentedControl,
    card,
    checkbox,
    enable_window_drag,
    icon_button,
    icon_label,
    primary_button,
    quiet_button,
    secondary_button,
)
from ..storage import COPY_FORMATS, DEFAULT_SETTINGS, PROVIDERS
from ..theme import COLORS, chrome_icon, display_font, font, mono_font


FORMAT_LABELS = {
    "url": "直链 URL",
    "markdown": "Markdown",
    "html": "HTML",
    "bbcode": "BBCode",
}
PROVIDER_DESCRIPTIONS = {
    "bm.md": "国内直连稳定，支持 GIF 与多图并发",
    "freeimage.host": "全球 CDN 加速分发，适合海外访问",
}
MODAL_WIDTH = 600
MODAL_HEIGHT = 672


class PreferencesWindow(ctk.CTkToplevel):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.withdraw()
        self.app = app
        self.scrim = tk.Toplevel(parent)
        self.scrim.withdraw()
        self.scrim.overrideredirect(True)
        self.scrim.configure(bg=COLORS["text"])
        self.scrim.attributes("-alpha", 0.42)
        try:
            self.scrim.transient(parent)
        except tk.TclError:
            pass

        self.title("FlashPic 偏好设置")
        self.overrideredirect(True)
        # CTkToplevel silently drops border options; the window background acts
        # as a 1px outline around the body frame instead.
        self.configure(fg_color=COLORS["outline"])
        self.body = ctk.CTkFrame(self, fg_color=COLORS["card"], corner_radius=0)
        self.body.pack(fill="both", expand=True, padx=1, pady=1)
        self.transient(parent)
        self._place_over_parent(parent)

        self.provider_var = ctk.StringVar(value=app.settings["provider"])
        self.format_var = ctk.StringVar(value=FORMAT_LABELS[app.settings["copy_format"]])
        self.auto_copy_var = ctk.BooleanVar(value=app.settings["auto_copy"])
        self.paste_var = ctk.BooleanVar(value=app.settings["paste_upload"])
        self.hotkey_var = ctk.BooleanVar(value=app.settings["global_hotkey"])
        self.tray_var = ctk.BooleanVar(value=app.settings["close_to_tray"])
        self.provider_cards = {}
        self._shortcut_rows = []
        self._build()
        enable_window_drag(self.app, self.body, window=self, recursive=True)
        self.bind("<Escape>", lambda _event: self.destroy())
        self.after_idle(self._present)

    def _place_over_parent(self, parent):
        parent.update_idletasks()
        width = min(MODAL_WIDTH, max(420, parent.winfo_width() - 48))
        height = min(MODAL_HEIGHT, max(420, parent.winfo_height() - 6))
        x = parent.winfo_rootx() + max(0, (parent.winfo_width() - width) // 2)
        y = parent.winfo_rooty() + max(0, (parent.winfo_height() - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.scrim.geometry(
            f"{parent.winfo_width()}x{parent.winfo_height()}+"
            f"{parent.winfo_rootx()}+{parent.winfo_rooty()}"
        )

    def _present(self):
        if not self.winfo_exists() or self.scrim is None:
            return
        self.update_idletasks()
        self.scrim.deiconify()
        self.deiconify()
        self.scrim.lift()
        self.lift()
        self.after(0, self._activate)

    def _activate(self):
        if not self.winfo_exists():
            return
        self.lift()
        try:
            self.grab_set()
            self.focus_force()
        except tk.TclError:
            pass

    def _build(self):
        header = ctk.CTkFrame(self.body, fg_color=COLORS["card"], corner_radius=0, height=60)
        header.pack(fill="x")
        header.pack_propagate(False)
        row = ctk.CTkFrame(header, fg_color="transparent")
        row.pack(fill="both", expand=True, padx=24)
        tile = ctk.CTkFrame(
            row,
            width=34,
            height=34,
            fg_color=COLORS["brand_soft"],
            corner_radius=8,
        )
        tile.pack(side="left")
        tile.pack_propagate(False)
        icon_label(tile, "tune", size=19, color=COLORS["brand_dark"]).pack(expand=True)
        heading = ctk.CTkFrame(row, fg_color="transparent")
        heading.pack(side="left", padx=(12, 0))
        ctk.CTkLabel(
            heading,
            text="偏好设置",
            font=display_font(20, "semibold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            heading,
            text="配置默认上传节点、剪贴板快捷键与复制格式",
            font=font(12),
            text_color=COLORS["muted"],
            anchor="w",
        ).pack(anchor="w", pady=(1, 0))
        menu_image = ctk.CTkImage(
            light_image=chrome_icon("more_horiz", 18, COLORS["muted"]),
            size=(18, 18),
        )
        menu_button = ctk.CTkButton(
            row,
            text="",
            image=menu_image,
            command=self.app.open_about,
            width=34,
            height=34,
            fg_color=COLORS["card"],
            hover_color=COLORS["surface_strong"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=8,
        )
        menu_button.icon_image = menu_image
        self.about_button = menu_button
        menu_button.pack(side="right", padx=(0, 8))
        icon_button(
            row,
            "close",
            command=self.destroy,
            size=34,
            icon_size=17,
            border_width=1,
            border_color=COLORS["border"],
            fg_color=COLORS["card"],
            hover_color=COLORS["surface_strong"],
        ).pack(side="right")
        ctk.CTkFrame(self.body, fg_color=COLORS["border"], height=1).pack(fill="x")

        ctk.CTkFrame(self.body, fg_color=COLORS["border"], height=1).pack(
            fill="x", side="bottom"
        )
        footer = ctk.CTkFrame(self.body, fg_color=COLORS["surface"], corner_radius=0, height=58)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        footer_row = ctk.CTkFrame(footer, fg_color="transparent")
        footer_row.pack(fill="both", expand=True, padx=24)
        quiet_button(
            footer_row,
            "恢复默认设置",
            command=self._reset,
            width=116,
            height=34,
            font=font(13, "medium"),
        ).pack(side="left")
        primary_button(
            footer_row,
            "保存设置",
            command=self._save,
            width=108,
            height=36,
            font=font(13, "medium"),
        ).pack(side="right")
        secondary_button(
            footer_row,
            "取消",
            command=self.destroy,
            width=84,
            height=36,
            font=font(13, "medium"),
        ).pack(side="right", padx=(0, 8))

        wrapper = ctk.CTkScrollableFrame(
            self.body,
            fg_color=COLORS["card"],
            scrollbar_button_color=COLORS["surface_strong"],
            scrollbar_button_hover_color=COLORS["border"],
        )
        wrapper.pack(fill="both", expand=True, padx=24, pady=(8, 4))
        self.after(80, lambda: wrapper._parent_canvas.yview_moveto(0))
        self.after(120, lambda: self._sync_scrollbar(wrapper))

        self._section_title(wrapper, "默认图床节点")
        providers = ctk.CTkFrame(wrapper, fg_color="transparent")
        providers.pack(fill="x", pady=(0, 10))
        providers.grid_columnconfigure(0, weight=1, uniform="providers")
        providers.grid_columnconfigure(1, weight=1, uniform="providers")
        for index, provider in enumerate(PROVIDERS):
            self._provider_card(providers, provider).grid(
                row=0,
                column=index,
                sticky="nsew",
                padx=(0, 6) if index == 0 else (6, 0),
            )

        self._section_title(wrapper, "上传成功后自动复制格式")
        self.format_control = SegmentedControl(
            wrapper,
            [FORMAT_LABELS[key] for key in COPY_FORMATS],
            variable=self.format_var,
            height=38,
            font_size=12,
        )
        self.format_control.pack(fill="x", pady=(0, 10))

        self._section_title(wrapper, "全局快捷键")
        shortcuts = card(wrapper, corner_radius=12)
        shortcuts.configure(fg_color=COLORS["surface"], border_width=1, border_color=COLORS["border"])
        shortcuts.pack(fill="x", pady=(0, 10))
        self._shortcut_row(
            shortcuts,
            "粘贴剪贴板图片并上传",
            "窗口聚焦时自动识别剪贴板中的截图",
            "Ctrl + V",
            self.paste_var,
        )
        self._shortcut_row(
            shortcuts,
            "呼出或隐藏 FlashPic 主窗口",
            "系统托盘后台驻留时快速唤起",
            "Ctrl + Shift + U",
            self.hotkey_var,
            last=True,
        )

        self._section_title(wrapper, "本地与桌面行为")
        self._behavior_row(
            wrapper,
            "上传完成后自动复制链接到剪贴板",
            "多图上传时按换行拼接全部链接",
            self.auto_copy_var,
        )
        self._behavior_row(
            wrapper,
            "关闭窗口时最小化到系统托盘",
            "保持后台快捷传图响应，不退出进程",
            self.tray_var,
            last=True,
        )
        self._update_provider_cards()

    def _section_title(self, parent, text):
        ctk.CTkLabel(
            parent,
            text=text,
            font=font(13, "semibold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", pady=(0, 3))

    def _sync_scrollbar(self, wrapper):
        if not wrapper.winfo_exists():
            return
        canvas = wrapper._parent_canvas
        canvas.update_idletasks()
        bbox = canvas.bbox("all")
        overflow = bool(bbox) and bbox[3] - bbox[1] > canvas.winfo_height() + 1
        scrollbar = wrapper._scrollbar
        if overflow:
            scrollbar.grid()
        else:
            scrollbar.grid_remove()

    def _provider_card(self, parent, provider):
        frame = card(parent, corner_radius=16)
        frame.configure(border_width=1)
        content = ctk.CTkFrame(frame, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=14, pady=6)
        top = ctk.CTkFrame(content, fg_color="transparent")
        top.pack(fill="x")
        radio = ctk.CTkRadioButton(
            top,
            text="",
            variable=self.provider_var,
            value=provider,
            command=self._update_provider_cards,
            width=20,
            height=20,
            fg_color=COLORS["brand_dark"],
            hover_color=COLORS["brand"],
            border_color=COLORS["outline"],
            radiobutton_width=18,
            radiobutton_height=18,
        )
        radio.pack(side="left")
        name = ctk.CTkLabel(
            top,
            text=provider,
            font=font(14, "semibold"),
            text_color=COLORS["text"],
            anchor="w",
        )
        name.pack(side="left", padx=(4, 0))
        description = ctk.CTkLabel(
            content,
            text=PROVIDER_DESCRIPTIONS[provider],
            font=font(11),
            text_color=COLORS["muted"],
            anchor="w",
            wraplength=230,
            justify="left",
        )
        description.pack(fill="x", pady=(3, 0))

        def select(_event=None):
            self.provider_var.set(provider)
            self._update_provider_cards()

        for widget in (frame, content, top, name, description):
            widget.bind("<Button-1>", select)
            try:
                widget.configure(cursor="hand2")
            except tk.TclError:
                pass
        self.provider_cards[provider] = frame
        return frame

    def _update_provider_cards(self):
        for provider, frame in self.provider_cards.items():
            selected = self.provider_var.get() == provider
            frame.configure(
                fg_color=COLORS["surface"] if selected else COLORS["card"],
                border_width=2 if selected else 1,
                border_color=COLORS["brand"] if selected else COLORS["border"],
            )

    def _bind_row_toggle(self, widgets, variable, sync):
        def toggle(_event=None):
            variable.set(not variable.get())
            sync()

        for widget in widgets:
            widget.bind("<Button-1>", toggle)
            try:
                widget.configure(cursor="hand2")
            except tk.TclError:
                pass

    def _shortcut_row(self, parent, title, description, shortcut, variable, last=False):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=4)
        text = ctk.CTkFrame(row, fg_color="transparent")
        text.pack(side="left", fill="x", expand=True)
        title_label = ctk.CTkLabel(
            text,
            text=title,
            font=font(13, "medium"),
            text_color=COLORS["text"],
            anchor="w",
        )
        title_label.pack(fill="x")
        desc_label = ctk.CTkLabel(
            text,
            text=description,
            font=font(11),
            text_color=COLORS["muted"],
            anchor="w",
        )
        desc_label.pack(fill="x", pady=(2, 0))
        kbd = ctk.CTkLabel(
            row,
            text=shortcut,
            font=mono_font(11),
            text_color=COLORS["muted"],
            fg_color=COLORS["card"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=6,
            padx=8,
            pady=4,
        )
        kbd.pack(side="right", padx=(0, 12))

        def sync():
            kbd.configure(text_color=COLORS["muted"] if variable.get() else COLORS["outline"])

        box = checkbox(row, text="", variable=variable, width=24, command=sync)
        box.pack(side="right")
        sync()
        self._shortcut_rows.append((variable, sync))
        self._bind_row_toggle((row, text, title_label, desc_label), variable, sync)
        if not last:
            ctk.CTkFrame(parent, fg_color=COLORS["border"], height=1).pack(fill="x")

    def _behavior_row(self, parent, title, description, variable, last=False):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=(0, 0 if last else 6))
        text = ctk.CTkFrame(row, fg_color="transparent")
        text.pack(side="left", fill="x", expand=True)
        title_label = ctk.CTkLabel(
            text,
            text=title,
            font=font(13, "medium"),
            text_color=COLORS["text"],
            anchor="w",
        )
        title_label.pack(fill="x")
        desc_label = ctk.CTkLabel(
            text,
            text=description,
            font=font(11),
            text_color=COLORS["muted"],
            anchor="w",
        )
        desc_label.pack(fill="x", pady=(2, 0))
        box = checkbox(row, text="", variable=variable, width=24)
        box.pack(side="right", padx=(16, 0))
        self._bind_row_toggle((row, text, title_label, desc_label), variable, lambda: None)

    def _reset(self):
        self.provider_var.set(DEFAULT_SETTINGS["provider"])
        self.format_var.set(FORMAT_LABELS[DEFAULT_SETTINGS["copy_format"]])
        self.auto_copy_var.set(DEFAULT_SETTINGS["auto_copy"])
        self.paste_var.set(DEFAULT_SETTINGS["paste_upload"])
        self.hotkey_var.set(DEFAULT_SETTINGS["global_hotkey"])
        self.tray_var.set(DEFAULT_SETTINGS["close_to_tray"])
        self.format_control.set(FORMAT_LABELS[DEFAULT_SETTINGS["copy_format"]])
        self._update_provider_cards()
        for _variable, sync in self._shortcut_rows:
            sync()

    def _save(self):
        selected_format = self.format_var.get()
        format_key = (
            selected_format
            if selected_format in COPY_FORMATS
            else next(key for key, label in FORMAT_LABELS.items() if label == selected_format)
        )
        changes = {
            "provider": self.provider_var.get(),
            "copy_format": format_key,
            "auto_copy": self.auto_copy_var.get(),
            "paste_upload": self.paste_var.get(),
            "global_hotkey": self.hotkey_var.get(),
            "close_to_tray": self.tray_var.get(),
        }
        if self.app.save_settings(changes):
            self.destroy()

    def destroy(self):
        try:
            self.grab_release()
        except tk.TclError:
            pass
        scrim = getattr(self, "scrim", None)
        if scrim is not None:
            try:
                scrim.destroy()
            except tk.TclError:
                pass
            self.scrim = None
        super().destroy()
