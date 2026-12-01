import base64
import io

from PIL import Image

from flashpic.imaging import make_thumbnail_b64, thumb_picture, thumbnail_b64


def _decode(encoded):
    return Image.open(io.BytesIO(base64.b64decode(encoded)))


def test_make_thumbnail_b64_keeps_aspect_and_caps_size(tmp_path):
    path = tmp_path / "large.png"
    Image.new("RGB", (800, 400), "#0E9F8A").save(path)

    encoded = make_thumbnail_b64(str(path))
    image = _decode(encoded)

    assert image.format == "JPEG"
    assert image.size == (384, 192)


def test_make_thumbnail_b64_preserves_transparency(tmp_path):
    path = tmp_path / "alpha.png"
    Image.new("RGBA", (500, 250), (14, 159, 138, 120)).save(path)

    encoded = make_thumbnail_b64(str(path))
    image = _decode(encoded)

    assert image.format == "PNG"
    assert max(image.size) <= 384


def test_make_thumbnail_b64_returns_none_for_invalid_image(tmp_path):
    path = tmp_path / "broken.png"
    path.write_bytes(b"not an image")

    assert make_thumbnail_b64(str(path)) is None


def test_thumbnail_b64_never_enlarges_small_images():
    image = Image.new("RGB", (120, 80), "#00685A")

    encoded = thumbnail_b64(image)

    assert _decode(encoded).size == (120, 80)


def test_thumb_picture_keeps_aspect_centered_in_box(tmp_path):
    image = Image.new("RGB", (400, 100), "#0E9F8A")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    data = base64.b64encode(buffer.getvalue()).decode("ascii")

    picture = thumb_picture(data, 56, 56, radius=8)

    assert picture.size == (112, 112)
    assert picture.mode == "RGBA"
    # 4:1 image is letterboxed, not cropped or stretched
    assert picture.getpixel((56, 10))[3] == 0
    assert picture.getpixel((56, 56))[3] == 255
    assert picture.getpixel((0, 56))[3] == 255
    assert picture.getpixel((0, 0))[3] == 0
