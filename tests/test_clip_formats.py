"""The create screen's Video Format now reaches the burned captions."""
import json
import os
import re
from pathlib import Path

import pytest

import subtitles
from subtitles import (AUTO_CAPTION_STYLE, CLIP_FORMATS, resolve_clip_format,
                       sanitize_caption_style, style_from_ai_format)


def test_dashboard_formats_all_exist_on_the_server():
    src = (Path(__file__).resolve().parent.parent
           / "dashboard/src/components/FormatSelector.jsx").read_text(encoding="utf-8")
    ids = set(re.findall(r"\{ id: '([a-z_]+)'", src))
    assert ids == set(CLIP_FORMATS), (
        f"dashboard-only: {ids - set(CLIP_FORMATS)}, "
        f"server-only: {set(CLIP_FORMATS) - ids}")


def test_each_format_is_a_complete_style():
    for fid in CLIP_FORMATS:
        style = resolve_clip_format(fid)
        assert set(AUTO_CAPTION_STYLE) <= set(style), fid
        assert style["font_name"] in {"Anton", "Montserrat ExtraBold", "Noto Serif"}
        assert 18 <= style["font_size"] <= 90


def test_formats_are_not_all_the_same():
    looks = {fid: (s["font_name"], s["font_size"], s["highlight_color"],
                   s["effect"], s["uppercase"])
             for fid, s in ((fid, resolve_clip_format(fid)) for fid in CLIP_FORMATS)}
    assert len(set(looks.values())) >= 4


def test_unknown_id_means_no_override():
    assert resolve_clip_format(None) is None
    assert resolve_clip_format("nope") is None
    assert resolve_clip_format("") is None


def test_ai_format_maps_closed_choices():
    style = style_from_ai_format({
        "name": "Podcast Clip",
        "captions": {"font": "anton", "size": "l", "position": "middle",
                     "text_color": "#fff", "highlight_color": "red",
                     "effect": "highlight", "uppercase": False,
                     "reveal": True, "shadow": 2, "outline": 3},
    })
    assert style["font_name"] == "Anton"
    assert style["font_size"] == 54
    assert style["alignment"] == "middle"
    assert style["font_color"] == "#FFFFFF"
    assert style["highlight_color"] == "#FF0000"
    assert style["effect"] == "highlight"
    assert style["uppercase"] is False
    assert style["reveal"] is True
    assert style["shadow"] == 2
    assert style["border_width"] == 3


def test_ai_fonts_with_no_file_fall_back_to_a_bundled_one():
    assert style_from_ai_format({"font": "Arial"})["font_name"] == "Montserrat ExtraBold"
    assert style_from_ai_format({"font": "Impact"})["font_name"] == "Anton"
    assert style_from_ai_format({"font": "Georgia"})["font_name"] == "Noto Serif"


def test_a_bad_style_cannot_break_the_render():
    style = sanitize_caption_style({
        "font_name": "Evil,{},{},Comma",
        "font_size": 999,
        "font_color": "url(javascript:alert(1))",
        "effect": "explode",
        "max_chars": -5,
        "max_duration": 99,
        "uppercase": "yes",
        "unknown": 1,
    })
    assert "," not in style["font_name"] and "{" not in style["font_name"]
    assert style["font_size"] == 90
    assert style["font_color"] == "#FFFFFF"
    assert style["effect"] == "pop"  # the default, not "explode"
    assert style["max_chars"] == 1
    assert style["max_duration"] == 4.0
    assert style["uppercase"] is True
    assert "unknown" not in style


def test_custom_json_string_is_accepted():
    out = resolve_clip_format("custom_1", json.dumps({"font": "serif", "size": "s"}))
    assert out["font_name"] == "Noto Serif" and out["font_size"] == 34


def test_string_booleans_from_the_model_are_read_as_booleans():
    style = style_from_ai_format({"captions": {"uppercase": "false",
                                              "reveal": "true"}})
    assert style["uppercase"] is False
    assert style["reveal"] is True
    sanitized = sanitize_caption_style({"uppercase": "no", "reveal": "yes"})
    assert sanitized["uppercase"] is False
    assert sanitized["reveal"] is True


