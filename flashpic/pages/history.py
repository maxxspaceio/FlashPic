import re

import customtkinter as ctk

from ..components import (
    SegmentedControl,
    card,
    checkbox,
    chip,
    clear_children,
    danger_button,
    icon_button,
    icon_image,
    icon_label,
    page_scroll,
    primary_button,
    secondary_button,
    surface_button,
)
from ..imaging import thumb_picture
from ..theme import COLORS, display_font, font, mono_font


PROVIDER_LABELS = {"全部节点": "all", "bm.md": "bm.md", "freeimage.host": "freeimage.host"}
VIEW_LABELS = {"列表": "table", "网格": "grid"}


def filter_history(entries, query="", provider="all"):
    query = (query or "").strip().casefold()
    provider = provider or "all"
    filtered = []
    for entry in entries:
        if provider != "all" and entry.get("service", "bm.md") != provider:
            continue
        haystack = " ".join(
            str(entry.get(key, "")) for key in ("name", "url", "service")
        ).casefold()
        if query and query not in haystack:
            continue
        filtered.append(entry)
    return filtered


def _shorten(value, limit):
    value = str(value or "")
    return value if len(value) <= limit else value[: limit - 1] + "…"


def _short_time(value):
    text = str(value or "")
    if len(text) >= 16 and text[4] == "-" and text[7] == "-":
        return text[5:16]
    return _shorten(text, 12)


def _entry_bytes(entry):
    match = re.match(r"([\d.]+)\s*(B|KB|MB|GB)", str(entry.get("size", "")).strip().upper())
    if not match:
        return 0
    amount, unit = match.groups()
    factor = {"B": 1, "KB": 1024, "MB": 1024**2, "GB": 1024**3}[unit]
    try:
        return int(float(amount) * factor)
    except ValueError:
        return 0


def _total_size(entries):
    total = sum(_entry_bytes(entry) for entry in entries)
    if total <= 0:
        return "0 B"
    for unit, factor in (("GB", 1024**3), ("MB", 1024**2), ("KB", 1024)):
        if total >= factor:
            return f"{total / factor:.1f} {unit}"
    return f"{total} B"


