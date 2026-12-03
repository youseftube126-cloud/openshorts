import vexxo_llm
import json
import os

from google import genai

# gemini-2.0-flash was shut down by Google. Keep the pipeline's own default
# and let GEMINI_MODEL override it, like main.py and layout_picker.py do.
MODEL = os.environ.get("GEMINI_MODEL") or "gemini-3.1-flash-lite"

_PROMPT = ("You design caption looks for vertical short videos. "
           "Description: {description}. "
           "Return ONLY a JSON object, no prose, no markdown. Use exactly these "
           "closed choices (never invent a font, a size in pixels or a free-text "
           "animation):\n"
           '{{"name": "short name", "description": "one line", '
           '"captions": {{"font": "anton|montserrat|serif", "size": "s|m|l", '
           '"position": "top|middle|bottom", "text_color": "#RRGGBB", '
           '"highlight_color": "#RRGGBB", "effect": "none|pop|glow|box|highlight", '
           '"uppercase": true, "reveal": false, "shadow": 0, "outline": 4}}}}')


def generate_format_from_text(description, api_key):
    """A video format from a description: free text LLM first when configured."""
    prompt = _PROMPT.format(description=description)
    if vexxo_llm.configured():
        try:
            text = vexxo_llm.chat(prompt, max_tokens=1024)
        except Exception as e:
            print(f"Free LLM error: {e}")
            return {"error": str(e)}
        try:
            return vexxo_llm.parse_json(text)
        except ValueError:
            return {"error": "The model did not return a format. Try again."}
    if not api_key:
        return {"error": "No API key"}
    client = genai.Client(api_key=api_key)
    try:
        res = client.models.generate_content(model=MODEL, contents=prompt)
        return json.loads(res.text.replace("```json", "").replace("```", "").strip())
    except Exception as e:
        return {"error": str(e)}