def test_env_style_applies_at_import(monkeypatch):
    before = dict(AUTO_CAPTION_STYLE)
    monkeypatch.setenv("AUTO_CAPTION_STYLE_JSON", json.dumps(
        {"font_name": "Anton", "font_size": 62, "highlight_color": "#00FF00"}))
    try:
        subtitles.apply_caption_style_env()
        assert AUTO_CAPTION_STYLE["font_size"] == 62
        assert AUTO_CAPTION_STYLE["highlight_color"] == "#00FF00"
    finally:
        AUTO_CAPTION_STYLE.clear()
        AUTO_CAPTION_STYLE.update(before)


def test_the_env_is_applied_when_the_module_is_imported():
    """The job process never calls anything: import alone must apply it."""
    import subprocess
    import sys
    root = Path(__file__).resolve().parent.parent
    code = (f"import sys; sys.path.insert(0, {str(root)!r});"
            "import subtitles; print(subtitles.AUTO_CAPTION_STYLE['font_size'])")
    out = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(root), capture_output=True, text=True, timeout=60,
        env={**os.environ, "AUTO_CAPTION_STYLE_JSON": '{"font_size": 62}',
             "PYTHONIOENCODING": "utf-8"})
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "62", out.stdout


def test_bad_env_json_is_ignored(monkeypatch):
    before = dict(AUTO_CAPTION_STYLE)
    monkeypatch.setenv("AUTO_CAPTION_STYLE_JSON", "{not json")
    try:
        subtitles.apply_caption_style_env()
        assert AUTO_CAPTION_STYLE == before
    finally:
        AUTO_CAPTION_STYLE.clear()
        AUTO_CAPTION_STYLE.update(before)


# --- /api/process actually puts the style on the job -----------------------

TRANSCRIPT = {"text": "hello world again", "language": "en", "segments": [{
    "start": 0.0, "end": 60.0, "text": "hello world again",
    "words": [{"word": " hello", "start": 12.0, "end": 12.5},
              {"word": " world", "start": 20.0, "end": 20.4},
              {"word": " again", "start": 50.0, "end": 50.5}]}]}


def _submit(tmp_path, monkeypatch, extra):
    import asyncio
    import httpx
    app_module = pytest.importorskip("app")
    (tmp_path / "out").mkdir()
    (tmp_path / "up").mkdir()
    monkeypatch.setattr(app_module, "OUTPUT_DIR", str(tmp_path / "out"))
    monkeypatch.setattr(app_module, "UPLOAD_DIR", str(tmp_path / "up"))
    video = tmp_path / "up" / "src.mp4"
    video.write_bytes(b"fake-video-bytes")
    monkeypatch.setitem(app_module.thumbnail_sessions, "fmt1", {
        "user_id": None, "video_path": str(video),
        "transcript_ready": True, "transcript": TRANSCRIPT,
    })
    body = {"thumbnail_session_id": "fmt1", "acknowledged": True, **extra}

    async def _do():
        transport = httpx.ASGITransport(app=app_module.app)
        async with httpx.AsyncClient(transport=transport,
                                     base_url="http://testserver") as client:
            return await client.post("/api/process", json=body,
                                     headers={"X-Gemini-Key": "test-key"})
    resp = asyncio.run(_do())
    assert resp.status_code == 200, resp.text
    return app_module.jobs[resp.json()["job_id"]]


def test_process_forwards_a_builtin_format(tmp_path, monkeypatch):
    job = _submit(tmp_path, monkeypatch, {"format_id": "raw_motivational"})
    style = json.loads(job["env"]["AUTO_CAPTION_STYLE_JSON"])
    assert style["font_name"] == "Anton"
    assert style["font_size"] == 54
    assert style["effect"] == "highlight"


def test_process_forwards_a_generated_format(tmp_path, monkeypatch):
    job = _submit(tmp_path, monkeypatch, {
        "format_id": "custom_1",
        "format_style": json.dumps({"captions": {"font": "serif", "size": "s",
                                                 "position": "top"}}),
    })
    style = json.loads(job["env"]["AUTO_CAPTION_STYLE_JSON"])
    assert style["font_name"] == "Noto Serif"
    assert style["font_size"] == 34
    assert style["alignment"] == "top"


def test_process_without_a_format_adds_no_override(tmp_path, monkeypatch):
    job = _submit(tmp_path, monkeypatch, {})
    assert "AUTO_CAPTION_STYLE_JSON" not in job["env"]
