import customtkinter as ctk
from tkinterdnd2 import DND_FILES

from ..components import (
    DashedDropZone,
    SegmentedControl,
    StatusPill,
    card,
    checkbox,
    clear_children,
    icon_button,
    icon_image,
    icon_label,
    link_button,
    option_menu,
    page_scroll,
    primary_button,
    secondary_button,
)
from ..formatting import format_links
from ..imaging import thumb_picture
from ..theme import COLORS, display_font, font, mono_font


FORMAT_LABELS = {
    "url": "直链 URL",
    "markdown": "Markdown",
    "html": "HTML",
    "bbcode": "BBCode",
}


def _shorten(value, limit):
    value = str(value or "")
    return value if len(value) <= limit else value[: limit - 1] + "…"


def _short_time(value):
    text = str(value or "")
    if len(text) >= 16 and text[4] == "-" and text[7] == "-":
        return text[5:16]
    return _shorten(text, 12)


class WorkspacePage(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color=COLORS["background"])
        self.app = app
        self.provider_var = ctk.StringVar(value=app.settings["provider"])
        self.format_var = ctk.StringVar(value=app.settings["copy_format"])
        self.auto_copy_var = ctk.BooleanVar(value=app.settings["auto_copy"])
        self.result_format_var = ctk.StringVar(value=FORMAT_LABELS[app.settings["copy_format"]])
        self.status_var = ctk.StringVar(value="就绪 · 可拖拽、粘贴或选择图片")
        self.result_entries = []
        self._images = []
        self._status_job = None
        self._build()
        self.status_var.trace_add("write", self._status_changed)
        self.refresh_recent()

    def _build(self):
        scroll = page_scroll(self)
        scroll.pack(fill="both", expand=True)

        config = card(scroll)
        config.pack(fill="x", padx=32, pady=(32, 24))
        config_row = ctk.CTkFrame(config, fg_color="transparent")
        config_row.pack(fill="x", padx=16, pady=12)
        ctk.CTkLabel(
            config_row,
            text="上传服务",
            font=font(12, "medium"),
            text_color=COLORS["muted"],
        ).pack(side="left")
        option_menu(
            config_row,
            self.provider_var,
            ["bm.md", "freeimage.host"],
            command=self._provider_changed,
            width=136,
            height=34,
        ).pack(side="left", padx=(8, 0))
        hint = ctk.CTkFrame(config_row, fg_color="transparent")
        hint.pack(side="left", padx=(24, 0))
        icon_label(hint, "bolt", size=16, color=COLORS["brand_dark"]).pack(side="left")
        ctk.CTkLabel(
            hint,
            text="免登录即传即用 · 支持多图并发上传",
            font=font(12),
            text_color=COLORS["muted"],
        ).pack(side="left", padx=(4, 0))
        checkbox(
            config_row,
            "上传后自动复制直链",
            variable=self.auto_copy_var,
            command=self._auto_copy_changed,
            font=font(14),
        ).pack(side="right")

        self.drop_zone = DashedDropZone(scroll, height=300)
        self.drop_zone.pack(fill="x", padx=32)
        for widget in (self.drop_zone, self.drop_zone.canvas):
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<Drop>>", self._on_drop)
        self.drop_zone.canvas.bind("<Button-1>", lambda _event: self.app.choose_files())

        icon_tile = ctk.CTkFrame(
            self.drop_zone,
            width=64,
            height=64,
            fg_color=COLORS["brand_soft"],
            corner_radius=16,
        )
        icon_tile.pack(pady=(36, 14))
        icon_tile.pack_propagate(False)
        icon_label(
            icon_tile,
            "add_photo_alternate",
            size=38,
            color=COLORS["brand_dark"],
        ).pack(expand=True)
        ctk.CTkLabel(
            self.drop_zone,
            text="拖拽图片到此处，或 Ctrl + V 粘贴截图",
            font=display_font(24, "semibold"),
            text_color=COLORS["text"],
            wraplength=720,
            justify="center",
        ).pack(padx=24)
        ctk.CTkLabel(
            self.drop_zone,
            text="免登录即传即用，支持 PNG、JPG、GIF、WebP 批量多选，单文件最大 20 MB。",
            font=font(14),
            text_color=COLORS["muted"],
            wraplength=700,
            justify="center",
        ).pack(padx=24, pady=(6, 16))
        actions = ctk.CTkFrame(self.drop_zone, fg_color="transparent")
        actions.pack()
        upload_image = ctk.CTkImage(
            light_image=icon_image("cloud_upload", 18, "#FFFFFF"), size=(18, 18)
        )
        choose_button = primary_button(
            actions,
            "选择图片并上传（可多选）",
            command=self.app.choose_files,
            width=252,
            height=40,
            image=upload_image,
            compound="left",
        )
        choose_button.pack(side="left")
        choose_button.icon_image = upload_image
        paste_image = ctk.CTkImage(
            light_image=icon_image("content_paste", 16, COLORS["muted"]), size=(16, 16)
        )
        paste_button = ctk.CTkButton(
            actions,
            text="Ctrl + V 粘贴即传",
            command=self.app.paste_upload,
            width=190,
            height=40,
            fg_color=COLORS["surface"],
            hover_color=COLORS["surface_strong"],
            border_width=1,
            border_color=COLORS["border"],
            text_color=COLORS["muted"],
            font=mono_font(12, "medium"),
            corner_radius=8,
            image=paste_image,
            compound="left",
        )
        paste_button.pack(side="left", padx=(12, 0))
        paste_button.icon_image = paste_image

        self.status_row = ctk.CTkFrame(scroll, fg_color="transparent")
        icon_label(self.status_row, "check", size=15, color=COLORS["brand_dark"]).pack(
            side="left", padx=(0, 6)
        )
        ctk.CTkLabel(
            self.status_row,
            textvariable=self.status_var,
            font=font(12),
            text_color=COLORS["muted"],
            anchor="w",
        ).pack(side="left")

        self.recent_section = ctk.CTkFrame(scroll, fg_color="transparent")
        self.recent_section.pack(fill="x", padx=32, pady=(24, 32))
        recent_header = ctk.CTkFrame(self.recent_section, fg_color="transparent")
        recent_header.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(
            recent_header,
            text="近期上传记录（本地暂存）",
            font=font(18, "semibold"),
            text_color=COLORS["text"],
        ).pack(side="left")
        self.manage_link = link_button(
            recent_header,
            "管理全部记录",
            command=lambda: self.app.show_page("history"),
            icon="arrow_forward",
        )
        self.manage_link.pack(side="right")
        self.recent_list = ctk.CTkFrame(self.recent_section, fg_color="transparent")
        self.recent_list.pack(fill="x")
        for column in range(3):
            self.recent_list.grid_columnconfigure(column, weight=1, uniform="recent")

        self.result_section = ctk.CTkFrame(scroll, fg_color="transparent")
        result_header = ctk.CTkFrame(self.result_section, fg_color="transparent")
        result_header.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(
            result_header,
            text="本次上传链接",
            font=font(18, "semibold"),
            text_color=COLORS["text"],
        ).pack(side="left")
        self.result_badge = StatusPill(result_header, "已完成 · 1 张")
        self.result_badge.pack(side="left", padx=(10, 0))
        link_button(
            result_header,
            "打开分享详情页",
            command=self._open_first_detail,
            icon="open_in_new",
        ).pack(side="right")

        self.result_card = card(self.result_section)
        self.result_card.pack(fill="x")
        self.result_content = ctk.CTkFrame(self.result_card, fg_color="transparent")
        self.result_content.pack(fill="x", padx=24, pady=24)
        self.result_content.grid_columnconfigure(0, weight=4, uniform="result")
        self.result_content.grid_columnconfigure(1, weight=8, uniform="result")

        preview = ctk.CTkFrame(self.result_content, fg_color="transparent")
        preview.grid(row=0, column=0, sticky="nsew", padx=(0, 24))
        self.result_thumb = ctk.CTkLabel(
            preview,
            text="IMG",
            width=112,
            height=80,
            fg_color=COLORS["surface"],
            corner_radius=12,
            font=mono_font(12, "medium"),
            text_color=COLORS["brand_dark"],
        )
        self.result_thumb.pack(side="left")
        preview_info = ctk.CTkFrame(preview, fg_color="transparent")
        preview_info.pack(side="left", fill="x", expand=True, padx=(12, 0))
        self.result_name = ctk.CTkLabel(
            preview_info,
            text="",
            font=font(16, "semibold"),
            text_color=COLORS["text"],
            anchor="w",
            wraplength=150,
            justify="left",
        )
        self.result_name.pack(fill="x")
        self.result_meta = ctk.CTkLabel(
            preview_info,
            text="",
            font=font(12),
            text_color=COLORS["muted"],
            anchor="w",
        )
        self.result_meta.pack(fill="x", pady=(4, 0))
        self.result_time = ctk.CTkLabel(
            preview_info,
            text="",
            font=font(12),
            text_color=COLORS["brand_dark"],
            anchor="w",
        )
        self.result_time.pack(fill="x", pady=(4, 0))

        output = ctk.CTkFrame(self.result_content, fg_color="transparent")
        output.grid(row=0, column=1, sticky="nsew")
        output_top = ctk.CTkFrame(output, fg_color="transparent")
        output_top.pack(fill="x")
        self.result_tabs = SegmentedControl(
            output_top,
            list(FORMAT_LABELS.values()),
            command=self._result_format_changed,
            variable=self.result_format_var,
            height=34,
            font_size=12,
        )
        self.result_tabs.pack(side="left")
        self.result_provider = ctk.CTkLabel(
            output_top,
            text="",
            font=font(12),
            text_color=COLORS["muted"],
        )
        self.result_provider.pack(side="right")

        output_row = ctk.CTkFrame(output, fg_color="transparent")
        output_row.pack(fill="x", pady=(10, 0))
        output_row.grid_columnconfigure(0, weight=1)
        self.result_output = ctk.CTkEntry(
            output_row,
            height=40,
            font=mono_font(12),
            fg_color=COLORS["surface"],
            text_color=COLORS["text"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=8,
            state="readonly",
        )
        self.result_output.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        copy_image = ctk.CTkImage(
            light_image=icon_image("content_copy", 16, "#FFFFFF"), size=(16, 16)
        )
        copy_button = primary_button(
            output_row,
            "复制链接",
            command=self._copy_current,
            width=112,
            height=40,
            image=copy_image,
            compound="left",
        )
        copy_button.grid(row=0, column=1)
        copy_button.icon_image = copy_image
        secondary_button(
            output_row,
            "复制 Markdown",
            command=self._copy_markdown,
            width=150,
            height=40,
        ).grid(row=0, column=2, padx=(8, 0))

    def _provider_changed(self, value):
        self.app.update_setting("provider", value)

    def _format_changed(self, value):
        self.app.update_setting("copy_format", value)

    def _auto_copy_changed(self):
        self.app.update_setting("auto_copy", self.auto_copy_var.get())

    def apply_settings(self):
        self.provider_var.set(self.app.settings["provider"])
        self.format_var.set(self.app.settings["copy_format"])
        self.auto_copy_var.set(self.app.settings["auto_copy"])
        label = FORMAT_LABELS[self.app.settings["copy_format"]]
        self.result_format_var.set(label)
        if hasattr(self, "result_tabs"):
            self.result_tabs.set(label)
            self._update_result_output()

    def _status_changed(self, *_args):
        if not self.status_row.winfo_manager():
            before = (
                self.result_section
                if self.result_section.winfo_manager()
                else self.recent_section
            )
            self.status_row.pack(fill="x", padx=32, pady=(10, 0), before=before)
        if self._status_job is not None:
            self.after_cancel(self._status_job)
        self._status_job = self.after(5000, self._hide_status)

    def _hide_status(self):
        self._status_job = None
        if not self.app.uploading:
            self.status_row.pack_forget()

    def _on_drop(self, event):
        paths = self.app.parse_dnd_paths(event.data)
        if paths:
            self.app.upload_files(paths)

    def show_results(self, entries):
        self.result_entries = entries
        if entries:
            if not self.result_section.winfo_manager():
                self.result_section.pack(
                    fill="x", padx=32, pady=(24, 0), before=self.recent_section
                )
            count = len(entries)
            self.result_badge.set_text(f"已完成 · {count} 张")
            first = entries[0]
            picture = thumb_picture(first.get("thumb"), 112, 80, radius=10)
            if picture:
                ctk_image = ctk.CTkImage(light_image=picture, size=(112, 80))
                self._images.append(ctk_image)
                self.result_thumb.configure(image=ctk_image, text="")
            else:
                self.result_thumb.configure(image="", text="IMG")
            name = first.get("name") or "未命名图片"
            self.result_name.configure(text=f"{name} 等 {count} 张" if count > 1 else name)
            self.result_meta.configure(
                text=f"{first.get('size', '')} · {first.get('service', 'bm.md')}"
            )
            self.result_time.configure(text=f"上传于 {first.get('time', '')}")
            self.result_provider.configure(text=f"节点：{first.get('service', 'bm.md')}")
        else:
            self.result_section.pack_forget()
        self._update_result_output()
        self.refresh_recent()

    def _update_result_output(self):
        self.result_output.configure(state="normal")
        self.result_output.delete(0, "end")
        if self.result_entries:
            key = next(
                key
                for key, label in FORMAT_LABELS.items()
                if label == self.result_format_var.get()
            )
            self.result_output.insert(0, format_links(self.result_entries, key).splitlines()[0])
        self.result_output.configure(state="readonly")

    def _result_format_changed(self, _value):
        self._update_result_output()

    def _copy_current(self):
        if not self.result_entries:
            self.app.show_toast("请先上传图片")
            return
        key = next(
            key
            for key, label in FORMAT_LABELS.items()
            if label == self.result_format_var.get()
        )
        self.app.copy_entries(self.result_entries, key)

    def _copy_markdown(self):
        if not self.result_entries:
            self.app.show_toast("请先上传图片")
            return
        self.app.copy_entries(self.result_entries, "markdown")

    def _open_first_detail(self):
        if not self.result_entries:
            self.app.show_toast("请先上传图片")
            return
        self.app.open_detail(self.result_entries[0])

    def refresh_recent(self):
        clear_children(self.recent_list)
        self._images.clear()
        entries = self.app.history_store.entries
        self.manage_link.configure(text=f"管理全部 {len(entries)} 条记录")
        self.manage_link.configure(width=170)
        if not entries:
            empty = card(self.recent_list)
            empty.grid(row=0, column=0, columnspan=3, sticky="ew")
            ctk.CTkLabel(
                empty,
                text="暂无本地暂存记录，上传后的图片链接会自动保存在此浏览器中。",
                font=font(13),
                text_color=COLORS["muted"],
            ).pack(side="left", padx=16, pady=16)
            link_button(
                empty,
                "立即上传",
                command=self.app.choose_files,
                icon="arrow_forward",
            ).pack(side="right", padx=12, pady=10)
            return
        for index, entry in enumerate(entries[:3]):
            item = card(self.recent_list)
            if index == 0:
                padx = (0, 16)
            elif index == 1:
                padx = (8, 8)
            else:
                padx = (16, 0)
            item.grid(row=0, column=index, sticky="nsew", padx=padx)
            row = ctk.CTkFrame(item, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=16)
            row.grid_columnconfigure(1, weight=1)
            picture = thumb_picture(entry.get("thumb"), 56, 56, radius=8)
            if picture:
                ctk_image = ctk.CTkImage(light_image=picture, size=(56, 56))
                self._images.append(ctk_image)
                thumb = ctk.CTkLabel(
                    row,
                    image=ctk_image,
                    text="",
                    width=56,
                    height=56,
                    corner_radius=8,
                    border_width=1,
                    border_color=COLORS["border"],
                )
            else:
                thumb = ctk.CTkLabel(
                    row,
                    text="GIF" if entry.get("name", "").lower().endswith(".gif") else "IMG",
                    width=56,
                    height=56,
                    fg_color=COLORS["surface"],
                    text_color=COLORS["brand_dark"],
                    corner_radius=8,
                    border_width=1,
                    border_color=COLORS["border"],
                    font=mono_font(12, "medium"),
                )
            thumb.grid(row=0, column=0, sticky="w")
            info = ctk.CTkFrame(row, fg_color="transparent")
            info.grid(row=0, column=1, sticky="ew", padx=(12, 8))
            ctk.CTkLabel(
                info,
                text=_shorten(entry.get("name") or "未命名图片", 18),
                anchor="w",
                font=font(14, "semibold"),
                text_color=COLORS["text"],
            ).pack(fill="x")
            ctk.CTkLabel(
                info,
                text=f"{entry.get('size', '')} · {entry.get('service', 'bm.md')}",
                anchor="w",
                font=font(12),
                text_color=COLORS["muted"],
            ).pack(fill="x", pady=(2, 0))
            ctk.CTkLabel(
                info,
                text=_short_time(entry.get("time", "")),
                anchor="w",
                font=font(12),
                text_color=COLORS["muted"],
            ).pack(fill="x", pady=(2, 0))
            icon_button(
                row,
                "content_copy",
                command=lambda e=entry: self.app.copy_entry(e),
                size=32,
                icon_size=16,
                color=COLORS["muted"],
            ).grid(row=0, column=2, sticky="e")
