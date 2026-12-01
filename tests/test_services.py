import pytest
from pathlib import Path

from flashpic.services import (
    UploadError,
    parse_bm_response,
    parse_freeimage_response,
    upload_bm_md,
    upload_freeimage,
)


def test_parse_bm_response_returns_url():
    assert parse_bm_response({"url": "https://tmp.bm.md/file/1"}, 200) == "https://tmp.bm.md/file/1"


def test_parse_bm_response_reports_server_error():
    with pytest.raises(UploadError, match="请求参数错误"):
        parse_bm_response({"error": "请求参数错误"}, 400)


def test_parse_bm_response_rejects_missing_url():
    with pytest.raises(UploadError, match="缺少图片链接"):
        parse_bm_response({}, 200)


def test_parse_freeimage_response_supports_display_url_fallback():
    payload = {"status_code": 200, "image": {"display_url": "https://i.example.com/a.png"}}

    assert parse_freeimage_response(payload, 200) == "https://i.example.com/a.png"


def test_parse_freeimage_response_reports_api_error():
    payload = {"status_code": 400, "error": {"message": "Invalid API key"}}

    with pytest.raises(UploadError, match="Invalid API key"):
        parse_freeimage_response(payload, 200)


def test_upload_bm_md_posts_expected_multipart_fields(tmp_path, monkeypatch):
    path = tmp_path / "a.png"
    path.write_bytes(b"png-data")
    captured = {}

    class Response:
        status_code = 200

        def json(self):
            return {"url": "https://tmp.bm.md/file/1"}

    def fake_post(url, *, files, data, timeout):
        captured.update(url=url, files=files, data=data, timeout=timeout)
        return Response()

    monkeypatch.setattr("requests.post", fake_post)

    assert upload_bm_md(str(path)) == "https://tmp.bm.md/file/1"
    assert captured["url"] == "https://bm.md/api/upload/image"
    assert captured["files"]["file"][0] == "a.png"
    assert captured["data"] == {"name": "a.png"}
    assert captured["timeout"] == 60


def test_upload_freeimage_posts_expected_multipart_fields(tmp_path, monkeypatch):
    path = tmp_path / "a.png"
    path.write_bytes(b"png-data")
    captured = {}

    class Response:
        status_code = 200

        def json(self):
            return {"status_code": 200, "image": {"url": "https://i.example.com/a.png"}}

    def fake_post(url, *, files, data, timeout):
        captured.update(url=url, files=files, data=data, timeout=timeout)
        return Response()

    monkeypatch.setattr("requests.post", fake_post)

    assert upload_freeimage(str(path)) == "https://i.example.com/a.png"
    assert captured["url"] == "https://freeimage.host/api/1/upload"
    assert Path(captured["files"]["source"].name).name == "a.png"
    assert captured["data"]["action"] == "upload"
    assert captured["data"]["format"] == "json"
    assert captured["timeout"] == 120
