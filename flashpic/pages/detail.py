import io
import threading

import customtkinter as ctk
from PIL import Image

from ..components import (
    StatusPill,
    WindowControls,
    card,
    danger_button,
    enable_window_drag,
    icon_button,
    icon_image,
    primary_button,
    secondary_button,
)
from ..formatting import format_links
from ..theme import COLORS, display_font, font, logo_image, mono_font


def _short_time(value):
    text = str(value or "")
    if len(text) >= 16 and text[4] == "-" and text[7] == "-":
        return text[5:16]
    return text


class DetailPage(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color=COLORS["background"])
        self.app = app
        self.entry = None
        self._preview_image = None
        self._preview_source = None
        self._preview_request_id = 0
        self._build()

    def _build(self):
        header = ctk.CTkFrame(self, fg_color=COLORS["card"], corner_radius=0)
        header.pack(fill="x")
        header_row = ctk.CTkFrame(header, fg_color="transparent", height=68)
        header_row.pack(fill="x", padx=32)
        header_row.pack_propagate(False)
        icon_button(
            header_row,
            "arrow_back",
            command=lambda: self.app.show_page("history"),
            size=34,
            icon_size=17,
            border_width=0,
            fg_color="transparent",
            hover_color=COLORS["surface"],
        ).pack(side="left")
        ctk.CTkFrame(header_row, fg_color=COLORS["border"], width=1, height=24).pack(
            side="left", padx=14
        )
        logo = logo_image(30)
        logo_label = ctk.CTkLabel(header_row, image=logo, text="", width=30)
        logo_label.pack(side="left")
        logo_label.icon_image = logo
        heading = ctk.CTkFrame(header_row, fg_color="transparent")
        heading.pack(side="left", padx=(10, 0))
        title_label = ctk.CTkLabel(
            heading,
            text="图片详情",
            font=font(16, "semibold"),
            text_color=COLORS["text"],
            anchor="w",
        )
        title_label.pack(anchor="w")
        subtitle_label = ctk.CTkLabel(
            heading,
            text="分享与管理这张图片",
            font=font(12),
            text_color=COLORS["muted"],
            anchor="w",
        )
        subtitle_label.pack(anchor="w", pady=(1, 0))
        WindowControls(header_row, self.app).pack(side="right")
        self.copy_header_button = secondary_button(
            header_row,
            "复制直链",
            command=self._copy_url,
            width=108,
            height=36,
            font=font(12, "medium"),
        )
        self.copy_header_button.pack(side="right", padx=(0, 12))
        enable_window_drag(
            self.app, header, header_row, logo_label, heading, title_label, subtitle_label
        )
        ctk.CTkFrame(self, fg_color=COLORS["border"], height=1).pack(fill="x")

        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=32, pady=24)
        content.grid_columnconfigure(0, weight=8, uniform="detail")
        content.grid_columnconfigure(1, weight=4, uniform="detail")
        content.grid_rowconfigure(0, weight=1)

        preview_card = card(content)
        preview_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        preview_header = ctk.CTkFrame(preview_card, fg_color="transparent")
        preview_header.pack(fill="x", padx=24, pady=(20, 14))
        text = ctk.CTkFrame(preview_header, fg_color="transparent")
        text.pack(side="left", fill="x", expand=True)
        self.preview_name = ctk.CTkLabel(
            text,
            text="",
            font=font(20, "semibold"),
            text_color=COLORS["text"],
            anchor="w",
        )
        self.preview_name.pack(fill="x")
        self.preview_meta = ctk.CTkLabel(
            text,
            text="",
            font=font(12),
            text_color=COLORS["muted"],
            anchor="w",
        )
        self.preview_meta.pack(fill="x", pady=(2, 0))
        self.zoom_label = ctk.CTkLabel(
            preview_header,
            text="…",
            height=26,
            font=font(12, "medium"),
            text_color=COLORS["muted"],
            fg_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=8,
            padx=10,
        )
        self.zoom_label.pack(side="right")
        ctk.CTkLabel(
            preview_header,
            text="适应屏幕",
            height=26,
            font=font(12),
            text_color=COLORS["muted"],
            fg_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=8,
            padx=10,
        ).pack(side="right", padx=(0, 6))

        canvas = ctk.CTkFrame(
            preview_card,
            fg_color=COLORS["surface"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
            height=440,
        )
        canvas.pack(fill="both", expand=True, padx=24, pady=(0, 24))
        self.preview = ctk.CTkLabel(
            canvas,
            text="正在加载预览…",
            font=font(13),
            text_color=COLORS["muted"],
        )
        self.preview.pack(expand=True, fill="both", padx=16, pady=16)
        self.preview.bind("<Configure>", self._on_preview_resize)

        sidebar = ctk.CTkFrame(content, fg_color="transparent")
        sidebar.grid(row=0, column=1, sticky="nsew", padx=(12, 0))

        info_card = card(sidebar, corner_radius=16)
        info_card.pack(fill="x", pady=(0, 12))
        info_header = ctk.CTkFrame(info_card, fg_color="transparent")
        info_header.pack(fill="x", padx=18, pady=(16, 12))
        ctk.CTkLabel(
            info_header,
            text="图片信息",
            font=font(14, "semibold"),
            text_color=COLORS["text"],
        ).pack(side="left")
        self.status_pill = StatusPill(info_header, "链接有效")
        self.status_pill.pack(side="right")
        self.meta_frame = ctk.CTkFrame(info_card, fg_color="transparent")
        self.meta_frame.pack(fill="x", padx=18, pady=(0, 16))
        for column in range(2):
            self.meta_frame.grid_columnconfigure(column, weight=1, uniform="meta")
        self.dimension_label = None

        links_card = card(sidebar, corner_radius=16)
        links_card.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(
            links_card,
            text="分享链接",
            font=font(14, "semibold"),
            text_color=COLORS["text"],
        ).pack(anchor="w", padx=18, pady=(16, 10))
        self.url_box = self._link_row(links_card, "图片直链")
        self.markdown_box = self._link_row(links_card, "Markdown")

        primary_button(
            sidebar,
            "下载原图",
            command=lambda: self.app.download_entry(self.entry),
            height=42,
            font=font(14, "medium"),
        ).pack(fill="x")
        danger_button(
            sidebar,
            "删除本地记录",
            command=lambda: self.app.delete_history([self.entry["url"]]),
            height=38,
            font=font(13, "medium"),
        ).pack(fill="x", pady=(8, 0))

    def _link_row(self, parent, label):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", padx=18, pady=(0, 12))
        ctk.CTkLabel(
            frame,
            text=label,
            font=font(12),
            text_color=COLORS["muted"],
            anchor="w",
        ).pack(fill="x", pady=(0, 4))
        row = ctk.CTkFrame(frame, fg_color="transparent")
        row.pack(fill="x")
        box = ctk.CTkEntry(
            row,
            font=mono_font(12),
            fg_color=COLORS["surface"],
            text_color=COLORS["text"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=8,
            height=34,
            state="readonly",
        )
        box.pack(side="left", fill="x", expand=True)
        icon_button(
            row,
            "content_copy",
            command=lambda: self._copy_link(label),
            size=34,
            icon_size=15,
            hover_color=COLORS["surface"],
        ).pack(side="left", padx=(6, 0))
        return box

    def _copy_url(self):
        if self.entry:
            self.app.copy_entries([self.entry], "url")

    def _copy_link(self, label):
        if not self.entry:
            return
        if label == "图片直链":
            self.app.copy_entries([self.entry], "url")
        else:
            self.app.copy_entries([self.entry], "markdown")

    def set_entry(self, entry):
        self.entry = entry
        name = entry.get("name") or "未命名图片"
        self.preview_name.configure(text=name)
        self.preview_meta.configure(
            text=f"{entry.get('service', 'bm.md')} · {entry.get('size', '') or '未知大小'}"
        )
        for widget in self.meta_frame.winfo_children():
            widget.destroy()
        dimensions = entry.get("dimensions") or "未知"
        values = (
            ("分辨率", dimensions),
            ("文件大小", entry.get("size", "") or "未知"),
            ("存储节点", entry.get("service", "bm.md")),
            ("上传时间", _short_time(entry.get("time", ""))),
        )
        self.dimension_label = None
        for index, (label, value) in enumerate(values):
            cell = ctk.CTkFrame(self.meta_frame, fg_color="transparent")
            cell.grid(
                row=index // 2,
                column=index % 2,
                sticky="ew",
                padx=(0, 8) if index % 2 == 0 else (8, 0),
                pady=5,
            )
            ctk.CTkLabel(
                cell,
                text=label,
                font=font(12),
                text_color=COLORS["muted"],
                anchor="w",
            ).pack(fill="x")
            value_label = ctk.CTkLabel(
                cell,
                text=str(value),
                font=font(14),
                text_color=COLORS["text"],
                anchor="w",
                wraplength=124,
                justify="left",
            )
            value_label.pack(fill="x", pady=(2, 0))
            if label == "分辨率":
                self.dimension_label = value_label
        self.url_box.configure(state="normal")
        self.url_box.delete(0, "end")
        self.url_box.insert(0, entry["url"])
        self.url_box.configure(state="readonly")
        self.markdown_box.configure(state="normal")
        self.markdown_box.delete(0, "end")
        self.markdown_box.insert(0, format_links([entry], "markdown"))
        self.markdown_box.configure(state="readonly")
        self._set_preview_loading()
        self._preview_request_id += 1
        request_id = self._preview_request_id
        threading.Thread(
            target=self._load_preview,
            args=(entry, request_id),
            name="FlashPicPreview",
            daemon=True,
        ).start()

    def _set_preview_loading(self):
        self._preview_source = None
        self._preview_image = None
        self.zoom_label.configure(text="…")
        self.preview.configure(image="", text="正在加载预览…")

    def _load_preview(self, entry, request_id):
        import requests  # deferred: keep startup imports lean

        try:
            response = requests.get(entry["url"], timeout=20)
            response.raise_for_status()
            image = Image.open(io.BytesIO(response.content))
            image.load()
            self.app.dispatcher.post(self._apply_preview, image, request_id)
        except Exception:
            self.app.dispatcher.post(self._preview_failed, request_id)

    def _apply_preview(self, image, request_id):
        if request_id != self._preview_request_id:
            return
        self._preview_source = image
        if self.dimension_label is not None:
            self.dimension_label.configure(text=f"{image.width} × {image.height}")
        self._render_preview()

    def _on_preview_resize(self, event):
        if self._preview_source is not None and event.width > 20 and event.height > 20:
            self._render_preview()

    def _render_preview(self):
        if self._preview_source is None:
            return
        width = max(40, self.preview.winfo_width() - 32)
        height = max(40, self.preview.winfo_height() - 32)
        fitted = self._preview_source.copy()
        fitted.thumbnail((width, height), Image.Resampling.LANCZOS)
        self._preview_image = ctk.CTkImage(light_image=fitted, size=fitted.size)
        self.preview.configure(image=self._preview_image, text="")
        percent = round(fitted.width / max(1, self._preview_source.width) * 100)
        self.zoom_label.configure(text=f"{percent}%")

    def _preview_failed(self, request_id):
        if request_id != self._preview_request_id:
            return
        self.zoom_label.configure(text="—")
        self.preview.configure(image="", text="预览加载失败\n可复制链接在浏览器中查看")
