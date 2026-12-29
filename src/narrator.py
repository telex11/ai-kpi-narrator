"""Gemini API executive narrator grounded strictly in verified KPI fact packs."""

import json
import os
from google import genai
from google.genai import types


def generate_executive_brief(fact_pack: dict) -> dict:
    """Synthesize a structured executive brief from a verified JSON fact pack."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set. Add it to your .env file.")

    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    client = genai.Client(api_key=api_key)

    system_instruction = (
        "You are an executive AI Analytics narrator. "
        "Write a concise, boardroom-ready brief explaining the KPI movement using ONLY the verified numbers "
        "in the provided JSON fact pack. Never invent, estimate, or recalculate any numbers. "
        "Return JSON with keys: "
        "headline (string), "
        "key_drivers (list of 2-3 concise bullet strings citing exact segments and deltas), "
        "risks_or_watchouts (list of 1-2 concise strings), "
        "recommended_next_checks (list of 2 actionable follow-up checks for the team)."
    )

    prompt = f"Verified KPI Fact Pack:\n```json\n{json.dumps(fact_pack, indent=2)}\n```"

    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            temperature=0.1,
        ),
    )

    return json.loads(response.text)
