# agents/json_utils.py

import json
import re

FALLBACK_RESPONSE = {
    "answer": "I don't know based on the document.",
    "citations": [],
    "confidence": 0.0
}


def extract_json(text: str) -> dict:
    text = text.replace("\u200b", "").strip()

    stack = []
    start = None

    for i, ch in enumerate(text):
        if ch == "{":
            if not stack:
                start = i
            stack.append("{")
        elif ch == "}":
            if stack:
                stack.pop()
                if not stack and start is not None:
                    candidate = text[start:i + 1]
                    return json.loads(candidate)

    raise ValueError("No valid JSON found")


def repair_json(raw_text: str, client) -> dict:
    repair_prompt = f"""
Fix the following so it becomes VALID JSON.
Return ONLY JSON. No explanations.

{raw_text}
""".strip()

    fixed = client.text_generation(
        repair_prompt,
        max_new_tokens=300,
        temperature=0.0,
    )

    return extract_json(fixed)


def safe_parse_json(text: str, llm_client) -> dict:
    try:
        return json.loads(text)
    except Exception:
        pass

    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return FALLBACK_RESPONSE

    json_candidate = match.group()

    try:
        return json.loads(json_candidate)
    except Exception:
        pass

    try:
        return repair_json(json_candidate, llm_client)
    except Exception:
        return FALLBACK_RESPONSE
