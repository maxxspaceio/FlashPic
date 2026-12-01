import ctypes
import sys
from functools import lru_cache
from pathlib import Path
from tkinter import font as tkfont

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFont


COLORS = {
    "brand": "#0E9F8A",
    "brand_dark": "#00685A",
    "brand_container": "#008472",
    "brand_soft": "#BDE9DD",
    "brand_soft_text": "#416A61",
    "amber": "#F59E0B",
    "background": "#F5FBF7",
    "card": "#FFFFFF",
    "surface": "#EFF5F2",
    "surface_strong": "#E9EFEC",
    "surface_high": "#E4E9E6",
    "border": "#BCC9C5",
    "outline": "#6D7A76",
    "text": "#171D1B",
    "muted": "#3D4946",
    "danger": "#BA1A1A",
    "danger_soft": "#FFDAD6",
    "danger_text": "#93000A",
}

DISPLAY_SEMIBOLD_FAMILY = "Wix Madefor Display SemiBold"
DISPLAY_BOLD_FAMILY = "Wix Madefor Display Bold"
MONO_FAMILY = "Source Code Pro Regular"
MONO_MEDIUM_FAMILY = "Source Code Pro Medium"
ICON_FAMILY = "Material Symbols Outlined"

ICON_CODEPOINTS = {
    "cloud_upload": 0xE2C3,
    "history": 0xE28E,
    "tune": 0xE429,
    "add_photo_alternate": 0xE43E,
    "content_paste": 0xE14F,
    "content_copy": 0xE14D,
    "search": 0xE8B6,
    "view_list": 0xE8EF,
    "grid_view": 0xE9B0,
    "delete": 0xE872,
    "visibility": 0xE417,
    "arrow_back": 0xE5C4,
    "download": 0xE171,
    "delete_forever": 0xE92B,
    "add": 0xE145,
    "arrow_forward": 0xE5C8,
    "bolt": 0xEA0B,
    "photo_library": 0xE413,
    "hard_drive": 0xF80E,
    "dns": 0xE875,
    "close": 0xE14C,
    "check": 0xE5CA,
    "gif_box": 0xE7A3,
    "open_in_new": 0xE895,
    "link": 0xE157,
    "upload_file": 0xE9FC,
    "folder_open": 0xE2C8,
}


def asset_path(name):
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "flashpic" / "assets" / name
    return Path(__file__).resolve().parent / "assets" / name


def _register_fonts():
    if sys.platform != "win32":
        return
    for filename in (
        "FlashPic-WixMadeforDisplaySemiBold-Regular.ttf",
        "FlashPic-WixMadeforDisplayBold-Regular.ttf",
        "FlashPic-SourceCodeProRegular-Regular.ttf",
        "FlashPic-SourceCodeProMedium-Regular.ttf",
        "MaterialSymbolsOutlined-subset.ttf",
    ):
        ctypes.windll.gdi32.AddFontResourceExW(str(asset_path(Path("fonts") / filename)), 0x10, 0)


def configure_theme():
    _register_fonts()
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")
    ctk.set_widget_scaling(1.0)


@lru_cache(maxsize=1)
def _cjk_family():
    try:
        if "Noto Sans SC" in tkfont.families():
            return "Noto Sans SC"
    except Exception:
        pass
    return "Microsoft YaHei UI"


def font(size=14, weight="normal"):
    return ctk.CTkFont(
        family=_cjk_family(),
        size=size,
        weight="bold" if weight in ("semibold", "bold") else "normal",
    )


def display_font(size=24, weight="semibold"):
    return ctk.CTkFont(
        family=_cjk_family(),
        size=size,
        weight="bold" if weight in ("semibold", "bold") else "normal",
    )


def latin_display_font(size=18, weight="semibold"):
    family = DISPLAY_BOLD_FAMILY if weight == "bold" else DISPLAY_SEMIBOLD_FAMILY
    return ctk.CTkFont(family=family, size=size, weight="normal")


def mono_font(size=12, weight="normal"):
    family = MONO_FAMILY if weight == "normal" else MONO_MEDIUM_FAMILY
    return ctk.CTkFont(family=family, size=size, weight="normal")


def icon_font(size=18):
    return ctk.CTkFont(family=ICON_FAMILY, size=size)


def icon_text(name):
    return chr(ICON_CODEPOINTS[name])


@lru_cache(maxsize=32)
def chrome_icon(name, size=16, color="#3D4946"):
    scale = 4
    canvas = size * scale
    image = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    # Native titlebar weight: ~1px stroke and a ~10px glyph at 16px.
    stroke = max(2, round(canvas * 0.0625))
    cap = stroke // 2
    left, right = canvas * 0.19, canvas * 0.81
    top, bottom = canvas * 0.19, canvas * 0.81

    def line(start, end):
        draw.line((start[0], start[1], end[0], end[1]), fill=color, width=stroke)
        for x, y in (start, end):
            draw.ellipse((x - cap, y - cap, x + cap, y + cap), fill=color)

    if name == "minimize":
        line((left, canvas * 0.52), (right, canvas * 0.52))
    elif name == "more_horiz":
        radius = stroke * 0.9
        for x in (canvas * 0.25, canvas * 0.5, canvas * 0.75):
            y = canvas * 0.5
            draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=color)
    elif name == "maximize":
        draw.rounded_rectangle(
            (left, top, right, bottom), radius=canvas * 0.04, outline=color, width=stroke
        )
    elif name == "restore":
        line((left + canvas * 0.10, top), (right, top))
        line((right, top), (right, bottom - canvas * 0.10))
        draw.rounded_rectangle(
            (left, top + canvas * 0.10, right - canvas * 0.10, bottom),
            radius=canvas * 0.03,
            outline=color,
            width=stroke,
        )
    else:
        line((left, top), (right, bottom))
        line((right, top), (left, bottom))
    return image


@lru_cache(maxsize=128)
def icon_image(name, size=18, color="#FFFFFF"):
    path = asset_path(Path("fonts") / "MaterialSymbolsOutlined-subset.ttf")
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    icon_font_pil = ImageFont.truetype(str(path), size)
    draw.text((size / 2, size / 2), icon_text(name), font=icon_font_pil, fill=color, anchor="mm")
    return image


def logo_image(size=36):
    return ctk.CTkImage(light_image=Image.open(asset_path("logo.png")), size=(size, size))
