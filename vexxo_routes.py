import asyncio
import os

from fastapi import APIRouter, Request

from ai_observer import analyze_logs_and_content
from campaign_ai import analyze_campaign
from format_generator import generate_format_from_text

router = APIRouter()


def _free_llm_key(request):
    """Bridge the browser's Groq key into the env for this request.

    Same rule as X-Gemini-Key: a key stored in Settings wins over the one in
    .env, and an empty header never wipes a configured key.
    """
    key = (request.headers.get("X-Vexxo-Key") or "").strip()
    if key:
        os.environ["VEXXO_LLM_API_KEY"] = key
    return key


def _gemini_key(request):
    api_key = request.headers.get("X-Gemini-Key") or os.environ.get("GEMINI_API_KEY", "")
    os.environ["GEMINI_API_KEY"] = api_key
    return api_key


@router.post("/api/vexxo/campaign_analyze")
async def campaign_analyze(request: Request):
    body = await request.json()
    _free_llm_key(request)
    api_key = _gemini_key(request)
    # The provider call is blocking (urllib, up to 90 s): keep the event loop
    # answering the rest of the dashboard while it runs.
    result = await asyncio.to_thread(
        analyze_campaign,
        body.get("transcript_text", ""),
        body.get("campaign_rules", ""),
        [body.get("target_country_tz", "UTC")],
    )
    return result


@router.post("/api/vexxo/observer")
async def observer(request: Request):
    body = await request.json()
    _free_llm_key(request)
    api_key = _gemini_key(request)
    result = await asyncio.to_thread(
        analyze_logs_and_content,
        body.get("logs", []),
        body.get("transcript", ""),
        api_key,
    )
    return {"analysis": result}


@router.post("/api/vexxo/format_generate")
async def format_generate(request: Request):
    body = await request.json()
    _free_llm_key(request)
    api_key = _gemini_key(request)
    result = await asyncio.to_thread(
        generate_format_from_text, body.get("description", ""), api_key
    )
    return result
