import os


BM_MD_API_URL = "https://bm.md/api/upload/image"
FREEIMAGE_API_URL = "https://freeimage.host/api/1/upload"
FREEIMAGE_API_KEY = os.environ.get(
    "FREEIMAGE_API_KEY", "6d207e02198a847aa98d0a2a901485a5"
)


class UploadError(RuntimeError):
    pass


def parse_bm_response(payload, status_code=200):
    if status_code != 200:
        error = payload.get("error") if isinstance(payload, dict) else None
        raise UploadError(error or f"服务器返回异常（HTTP {status_code}）")
    url = payload.get("url") if isinstance(payload, dict) else None
    if not url:
        raise UploadError("上传响应缺少图片链接")
    return url


def parse_freeimage_response(payload, status_code=200):
    if status_code != 200 or not isinstance(payload, dict) or payload.get("status_code") != 200:
        error = payload.get("error") if isinstance(payload, dict) else None
        message = error.get("message") if isinstance(error, dict) else error
        raise UploadError(message or f"服务器返回异常（HTTP {status_code}）")
    image = payload.get("image") or {}
    url = image.get("url") or image.get("display_url") or payload.get("url")
    if not url:
        raise UploadError("上传响应缺少图片链接")
    return url


def upload_bm_md(path):
    import requests  # deferred: keep startup imports lean

    name = os.path.basename(path)
    with open(path, "rb") as handle:
        response = requests.post(
            BM_MD_API_URL,
            files={"file": (name, handle)},
            data={"name": name},
            timeout=60,
        )
    try:
        payload = response.json()
    except ValueError as exc:
        raise UploadError("服务器返回了无效 JSON") from exc
    return parse_bm_response(payload, response.status_code)


def upload_freeimage(path):
    import requests  # deferred: keep startup imports lean

    with open(path, "rb") as handle:
        response = requests.post(
            FREEIMAGE_API_URL,
            data={"key": FREEIMAGE_API_KEY, "action": "upload", "format": "json"},
            files={"source": handle},
            timeout=120,
        )
    try:
        payload = response.json()
    except ValueError as exc:
        raise UploadError("服务器返回了无效 JSON") from exc
    return parse_freeimage_response(payload, response.status_code)


UPLOADERS = {
    "bm.md": upload_bm_md,
    "freeimage.host": upload_freeimage,
}
