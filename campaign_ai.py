import os
import json
from datetime import datetime, timezone, timedelta

import vexxo_llm
from google import genai

# gemini-2.0-flash was shut down by Google. Keep the pipeline's own default
# and let GEMINI_MODEL override it, like main.py and layout_picker.py do.
MODEL = os.environ.get("GEMINI_MODEL") or "gemini-3.1-flash-lite"


def _prompt(transcript_text, campaign_rules, target_countries):
    return f"""
    You are an expert YouTube and TikTok strategist.
    Campaign Rules: {campaign_rules}
    Target Countries: {', '.join(target_countries)}
    Video Transcript (Sample): {transcript_text[:1000]}
    
    Respond strictly in valid JSON:
    {{
        "target_audience": "Detailed description",
        "best_titles": ["Title 1", "Title 2"],
        "best_hashtags": ["#tag1", "#tag2"],
        "best_publish_hour_local": 18
    }}
    """


def analyze_campaign(transcript_text, campaign_rules, target_countries):
    """Campaign plan for a clip: free text LLM first when configured."""
    prompt = _prompt(transcript_text, campaign_rules, target_countries)
    if vexxo_llm.configured():
        try:
            text = vexxo_llm.chat(prompt, max_tokens=1024)
        except Exception as e:
            # The provider's own message (HTTP 401, 503, no network) is the useful one.
            print(f"Free LLM error: {e}")
            return {"error": str(e)}
        try:
            data = vexxo_llm.parse_json(text)
        except ValueError:
            return {"error": "The model did not return a campaign plan. Try again."}
    else:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            return {"error": "GEMINI_API_KEY is missing in the environment."}

        client = genai.Client(api_key=api_key)
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=prompt,
            )
            text = response.text.strip().replace('```json', '').replace('```', '')
            data = json.loads(text)
        except Exception as e:
            print(f"Gemini Error: {e}")
            return {"error": str(e)}

    if not isinstance(data, dict) or "target_audience" not in data:
        # A free model that answered prose instead of the object we asked for.
        return {"error": "The model did not return a campaign plan. Try again."}

    local_hour = data.get("best_publish_hour_local", 18)
    if not isinstance(local_hour, int) or not 0 <= local_hour <= 23:
        local_hour = 18
    utc_now = datetime.now(timezone.utc)
    target_time_utc = utc_now.replace(hour=(local_hour - 2) % 24, minute=0, second=0, microsecond=0)
    if target_time_utc < utc_now: 
        target_time_utc += timedelta(days=1)
    data["publish_time_utc"] = target_time_utc.isoformat()
    return data
