"""The free text LLM that stands in for Gemini on the Vexxo panels.

No network: urlopen is replaced, so the test only checks the request we build
and how each panel reads the reply.
"""
import json

import pytest

import ai_observer
import campaign_ai
import format_generator
import vexxo_llm


class FakeResponse:
    def __init__(self, payload):
        self._body = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def reply(text):
    return {"choices": [{"message": {"content": text}}]}


@pytest.fixture
def free_llm(monkeypatch):
    monkeypatch.setenv("VEXXO_LLM_API_KEY", "test-key")
    monkeypatch.setenv("VEXXO_LLM_MODEL", "openai/gpt-oss-120b")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    return monkeypatch


def test_configured_follows_the_key(monkeypatch):
    monkeypatch.delenv("VEXXO_LLM_API_KEY", raising=False)
    assert vexxo_llm.configured() is False
    monkeypatch.setenv("VEXXO_LLM_API_KEY", "k")
    assert vexxo_llm.configured() is True


def test_chat_posts_to_the_configured_endpoint(monkeypatch):
    monkeypatch.setenv("VEXXO_LLM_API_KEY", "secret")
    monkeypatch.setenv("VEXXO_LLM_BASE_URL", "https://example.test/v1/")
    sent = {}

    def fake_urlopen(request, timeout=0):
        sent["url"] = request.full_url
        sent["auth"] = request.get_header("Authorization")
        sent["body"] = json.loads(request.data.decode("utf-8"))
        return FakeResponse(reply("hello"))

    monkeypatch.setattr(vexxo_llm.urllib.request, "urlopen", fake_urlopen)
    assert vexxo_llm.chat("hi") == "hello"
    assert sent["url"] == "https://example.test/v1/chat/completions"
    assert sent["auth"] == "Bearer secret"
    assert sent["body"]["model"] == "openai/gpt-oss-120b"
    assert sent["body"]["messages"] == [{"role": "user", "content": "hi"}]


def test_chat_without_a_key_says_so(monkeypatch):
    monkeypatch.delenv("VEXXO_LLM_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="VEXXO_LLM_API_KEY"):
        vexxo_llm.chat("hi")


def test_parse_json_survives_fences_and_prose():
    fenced = '```json\n{"name": "Podcast"}\n```'
    prose = 'Sure! Here you go:\n{"name": "Podcast"}\nHope that helps.'
    assert vexxo_llm.parse_json(fenced) == {"name": "Podcast"}
    assert vexxo_llm.parse_json(prose) == {"name": "Podcast"}


def test_format_generator_uses_the_free_llm(free_llm):
    free_llm.setattr(format_generator.vexxo_llm, "chat",
                     lambda prompt, **kw: '{"name": "Reels", "font": "Inter", "font_size": 64}')
    assert format_generator.generate_format_from_text("vertical", "")["name"] == "Reels"


def test_campaign_uses_the_free_llm_without_a_gemini_key(free_llm):
    free_llm.setattr(campaign_ai.vexxo_llm, "chat", lambda prompt, **kw: json.dumps({
        "target_audience": "runners",
        "best_titles": ["Run"],
        "best_hashtags": ["#run"],
        "best_publish_hour_local": 19,
    }))
    out = campaign_ai.analyze_campaign("transcript", "rules", ["USA (UTC-5)"])
    assert out["target_audience"] == "runners"
    assert out["best_publish_hour_local"] == 19
    assert out["publish_time_utc"].endswith("+00:00")


def test_campaign_rejects_a_prose_reply(free_llm):
    free_llm.setattr(campaign_ai.vexxo_llm, "chat", lambda prompt, **kw: "I cannot help with that.")
    out = campaign_ai.analyze_campaign("transcript", "rules", ["UTC"])
    assert out["error"].startswith("The model did not return a campaign plan")


def test_campaign_says_which_key_is_missing(monkeypatch):
    monkeypatch.delenv("VEXXO_LLM_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert "GEMINI_API_KEY" in campaign_ai.analyze_campaign("t", "r", ["UTC"])["error"]


def test_observer_uses_the_free_llm(free_llm):
    free_llm.setattr(ai_observer.vexxo_llm, "chat", lambda prompt, **kw: "التحليل جاهز")
    assert ai_observer.analyze_logs_and_content(["log"], "transcript", "") == "التحليل جاهز"
