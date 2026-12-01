import tkinter as tk

import customtkinter as ctk

from .. import __version__
from ..components import enable_window_drag, icon_button, pill, primary_button
from ..theme import COLORS, font, latin_display_font, logo_image


MODAL_WIDTH = 440
MODAL_HEIGHT = 520


class AboutWindow(ctk.CTkToplevel):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.withdraw()
        self.app = app
        self.parent_window = parent
        self.scrim = tk.Toplevel(parent)
        self.scrim.withdraw()
        self.scrim.overrideredirect(True)
        self.scrim.configure(bg=COLORS["text"])
        self.scrim.attributes("-alpha", 0.42)
        try:
            self.scrim.transient(parent)
        except tk.TclError:
            pass

        self.title("关于 FlashPic")
        self.overrideredirect(True)
        self.configure(fg_color=COLORS["outline"])
        self.body = ctk.CTkFrame(self, fg_color=COLORS["card"], corner_radius=0)
        self.body.pack(fill="both", expand=True, padx=1, pady=1)
        self.transient(parent)
        self._place_over_parent(parent)
        self._build()
        enable_window_drag(self.app, self.body, window=self, recursive=True)
        self.bind("<Escape>", lambda _event: self.destroy())
        self.after_idle(self._present)

    def _place_over_parent(self, parent):
        parent.update_idletasks()
        width = min(MODAL_WIDTH, max(360, parent.winfo_width() - 32))
        height = min(MODAL_HEIGHT, max(420, parent.winfo_height() - 32))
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
        close_button = icon_button(
            self.body,
            "close",
            command=self.destroy,
            size=32,
            icon_size=16,
            border_width=0,
            fg_color=COLORS["card"],
            hover_color=COLORS["surface"],
        )
        close_button.place(relx=1.0, x=-12, y=12, anchor="ne")

        content = ctk.CTkFrame(self.body, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=28, pady=(20, 16))

        ctk.CTkLabel(content, image=logo_image(64), text="").pack(pady=(0, 10))
        ctk.CTkLabel(
            content,
            text="FlashPic",
            font=latin_display_font(28, "semibold"),
            text_color=COLORS["text"],
        ).pack()
        ctk.CTkLabel(
            content,
            text="MaxxSpace",
            font=font(12),
            text_color=COLORS["muted"],
        ).pack(pady=(2, 8))
        pill(
            content,
            f"v{__version__}",
            kind="success",
            font=font(11, "medium"),
            height=22,
            padx=10,
        ).pack(pady=(0, 16))

        description = ctk.CTkFrame(content, fg_color="transparent")
        description.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(
            description,
            text="免费暂存图床",
            font=font(15, "semibold"),
            text_color=COLORS["text"],
        ).pack(pady=(0, 5))
        ctk.CTkLabel(
            description,
            text="免登录临时图床工具，历史记录仅保存在当前设备本地。",
            font=font(12),
            text_color=COLORS["muted"],
            justify="center",
            wraplength=320,
        ).pack(fill="x")

        support = ctk.CTkFrame(
            content,
            fg_color=COLORS["surface"],
            corner_radius=10,
            border_width=1,
            border_color=COLORS["border"],
            height=48,
        )
        support.pack(fill="x")
        support.pack_propagate(False)
        ctk.CTkLabel(
            support,
            text="支持节点：bm.md / freeimage.host",
            font=font(12, "medium"),
            text_color=COLORS["brand_dark"],
        ).pack(expand=True)

        footer = ctk.CTkFrame(self.body, fg_color="transparent")
        footer.pack(fill="x", side="bottom", padx=28, pady=(0, 20))
        ctk.CTkFrame(footer, fg_color=COLORS["border"], height=1).pack(
            fill="x", pady=(0, 14)
        )
        row = ctk.CTkFrame(footer, fg_color="transparent")
        row.pack(fill="x")
        primary_button(
            row,
            "关闭",
            command=self.destroy,
            width=96,
            height=38,
            font=font(13, "medium"),
        ).pack(side="right")
        close_button.lift()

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
        parent = getattr(self, "parent_window", None)
        if parent is not None:
            try:
                if parent.winfo_exists():
                    parent.grab_set()
                    parent.focus_force()
            except tk.TclError:
                pass
