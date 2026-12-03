"""Text-only LLM for the Vexxo panels (format, campaign, observer).

Gemini answers `503 UNAVAILABLE` while a model is overloaded, and the three
panels are pure text: no frame, no video, no clip decision. Any
OpenAI-compatible endpoint can take them over with
`VEXXO_LLM_API_KEY` (optional: `VEXXO_LLM_BASE_URL`, `VEXXO_LLM_MODEL`).
The default is Groq's free tier, which needs no card:

    VEXXO_LLM_API_KEY=gsk_...            # console.groq.com
    VEXXO_LLM_BASE_URL=https://api.groq.com/openai/v1   (default)
    VEXXO_LLM_MODEL=openai/gpt-oss-120b                 (default)

Video analysis, clip selection and reframing stay on Gemini: nothing here
sends or looks at footage. The request runs on urllib so the installer gains
no dependency.
"""
import json
import os
import urllib.error
import urllib.request

DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "openai/gpt-oss-120b"


def api_key():
    return os.environ.get("VEXXO_LLM_API_KEY", "").strip()


def configured():
    """True when a key is set, i.e. the panels should use this instead of Gemini."""
    return bool(api_key())


def chat(prompt, timeout=90, max_tokens=1024):
    """The model's reply text, or RuntimeError with the provider's own message."""
    key = api_key()
    if not key:
        raise RuntimeError("VEXXO_LLM_API_KEY is not set.")
    base = (os.environ.get("VEXXO_LLM_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
    model = os.environ.get("VEXXO_LLM_MODEL") or DEFAULT_MODEL
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.4,
        "max_tokens": max_tokens,
        "stream": False,
    }
    if "gpt-oss" in model:
        # A reasoning model spends max_tokens on its reasoning first; with the
        # default effort a 600-token budget came back empty. "low" keeps it
        # short and still answers the JSON prompt correctly.
        payload["reasoning_effort"] = "low"
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        f"{base}/chat/completions",
        data=body,
        method="POST",
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {key}",
                 # Cloudflare in front of the endpoint answers 403 / error 1010
                 # to urllib's default "Python-urllib" agent.
                 "User-Agent": "VexxoClip/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:400]
        raise RuntimeError(f"{model}: HTTP {e.code} {detail}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"{model}: {e.reason}") from e
    choice = (data.get("choices") or [{}])[0] if isinstance(data, dict) else {}
    message = choice.get("message") or {}
    text = (message.get("content") or "").strip()
    if not text:
        # Reasoning models can spend the whole budget before the answer.
        raise RuntimeError(f"{model}: empty reply (finish_reason="
                           f"{choice.get('finish_reason')}); raise max_tokens.")
    return text


def parse_json(text):
    """The JSON object a free model returned, fences and surrounding prose included."""
    cleaned = (text or "").strip().replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(cleaned)
    except ValueError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start == -1 or end <= start:
            raise
        return json.loads(cleaned[start:end + 1])
