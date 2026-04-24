import json
from openai import OpenAI
from app.config import OPENAI_API_KEY, LLM_MODEL, USE_FAKE_LLM

VALID_CLASSES = ["PERSON", "COMPANY", "ADDRESS", "DATE", "LOCATION", "OTHER"]


def fake_classify(text: str, context: str | None = None) -> dict:
    lower = text.lower()
    if any(x in lower for x in ["corp", "inc", "ltd", "company", "openai", "microsoft"]):
        classification = "COMPANY"
    elif any(ch.isdigit() for ch in text) and any(x in lower for x in ["st", "street", "ave", "road"]):
        classification = "ADDRESS"
    elif any(ch.isdigit() for ch in text):
        classification = "DATE"
    else:
        classification = "PERSON" if len(text.split()) >= 2 else "OTHER"
    return {"classification": classification, "confidence": "medium", "reasoning": "Local fake classifier used for demo mode."}


def classify_entity(text: str, context: str | None = None) -> dict:
    if USE_FAKE_LLM:
        return fake_classify(text, context)
    if not OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY is required unless USE_FAKE_LLM=true")

    client = OpenAI(api_key=OPENAI_API_KEY)
    prompt = f"""
You are an entity classifier. Classify the entity into one of these categories:
PERSON, COMPANY, ADDRESS, DATE, LOCATION, OTHER.

Entity: {text!r}
Context: {context or ''!r}

Return JSON only with this shape:
{{"classification":"COMPANY","confidence":"high","reasoning":"short explanation"}}
""".strip()

    response = client.responses.create(
        model=LLM_MODEL,
        input=prompt,
    )
    raw = response.output_text.strip()
    data = json.loads(raw)
    if data.get("classification") not in VALID_CLASSES:
        data["classification"] = "OTHER"
    return data
