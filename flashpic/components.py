import tkinter as tk

import customtkinter as ctk

from .theme import (
    COLORS,
    chrome_icon,
    display_font,
    font,
    icon_font,
    icon_image,
    icon_text,
)


def _natural_width(text, icon=False):
    units = sum(14 if ord(char) > 127 else 7 for char in text)
    return units + (26 if icon else 0) + 12


def card(parent, **kwargs):
    options = {
        "fg_color": COLORS["card"],
        "corner_radius": 16,
        "border_width": 1,
        "border_color": COLORS["border"],
    }
    options.update(kwargs)
    return ctk.CTkFrame(parent, **options)


def primary_button(parent, text, command=None, **kwargs):
    options = {
        "text": text,
        "command": command,
        "fg_color": COLORS["brand_dark"],
        "hover_color": COLORS["brand_container"],
        "text_color": "#FFFFFF",
        "corner_radius": 8,
        "height": 40,
        "font": font(14, "medium"),
    }
    options.update(kwargs)
    return ctk.CTkButton(parent, **options)


def secondary_button(parent, text, command=None, **kwargs):
    options = {
        "text": text,
        "command": command,
        "fg_color": COLORS["brand_soft"],
        "hover_color": "#A8DED0",
        "text_color": COLORS["brand_soft_text"],
        "border_width": 0,
        "corner_radius": 8,
        "height": 40,
        "font": font(14, "medium"),
    }
    options.update(kwargs)
    return ctk.CTkButton(parent, **options)


def quiet_button(parent, text, command=None, **kwargs):
    options = {
        "text": text,
        "command": command,
        "fg_color": "transparent",
        "hover_color": COLORS["surface_strong"],
        "text_color": COLORS["muted"],
        "border_width": 0,
        "corner_radius": 6,
        "height": 34,
        "font": font(14, "medium"),
    }
    options.update(kwargs)
    return ctk.CTkButton(parent, **options)


def surface_button(parent, text, command=None, **kwargs):
    options = {
        "text": text,
        "command": command,
        "fg_color": COLORS["surface"],
        "hover_color": COLORS["surface_strong"],
        "text_color": COLORS["text"],
        "border_width": 0,
        "corner_radius": 8,
        "height": 32,
        "font": font(12, "medium"),
    }
    options.update(kwargs)
    return ctk.CTkButton(parent, **options)


def outline_button(parent, text, command=None, **kwargs):
    options = {
        "text": text,
        "command": command,
        "fg_color": COLORS["card"],
        "hover_color": COLORS["surface"],
        "text_color": COLORS["muted"],
        "border_width": 1,
        "border_color": COLORS["border"],
        "corner_radius": 8,
        "height": 32,
        "font": font(12, "medium"),
    }
    options.update(kwargs)
    return ctk.CTkButton(parent, **options)


def danger_button(parent, text, command=None, **kwargs):
    options = {
        "text": text,
        "command": command,
        "fg_color": COLORS["danger_soft"],
        "hover_color": "#F7C4BE",
        "text_color": COLORS["danger_text"],
        "corner_radius": 8,
        "height": 40,
        "font": font(14, "medium"),
    }
    options.update(kwargs)
    return ctk.CTkButton(parent, **options)


def link_button(parent, text, command=None, icon=None, **kwargs):
    options = {
        "text": text,
        "command": command,
        "fg_color": "transparent",
        "hover_color": COLORS["surface"],
        "text_color": COLORS["brand_dark"],
        "border_width": 0,
        "corner_radius": 6,
        "height": 30,
        "width": _natural_width(text, icon is not None),
        "font": font(14, "medium"),
    }
    if icon:
        image = ctk.CTkImage(light_image=icon_image(icon, 16, COLORS["brand_dark"]), size=(16, 16))
        options["image"] = image
        options["compound"] = "left"
        options["anchor"] = "center"
    options.update(kwargs)
    button = ctk.CTkButton(parent, **options)
    if icon:
        button.icon_image = image
    return button


def icon_button(parent, name, command=None, size=36, icon_size=18, color=None, **kwargs):
    color = color or COLORS["muted"]
    image = ctk.CTkImage(
        light_image=icon_image(name, icon_size, color), size=(icon_size, icon_size)
    )
    options = {
        "text": "",
        "image": image,
        "command": command,
        "width": size,
        "height": size,
        "fg_color": COLORS["card"],
        "hover_color": COLORS["surface"],
        "text_color": color,
        "border_width": 1,
        "border_color": COLORS["border"],
        "corner_radius": 8,
    }
    options.update(kwargs)
    button = ctk.CTkButton(parent, **options)
    button.icon_image = image
    return button


