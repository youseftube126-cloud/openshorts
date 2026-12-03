import vexxo_llm
from google import genai
import os

# gemini-2.0-flash was shut down by Google. Keep the pipeline's own default
# and let GEMINI_MODEL override it, like main.py and layout_picker.py do.
MODEL = os.environ.get("GEMINI_MODEL") or "gemini-3.1-flash-lite"


def analyze_logs_and_content(logs, transcript, api_key):
    prompt = f"Analyze logs: {logs[-2000:]}\nTranscript: {transcript[:2000]}\nReturn analysis in Arabic."
    # Free text LLM first: a 503 from Gemini here left the observer blank.
    if vexxo_llm.configured():
        try:
            return vexxo_llm.chat(prompt, max_tokens=1024)
        except Exception as e:
            return str(e)
    if not api_key: return "مفتاح API غير موجود."
    client = genai.Client(api_key=api_key)
    try:
        res = client.models.generate_content(model=MODEL, contents=prompt)
        return res.text
    except Exception as e:
        return str(e)
