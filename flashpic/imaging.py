import base64
import io

from PIL import Image, ImageDraw, ImageOps


THUMB_SIZE = 384


def _has_alpha(image):
    if image.mode in ("RGBA", "LA"):
        return True
    if image.mode == "P":
        return "transparency" in image.info
    return False


def thumbnail_b64(image):
    try:
        image = ImageOps.exif_transpose(image).copy()
        image.thumbnail((THUMB_SIZE, THUMB_SIZE), Image.Resampling.LANCZOS)
        buffer = io.BytesIO()
        if _has_alpha(image):
            if image.mode != "RGBA":
                image = image.convert("RGBA")
            image.save(buffer, format="PNG", optimize=True)
        else:
            image.convert("RGB").save(buffer, format="JPEG", quality=88, optimize=True)
        return base64.b64encode(buffer.getvalue()).decode("ascii")
    except (OSError, ValueError):
        return None


def make_thumbnail_b64(path):
    try:
        with Image.open(path) as image:
            return thumbnail_b64(image)
    except (OSError, ValueError):
        return None


def image_from_b64(data):
    if not data:
        return None
    try:
        return Image.open(io.BytesIO(base64.b64decode(data)))
    except (OSError, ValueError):
        return None


def thumb_picture(data, width, height, radius=0, scale=2):
    image = image_from_b64(data)
    if image is None:
        return None
    target = (width * scale, height * scale)
    try:
        image = ImageOps.exif_transpose(image)
        image = ImageOps.contain(image, target, Image.Resampling.LANCZOS)
    except (OSError, ValueError):
        return None
    image = image.convert("RGBA")
    if radius:
        mask = Image.new("L", image.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            (0, 0, image.width - 1, image.height - 1),
            radius=min(radius * scale, image.width // 2, image.height // 2),
            fill=255,
        )
        image.putalpha(mask)
    canvas = Image.new("RGBA", target, (0, 0, 0, 0))
    canvas.paste(
        image,
        ((target[0] - image.width) // 2, (target[1] - image.height) // 2),
        image,
    )
    return canvas