class WindowControls(ctk.CTkFrame):
    def __init__(self, parent, app, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.app = app
        self._zoomed = None
        self._make("minimize", app.minimize_window, COLORS["surface_strong"], COLORS["muted"])
        self._max_button = self._make(
            "maximize", app.toggle_maximize, COLORS["surface_strong"], COLORS["muted"]
        )
        self._make("close", app.close_window, "#C42B1C", COLORS["danger"])
        self.set_zoomed(app.root.state() == "zoomed")
        app.register_window_controls(self)

    def _make(self, kind, command, hover_color, color):
        image = ctk.CTkImage(light_image=chrome_icon(kind, 16, color), size=(16, 16))
        button = ctk.CTkButton(
            self,
            text="",
            image=image,
            command=command,
            width=46,
            height=32,
            fg_color="transparent",
            hover_color=hover_color,
            corner_radius=0,
            border_width=0,
        )
        button.icon_image = image
        button.pack(side="left")
        if kind == "close":
            hover_image = ctk.CTkImage(
                light_image=chrome_icon("close", 16, "#FFFFFF"), size=(16, 16)
            )
            button._hover_icon = hover_image
            button.bind("<Enter>", lambda _e: button.configure(image=hover_image), add="+")
            button.bind("<Leave>", lambda _e: button.configure(image=image), add="+")
        return button

    def set_zoomed(self, zoomed):
        if zoomed == self._zoomed:
            return
        self._zoomed = zoomed
        image = ctk.CTkImage(
            light_image=chrome_icon(
                "restore" if zoomed else "maximize", 16, COLORS["muted"]
            ),
            size=(16, 16),
        )
        self._max_button.configure(image=image)
        self._max_button.icon_image = image


def enable_window_drag(app, *widgets, window=None, recursive=False):
    def bind_widget(widget, bind=True):
        if bind:
            widget._flashpic_drag_bound = True
            widget.bind(
                "<Button-1>",
                lambda event: app.window_drag_start(event, window=window),
                add="+",
            )
            widget.bind(
                "<B1-Motion>",
                lambda event: app.window_drag_move(event, window=window),
                add="+",
            )
            widget.bind(
                "<Double-Button-1>",
                lambda event: app.window_drag_toggle(event, window=window),
                add="+",
            )
        if recursive:
            children = list(widget.winfo_children())
            canvas = getattr(widget, "_canvas", None)
            if canvas is not None and canvas not in children:
                children.append(canvas)
            for child in children:
                bind_widget(child)

    for widget in widgets:
        bind_widget(widget, bind=not (recursive and widget is app.root))


def icon_label(parent, name, size=18, color=None, **kwargs):
    options = {
        "text": icon_text(name),
        "font": icon_font(size),
        "text_color": color or COLORS["muted"],
        "fg_color": "transparent",
    }
    options.update(kwargs)
    return ctk.CTkLabel(parent, **options)


def pill(parent, text, kind="neutral", **kwargs):
    if kind == "danger":
        fg_color, text_color = COLORS["danger_soft"], COLORS["danger_text"]
    elif kind == "success":
        fg_color, text_color = COLORS["brand_soft"], COLORS["brand_soft_text"]
    else:
        fg_color, text_color = COLORS["surface_strong"], COLORS["muted"]
    options = {
        "text": text,
        "font": font(12, "medium"),
        "text_color": text_color,
        "fg_color": fg_color,
        "corner_radius": 999,
        "height": 24,
        "padx": 10,
    }
    options.update(kwargs)
    return ctk.CTkLabel(parent, **options)


def chip(parent, text, kind="neutral", **kwargs):
    if kind == "success":
        fg_color, text_color = COLORS["brand_soft"], COLORS["brand_soft_text"]
    elif kind == "danger":
        fg_color, text_color = COLORS["danger_soft"], COLORS["danger_text"]
    else:
        fg_color, text_color = COLORS["surface_strong"], COLORS["muted"]
    options = {
        "text": text,
        "font": font(12, "medium"),
        "text_color": text_color,
        "fg_color": fg_color,
        "corner_radius": 6,
        "height": 22,
        "padx": 8,
    }
    options.update(kwargs)
    return ctk.CTkLabel(parent, **options)


class StatusPill(ctk.CTkFrame):
    def __init__(self, parent, text="", **kwargs):
        options = {
            "fg_color": COLORS["brand_soft"],
            "corner_radius": 999,
            "height": 24,
        }
        options.update(kwargs)
        super().__init__(parent, **options)
        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(padx=10, pady=3)
        dot = tk.Canvas(
            inner,
            width=6,
            height=6,
            bg=COLORS["brand_soft"],
            highlightthickness=0,
            bd=0,
        )
        dot.create_oval(0, 0, 6, 6, fill=COLORS["brand"], outline="")
        dot.pack(side="left", padx=(0, 6))
        self.text_label = ctk.CTkLabel(
            inner,
            text=text,
            font=font(12, "medium"),
            text_color=COLORS["brand_soft_text"],
            fg_color="transparent",
        )
        self.text_label.pack(side="left")

    def set_text(self, text):
        self.text_label.configure(text=text)


class NavLink(ctk.CTkFrame):
    def __init__(self, parent, icon, text, command, show_badge=False):
        super().__init__(parent, fg_color="transparent", corner_radius=8)
        self.command = command
        self.selected = False
        self._dot = None
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(padx=16, pady=6)
        self.icon_label = icon_label(row, icon, size=16, color=COLORS["muted"])
        self.icon_label.pack(side="left", padx=(0, 4))
        self.text_label = ctk.CTkLabel(
            row,
            text=text,
            font=font(14, "medium"),
            text_color=COLORS["muted"],
            fg_color="transparent",
        )
        self.text_label.pack(side="left")
        self.badge = None
        if show_badge:
            self.badge = ctk.CTkLabel(
                row,
                text="0",
                font=font(12, "medium"),
                text_color="#FFFFFF",
                fg_color=COLORS["brand_dark"],
                width=24,
                height=24,
                corner_radius=999,
            )
            self.badge.pack(side="left", padx=(8, 0))
        for widget in (self, row, self.icon_label, self.text_label):
            widget.bind("<Button-1>", self._clicked)
            widget.bind("<Enter>", self._entered)
            widget.bind("<Leave>", self._left)
            try:
                widget.configure(cursor="hand2")
            except tk.TclError:
                pass
        if self.badge is not None:
            self.badge.bind("<Button-1>", self._clicked)
            self.badge.bind("<Enter>", self._entered)
            self.badge.bind("<Leave>", self._left)

    def _clicked(self, _event=None):
        self.command()

    def _entered(self, _event=None):
        if not self.selected:
            self.configure(fg_color=COLORS["surface"])

    def _left(self, _event=None):
        if not self.selected:
            self.configure(fg_color="transparent")

    def set_selected(self, selected):
        self.selected = selected
        self.configure(fg_color=COLORS["brand_soft"] if selected else "transparent")
        color = COLORS["brand_soft_text"] if selected else COLORS["muted"]
        self.icon_label.configure(text_color=color)
        self.text_label.configure(text_color=color)

    def set_badge(self, text):
        if self.badge is None:
            return
        text = str(text)
        self.badge.configure(text=text, width=24 if len(text) < 3 else 32)


class SegmentedControl(ctk.CTkFrame):
    def __init__(
        self,
        parent,
        values,
        command=None,
        variable=None,
        height=36,
        font_size=12,
        equal=True,
        **kwargs,
    ):
        options = {
            "fg_color": COLORS["surface"],
            "corner_radius": 8,
            "border_width": 1,
            "border_color": COLORS["border"],
            "height": height,
        }
        options.update(kwargs)
        super().__init__(parent, **options)
        self._values = list(values)
        self._command = command
        self._variable = variable
        initial = variable.get() if variable is not None else self._values[0]
        if initial not in self._values:
            initial = self._values[0]
        self._selected = initial
        inner = ctk.CTkFrame(self, fg_color="transparent")
        if equal:
            inner.pack(fill="both", expand=True, padx=4, pady=4)
        else:
            inner.pack(padx=4, pady=4)
        for index, value in enumerate(self._values):
            if equal:
                inner.grid_columnconfigure(index, weight=1, uniform="segments")
            else:
                inner.grid_columnconfigure(index, weight=0)
            button = ctk.CTkButton(
                inner,
                text=str(value),
                command=lambda selected=value: self._select(selected),
                width=1 if equal else _natural_width(str(value)) + 20,
                height=max(24, height - 8),
                corner_radius=6,
                border_width=1,
                border_color=COLORS["surface"],
                fg_color=COLORS["surface"],
                hover_color=COLORS["surface_strong"],
                text_color=COLORS["muted"],
                font=font(font_size, "medium"),
            )
            button.grid(row=0, column=index, sticky="nsew", padx=(0, 1 if index < len(self._values) - 1 else 0))
            setattr(self, f"_button_{index}", button)
        if variable is not None:
            variable.set(initial)
        self._apply()

    def _select(self, value, notify=True):
        self._selected = value
        if self._variable is not None:
            self._variable.set(value)
        self._apply()
        if notify and self._command is not None:
            self._command(value)

    def _apply(self):
        for index, value in enumerate(self._values):
            button = getattr(self, f"_button_{index}")
            selected = value == self._selected
            button.configure(
                fg_color=COLORS["card"] if selected else COLORS["surface"],
                hover_color=COLORS["card"] if selected else COLORS["surface_strong"],
                border_color=COLORS["border"] if selected else COLORS["surface"],
                text_color=COLORS["brand_dark"] if selected else COLORS["muted"],
            )

    def get(self):
        return self._selected

    def set(self, value):
        if value in self._values:
            self._select(value, notify=False)


def checkbox(parent, text="", variable=None, command=None, **kwargs):
    options = {
        "text": text,
        "variable": variable,
        "command": command,
        "font": font(14),
        "text_color": COLORS["muted"],
        "fg_color": COLORS["brand_dark"],
        "hover_color": COLORS["brand"],
        "border_color": COLORS["outline"],
        "border_width": 1,
        "checkmark_color": "#FFFFFF",
        "checkbox_width": 18,
        "checkbox_height": 18,
        "corner_radius": 4,
        "width": _natural_width(text) + 28 if text else 24,
    }
    options.update(kwargs)
    return ctk.CTkCheckBox(parent, **options)


def title(parent, text, subtitle=None):
    frame = ctk.CTkFrame(parent, fg_color="transparent")
    ctk.CTkLabel(
        frame,
        text=text,
        font=display_font(24, "semibold"),
        text_color=COLORS["text"],
    ).pack(anchor="w")
    if subtitle:
        ctk.CTkLabel(
            frame,
            text=subtitle,
            font=font(14),
            text_color=COLORS["muted"],
            justify="left",
            wraplength=860,
        ).pack(anchor="w", pady=(4, 0))
    return frame


def page_scroll(parent):
    return ctk.CTkScrollableFrame(
        parent,
        fg_color="transparent",
        scrollbar_fg_color=COLORS["background"],
        scrollbar_button_color=COLORS["background"],
        scrollbar_button_hover_color=COLORS["border"],
    )


def option_menu(parent, variable, values, command=None, width=140, height=34):
    wrapper = ctk.CTkFrame(
        parent,
        fg_color=COLORS["surface"],
        width=width,
        height=height,
        corner_radius=8,
        border_width=1,
        border_color=COLORS["border"],
    )
    wrapper.pack_propagate(False)
    menu = ctk.CTkOptionMenu(
        wrapper,
        variable=variable,
        values=values,
        command=command,
        height=height - 2,
        font=font(13),
        fg_color=COLORS["surface"],
        button_color=COLORS["surface"],
        button_hover_color=COLORS["surface_strong"],
        text_color=COLORS["text"],
        dropdown_font=font(13),
        dropdown_fg_color=COLORS["card"],
        dropdown_hover_color=COLORS["surface"],
        dropdown_text_color=COLORS["text"],
        corner_radius=7,
    )
    menu.pack(fill="both", expand=True, padx=1, pady=1)
    wrapper.menu = menu
    return wrapper


class DashedDropZone(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, fg_color=COLORS["card"], corner_radius=24, **kwargs)
        self.canvas = tk.Canvas(
            self,
            background=COLORS["card"],
            highlightthickness=0,
            bd=0,
        )
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self.canvas.bind("<Configure>", self._draw_border)

    def _draw_border(self, event):
        self.canvas.delete("all")
        inset = 2
        radius = 22
        width = max(20, event.width - inset * 2)
        height = max(20, event.height - inset * 2)
        right = inset + width
        bottom = inset + height
        dash = (8, 7)
        common = {
            "outline": COLORS["brand"],
            "width": 2,
            "dash": dash,
            "style": tk.ARC,
        }
        self.canvas.create_arc(
            inset, inset, inset + radius * 2, inset + radius * 2, start=90, extent=90, **common
        )
        self.canvas.create_arc(
            right - radius * 2, inset, right, inset + radius * 2, start=0, extent=90, **common
        )
        self.canvas.create_arc(
            right - radius * 2, bottom - radius * 2, right, bottom, start=270, extent=90, **common
        )
        self.canvas.create_arc(
            inset, bottom - radius * 2, inset + radius * 2, bottom, start=180, extent=90, **common
        )
        self.canvas.create_line(
            inset + radius,
            inset,
            right - radius,
            inset,
            fill=COLORS["brand"],
            width=2,
            dash=dash,
            capstyle=tk.ROUND,
        )
        self.canvas.create_line(
            right,
            inset + radius,
            right,
            bottom - radius,
            fill=COLORS["brand"],
            width=2,
            dash=dash,
            capstyle=tk.ROUND,
        )
        self.canvas.create_line(
            inset + radius,
            bottom,
            right - radius,
            bottom,
            fill=COLORS["brand"],
            width=2,
            dash=dash,
            capstyle=tk.ROUND,
        )
        self.canvas.create_line(
            inset,
            inset + radius,
            inset,
            bottom - radius,
            fill=COLORS["brand"],
            width=2,
            dash=dash,
            capstyle=tk.ROUND,
        )


def clear_children(widget):
    for child in widget.winfo_children():
        child.destroy()