class HistoryPage(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color=COLORS["background"])
        self.app = app
        self.selected_urls = set()
        self._images = []
        self._rows = {}
        self._visible_entries = []
        self.query_var = ctk.StringVar()
        self.provider_var = ctk.StringVar(value="全部节点")
        self.view_var = ctk.StringVar(value="列表")
        self.select_all_var = ctk.BooleanVar(value=False)
        self._build()
        self.refresh()

    def _build(self):
        scroll = page_scroll(self)
        scroll.pack(fill="both", expand=True)

        heading_row = ctk.CTkFrame(scroll, fg_color="transparent")
        heading_row.pack(fill="x", padx=32, pady=(32, 20))
        heading = ctk.CTkFrame(heading_row, fg_color="transparent")
        heading.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            heading,
            text="本地上传历史",
            font=display_font(24, "semibold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x")
        self.subtitle = ctk.CTkLabel(
            heading,
            text="",
            font=font(14),
            text_color=COLORS["muted"],
            anchor="w",
            justify="left",
            wraplength=640,
        )
        self.subtitle.pack(fill="x", pady=(4, 0))
        add_image = ctk.CTkImage(
            light_image=icon_image("add", 18, "#FFFFFF"), size=(18, 18)
        )
        upload_button = primary_button(
            heading_row,
            "继续上传图片",
            command=lambda: self.app.show_page("workspace"),
            width=148,
            height=40,
            image=add_image,
            compound="left",
        )
        upload_button.pack(side="right", padx=(16, 0))
        upload_button.icon_image = add_image

        self.stats = ctk.CTkFrame(scroll, fg_color="transparent")
        self.stats.pack(fill="x", padx=32, pady=(0, 20))
        for column in range(3):
            self.stats.grid_columnconfigure(column, weight=1, uniform="stats")
        self.stat_total = self._stat(
            self.stats, 0, "当前有效暂存", "0 张", "photo_library", tile_soft=True
        )
        self.stat_size = self._stat(
            self.stats, 1, "累计上传体积", "0 B", "hard_drive"
        )
        self.stat_node = self._stat(
            self.stats,
            2,
            "当前默认节点",
            "bm.md",
            "dns",
            value_color=COLORS["brand_dark"],
            tile_soft=True,
        )

        self.toolbar = card(scroll)
        self.toolbar.pack(fill="x", padx=32, pady=(0, 20))
        row = ctk.CTkFrame(self.toolbar, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=12)

        left = ctk.CTkFrame(row, fg_color="transparent")
        left.pack(side="left")
        search_box = ctk.CTkFrame(
            left,
            fg_color=COLORS["surface"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
            height=36,
            width=210,
        )
        search_box.pack(side="left")
        search_box.pack_propagate(False)
        icon_label(search_box, "search", size=17, color=COLORS["outline"]).pack(
            side="left", padx=(10, 6)
        )
        self.search_entry = ctk.CTkEntry(
            search_box,
            placeholder_text="搜索文件名或节点…",
            placeholder_text_color=COLORS["outline"],
            width=150,
            height=30,
            font=font(13),
            fg_color="transparent",
            border_width=0,
        )
        self.search_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.search_entry.bind("<KeyRelease>", self._search_changed)

        self.provider_filter = SegmentedControl(
            left,
            list(PROVIDER_LABELS),
            command=lambda _value: self.refresh(),
            variable=self.provider_var,
            width=250,
            height=36,
            font_size=11,
        )
        self.provider_filter.pack(side="left", padx=(10, 0))

        right = ctk.CTkFrame(row, fg_color="transparent")
        right.pack(side="right")
        self.bulk_frame = ctk.CTkFrame(right, fg_color="transparent")
        self.bulk_frame.grid(row=0, column=0, sticky="e")
        self.copy_selected_button = secondary_button(
            self.bulk_frame,
            "批量复制 Markdown (0)",
            command=self._copy_selected,
            width=164,
            height=36,
            font=font(12, "medium"),
        )
        self.copy_selected_button.pack(side="left")
        danger_button(
            self.bulk_frame,
            "清空记录",
            command=self._clear_all,
            width=84,
            height=36,
            font=font(12, "medium"),
            fg_color="transparent",
            hover_color=COLORS["danger_soft"],
        ).pack(side="left", padx=(4, 0))
        self.view_toggle = SegmentedControl(
            right,
            list(VIEW_LABELS),
            command=lambda _value: self.refresh(),
            variable=self.view_var,
            width=96,
            height=36,
            font_size=11,
        )
        self.view_toggle.grid(row=0, column=1, padx=(10, 0))

        self.list_container = ctk.CTkFrame(scroll, fg_color="transparent")
        self.list_container.pack(fill="x", padx=32, pady=(0, 32))

    def _stat(self, parent, column, label, value, icon, value_color=None, tile_soft=False):
        frame = card(parent, corner_radius=12)
        frame.grid(
            row=0,
            column=column,
            sticky="nsew",
            padx=(0, 12) if column == 0 else (12, 0) if column == 2 else 12,
        )
        inner = ctk.CTkFrame(frame, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=14)
        info = ctk.CTkFrame(inner, fg_color="transparent")
        info.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            info,
            text=label,
            font=font(12, "medium"),
            text_color=COLORS["muted"],
            anchor="w",
        ).pack(fill="x")
        value_label = ctk.CTkLabel(
            info,
            text=value,
            font=display_font(24, "semibold"),
            text_color=value_color or COLORS["text"],
            anchor="w",
        )
        value_label.pack(fill="x", pady=(2, 0))
        tile = ctk.CTkFrame(
            inner,
            width=40,
            height=40,
            fg_color=COLORS["brand_soft"] if tile_soft else COLORS["surface"],
            corner_radius=8,
        )
        tile.pack(side="right")
        tile.pack_propagate(False)
        icon_label(
            tile,
            icon,
            size=20,
            color=COLORS["brand_dark"] if tile_soft else COLORS["muted"],
        ).pack(expand=True)
        return value_label

    def refresh(self):
        entries = self.app.history_store.entries
        self.selected_urls.intersection_update(entry["url"] for entry in entries)
        self.stat_total.configure(text=f"{len(entries)} 张")
        self.stat_size.configure(text=_total_size(entries))
        self.stat_node.configure(text=self.app.settings.get("provider", "bm.md"))
        grid_view = VIEW_LABELS[self.view_var.get()] == "grid"
        self.subtitle.configure(
            text=(
                "直观浏览已上传的图片缩略图，点击预览即可查看详情。"
                if grid_view
                else "双击任意行即可复制图片直链，或勾选多张图片批量导出 Markdown。"
            )
        )
        if grid_view:
            self.stats.pack_forget()
            self.bulk_frame.grid_remove()
        else:
            if not self.stats.winfo_manager():
                self.stats.pack(
                    fill="x", padx=32, pady=(0, 20), before=self.toolbar
                )
            self.bulk_frame.grid()
        visible = filter_history(
            entries,
            self.query_var.get(),
            PROVIDER_LABELS[self.provider_var.get()],
        )
        self._visible_entries = visible
        clear_children(self.list_container)
        self._images.clear()
        self._rows.clear()
        if not visible:
            self._show_empty(bool(entries))
        elif grid_view:
            self._render_grid(visible)
        else:
            self._render_table(visible)
        self._update_selection_ui()

    def _show_empty(self, filtered):
        empty = ctk.CTkFrame(self.list_container, fg_color="transparent")
        empty.pack(pady=72)
        icon_label(empty, "photo_library", size=40, color=COLORS["border"]).pack()
        ctk.CTkLabel(
            empty,
            text="没有匹配的记录" if filtered else "暂无上传记录",
            font=font(16, "semibold"),
            text_color=COLORS["muted"],
        ).pack(pady=(12, 4))
        ctk.CTkLabel(
            empty,
            text="请调整搜索或筛选条件" if filtered else "上传后的图片链接会自动保存在这里",
            font=font(13),
            text_color=COLORS["outline"],
        ).pack()

    def _thumb(self, parent, entry, size=40):
        picture = thumb_picture(entry.get("thumb"), size, size, radius=6)
        if picture is None:
            return ctk.CTkLabel(
                parent,
                text="GIF" if entry.get("name", "").lower().endswith(".gif") else "IMG",
                width=size,
                height=size,
                fg_color=COLORS["surface"],
                text_color=COLORS["brand_dark"],
                corner_radius=6,
                border_width=1,
                border_color=COLORS["border"],
                font=font(10, "semibold"),
            )
        ctk_image = ctk.CTkImage(light_image=picture, size=(size, size))
        self._images.append(ctk_image)
        return ctk.CTkLabel(
            parent,
            image=ctk_image,
            text="",
            corner_radius=6,
            border_width=1,
            border_color=COLORS["border"],
        )

    def _checkbox(self, parent, entry):
        variable = ctk.BooleanVar(value=entry["url"] in self.selected_urls)

        def changed():
            if variable.get():
                self.selected_urls.add(entry["url"])
            else:
                self.selected_urls.discard(entry["url"])
            row = self._rows.get(entry["url"])
            if row is not None:
                row.configure(
                    fg_color=COLORS["surface"] if variable.get() else COLORS["card"]
                )
            self._update_selection_ui()

        return checkbox(
            parent,
            text="",
            variable=variable,
            command=changed,
            width=24,
        )

    def _service_chip(self, parent, entry):
        service = entry.get("service", "bm.md")
        return chip(
            parent,
            service,
            kind="success" if service == "bm.md" else "neutral",
        )

    def _configure_columns(self, frame):
        for column, weight, minsize in (
            (0, 0, 44),
            (1, 1, 210),
            (2, 0, 96),
            (3, 0, 84),
            (4, 0, 80),
            (5, 0, 168),
            (6, 0, 108),
        ):
            frame.grid_columnconfigure(column, weight=weight, minsize=minsize)

    def _render_table(self, entries):
        table = card(self.list_container, corner_radius=16)
        table.pack(fill="x")

        header = ctk.CTkFrame(table, fg_color=COLORS["surface"], corner_radius=16)
        header.pack(fill="x")
        self._configure_columns(header)
        header_check = checkbox(
            header,
            text="",
            variable=self.select_all_var,
            command=self._toggle_all,
            width=24,
        )
        header_check.grid(row=0, column=0, padx=10, pady=10)
        for text, column, anchor in (
            ("预览与文件名", 1, "w"),
            ("上传时间", 2, "w"),
            ("服务", 3, "w"),
            ("大小", 4, "w"),
            ("直链", 5, "w"),
            ("操作", 6, "e"),
        ):
            ctk.CTkLabel(
                header,
                text=text,
                font=font(12, "medium"),
                text_color=COLORS["muted"],
                anchor=anchor,
            ).grid(row=0, column=column, sticky="ew", padx=10, pady=12)
        ctk.CTkFrame(table, fg_color=COLORS["border"], height=1).pack(fill="x")

        for index, entry in enumerate(entries):
            row = ctk.CTkFrame(
                table,
                fg_color=(
                    COLORS["surface"]
                    if entry["url"] in self.selected_urls
                    else COLORS["card"]
                ),
                corner_radius=0,
            )
            row.pack(fill="x")
            self._configure_columns(row)
            self._rows[entry["url"]] = row

            self._checkbox(row, entry).grid(row=0, column=0, padx=10, pady=12)
            file_cell = ctk.CTkFrame(row, fg_color="transparent")
            file_cell.grid(row=0, column=1, sticky="ew", padx=10, pady=12)
            file_cell.grid_columnconfigure(1, weight=1)
            thumb = self._thumb(file_cell, entry)
            thumb.grid(row=0, column=0)
            name = ctk.CTkLabel(
                file_cell,
                text=_shorten(entry.get("name") or "未命名图片", 24),
                anchor="w",
                font=font(14, "semibold"),
                text_color=COLORS["text"],
            )
            name.grid(row=0, column=1, sticky="ew", padx=(10, 0))
            time_label = ctk.CTkLabel(
                row,
                text=_short_time(entry.get("time", "")),
                anchor="w",
                font=font(12),
                text_color=COLORS["muted"],
            )
            time_label.grid(row=0, column=2, sticky="ew", padx=10)
            self._service_chip(row, entry).grid(row=0, column=3, sticky="w", padx=10)
            size_label = ctk.CTkLabel(
                row,
                text=entry.get("size", ""),
                anchor="w",
                font=font(14),
                text_color=COLORS["muted"],
            )
            size_label.grid(row=0, column=4, sticky="ew", padx=10)
            url_label = ctk.CTkLabel(
                row,
                text=_shorten(entry["url"], 21),
                anchor="w",
                font=mono_font(12),
                text_color=COLORS["brand_dark"],
            )
            url_label.grid(row=0, column=5, sticky="ew", padx=10)

            actions = ctk.CTkFrame(row, fg_color="transparent")
            actions.grid(row=0, column=6, sticky="e", padx=10)
            icon_button(
                actions,
                "visibility",
                command=lambda e=entry: self.app.open_detail(e),
                size=30,
                icon_size=16,
                border_width=0,
                fg_color="transparent",
            ).pack(side="left")
            icon_button(
                actions,
                "content_copy",
                command=lambda e=entry: self.app.copy_entry(e),
                size=30,
                icon_size=16,
                border_width=0,
                fg_color="transparent",
            ).pack(side="left", padx=3)
            icon_button(
                actions,
                "delete",
                command=lambda e=entry: self.app.delete_history([e["url"]]),
                size=30,
                icon_size=16,
                border_width=0,
                fg_color="transparent",
                hover_color=COLORS["danger_soft"],
            ).pack(side="left")

            for widget in (row, file_cell, thumb, name, time_label, size_label, url_label):
                widget.bind(
                    "<Double-Button-1>",
                    lambda _event, e=entry: self.app.copy_entries([e], "url"),
                )
            if index < len(entries) - 1:
                ctk.CTkFrame(table, fg_color=COLORS["border"], height=1).pack(
                    fill="x"
                )
        self._update_selection_ui()

    def _render_grid(self, entries):
        grid = ctk.CTkFrame(self.list_container, fg_color="transparent")
        grid.pack(fill="x")
        for column in range(3):
            grid.grid_columnconfigure(column, weight=1, uniform="cards")
        for index, entry in enumerate(entries):
            item = card(grid, corner_radius=16)
            item.grid(
                row=index // 3,
                column=index % 3,
                sticky="nsew",
                padx=(0, 8) if index % 3 == 0 else (8, 0) if index % 3 == 2 else 8,
                pady=(0, 16),
            )
            preview = ctk.CTkFrame(
                item,
                fg_color=COLORS["surface"],
                corner_radius=10,
                border_width=1,
                border_color=COLORS["border"],
                height=176,
            )
            preview.pack(fill="x", padx=16, pady=(16, 12))
            preview.pack_propagate(False)
            picture = thumb_picture(entry.get("thumb"), 262, 176, radius=10)
            if picture:
                ctk_image = ctk.CTkImage(light_image=picture, size=(262, 176))
                self._images.append(ctk_image)
                viewer = ctk.CTkLabel(preview, image=ctk_image, text="")
                viewer.pack(fill="both", expand=True)
            else:
                viewer = ctk.CTkLabel(
                    preview,
                    text="GIF" if entry.get("name", "").lower().endswith(".gif") else "IMG",
                    font=font(12, "semibold"),
                    text_color=COLORS["brand_dark"],
                )
                viewer.pack(fill="both", expand=True)

            info = ctk.CTkFrame(item, fg_color="transparent")
            info.pack(fill="x", padx=16)
            name_row = ctk.CTkFrame(info, fg_color="transparent")
            name_row.pack(fill="x")
            ctk.CTkLabel(
                name_row,
                text=_shorten(entry.get("name") or "未命名图片", 22),
                anchor="w",
                font=font(14, "semibold"),
                text_color=COLORS["text"],
            ).pack(side="left", fill="x", expand=True)
            service = entry.get("service", "bm.md")
            chip(
                name_row,
                service,
                kind="success" if service == "bm.md" else "neutral",
            ).pack(side="right", padx=(8, 0))
            ctk.CTkLabel(
                info,
                text=f"{entry.get('size', '')} · {_short_time(entry.get('time', ''))}",
                anchor="w",
                font=font(12),
                text_color=COLORS["muted"],
            ).pack(fill="x", pady=(3, 0))

            ctk.CTkFrame(item, fg_color=COLORS["border"], height=1).pack(
                fill="x", pady=(14, 0)
            )
            footer = ctk.CTkFrame(item, fg_color="transparent")
            footer.pack(fill="x", padx=16, pady=(10, 14))
            footer.grid_columnconfigure(0, weight=1, uniform="grid-actions")
            footer.grid_columnconfigure(1, weight=1, uniform="grid-actions")
            copy_icon = ctk.CTkImage(
                light_image=icon_image("content_copy", 13, COLORS["brand_soft_text"]),
                size=(13, 13),
            )
            copy_button = secondary_button(
                footer,
                "复制链接",
                command=lambda e=entry: self.app.copy_entries([e], "url"),
                height=32,
                font=font(12, "medium"),
                image=copy_icon,
                compound="left",
            )
            copy_button.grid(row=0, column=0, sticky="ew", padx=(0, 4))
            copy_button.icon_image = copy_icon
            surface_button(
                footer,
                "Markdown",
                command=lambda e=entry: self.app.copy_entries([e], "markdown"),
                height=32,
                font=font(12, "medium"),
            ).grid(row=0, column=1, sticky="ew", padx=4)
            icon_button(
                footer,
                "delete",
                command=lambda e=entry: self.app.delete_history([e["url"]]),
                size=32,
                icon_size=16,
                border_width=0,
                fg_color="transparent",
                hover_color=COLORS["danger_soft"],
            ).grid(row=0, column=2, sticky="e", padx=(4, 0))

            for widget in (preview, viewer):
                widget.bind("<Button-1>", lambda _event, e=entry: self.app.open_detail(e))
                try:
                    widget.configure(cursor="hand2")
                except Exception:
                    pass
        self._update_selection_ui()

    def _search_changed(self, _event=None):
        self.query_var.set(self.search_entry.get())
        self.refresh()

    def _toggle_all(self):
        if self.select_all_var.get():
            for entry in self._visible_entries:
                self.selected_urls.add(entry["url"])
        else:
            self.selected_urls.clear()
        self.refresh()

    def _update_selection_ui(self):
        count = len(self.selected_urls)
        self.copy_selected_button.configure(
            text=f"批量复制 Markdown ({count})",
            fg_color=COLORS["brand_soft"] if count else COLORS["surface"],
            text_color=(
                COLORS["brand_soft_text"] if count else COLORS["outline"]
            ),
            hover_color=COLORS["surface_strong"],
        )
        all_selected = bool(self._visible_entries) and all(
            entry["url"] in self.selected_urls for entry in self._visible_entries
        )
        self.select_all_var.set(all_selected)

    def _copy_selected(self):
        entries = [
            entry
            for entry in self.app.history_store.entries
            if entry["url"] in self.selected_urls
        ]
        if not entries:
            self.app.show_toast("请先勾选要复制的记录")
            return
        self.app.copy_entries(entries, "markdown")

    def _clear_all(self):
        entries = self.app.history_store.entries
        if not entries:
            self.app.show_toast("暂无可清空的记录")
            return
        self.app.delete_history([entry["url"] for entry in entries])
