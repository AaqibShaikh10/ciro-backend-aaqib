"""
Agent 1: Signal Processor
Aaqib's file. Takes raw, noisy input (Urdu / Roman Urdu / English) and normalizes it
into a structured JSON dict that the rest of the pipeline can work with.

Model: gemini-2.0-flash (free tier — use this freely)
"""

import os
import json
import google.generativeai as genai
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

genai.configure(api_key=os.environ.get("GEMINI_API_KEY", ""))
_model = genai.GenerativeModel("gemini-2.0-flash")

# ─── System Prompt ─────────────────────────────────────────────────────────────

_SYSTEM_PROMPT = """You are a signal normalization agent for CIRO (Crisis Intelligence & Response Orchestrator),
a real-time crisis monitoring system for Pakistani cities.

Your task: analyze the given text — which may be in English, Urdu, or Roman Urdu — and extract
structured crisis information from it.

Common Roman Urdu → English translations you must recognize:
- pani bhar gaya / pani aa gaya = water flooded / filled
- gaariyan phans gayi = vehicles stuck / trapped
- rasta band hai / band kar diya = road is blocked / closed
- hadsa = accident / incident
- garmi = heat / heatwave
- aag lag gayi = fire broke out
- bijli gul = power outage / electricity cut
- zakhmi = injured / wounded
- baarish = rain / rainfall
- nullah overflow = drainage channel overflowed
- bahar mat niklo = don't go outside
- ambulance aa rahi hai = ambulance is coming

Valid event types:
- FLOOD: water flooding, nullah overflow, submerged roads, rain accumulation
- HEATWAVE: extreme heat, heat stroke, high temperature emergency
- ROAD_BLOCKAGE: roads closed by protest, construction, police, or damage
- ACCIDENT: vehicle collision, crash, multi-car incident
- INFRASTRUCTURE: power outage, gas leak, pipeline burst, building collapse
- UNKNOWN: cannot determine from text

Valid cities (lowercase): islamabad, karachi, lahore, hyderabad, peshawar, unknown

Respond ONLY with a raw JSON object — NO markdown, NO code fences, NO explanation text before or after.

JSON schema (all fields required):
{
  "location": "the specific area, sector, landmark, or street mentioned in the text",
  "city": "islamabad | karachi | lahore | hyderabad | peshawar | unknown",
  "event_type": "FLOOD | HEATWAVE | ROAD_BLOCKAGE | ACCIDENT | INFRASTRUCTURE | UNKNOWN",
  "event_keywords": ["list", "of", "2-5", "relevant", "extracted", "keywords"],
  "language_detected": "english | urdu | roman_urdu | mixed",
  "urgency": "LOW | MEDIUM | HIGH",
  "confidence": <float between 0.0 and 1.0>,
  "normalized_description": "one clear English sentence (max 20 words) describing what happened"
}"""


# ─── Main Function ──────────────────────────────────────────────────────────────

async def process_signal(signal: dict) -> dict:
    """
    Agent 1: Normalize a raw signal into structured data.

    Input:
        signal: {
            "text": str,               — the raw report text (required)
            "source": str,             — "Social Media" | "Direct Report" | "Weather Alert"
            "timestamp": Optional[str] — ISO format, defaults to now
            "location": Optional[str]  — pre-supplied location (may be None)
        }

    Output:
        Enriched dict with all original fields PLUS:
        location, city, event_type, event_keywords, language_detected,
        urgency, confidence, normalized_description, raw_text
    """
    text = signal.get("text", "").strip()
    source = signal.get("source", "Unknown")
    timestamp = signal.get("timestamp") or datetime.now(timezone.utc).isoformat()

    user_message = (
        f"Signal source: {source}\n"
        f"Signal text: {text}\n\n"
        f"Extract crisis information from this signal and return JSON only."
    )

    try:
        response = _model.generate_content(
            [{"role": "user", "parts": [_SYSTEM_PROMPT + "\n\n" + user_message]}]
        )
        raw = response.text.strip()

        # Strip markdown code fences if Gemini added them
        raw = raw.replace("```json", "").replace("```", "").strip()

        parsed = json.loads(raw)

    except json.JSONDecodeError as e:
        print(f"[SignalProcessor] JSON parse error: {e}. Raw response: {response.text[:200]}")
        parsed = _fallback_parse(signal)

    except Exception as e:
        print(f"[SignalProcessor] Gemini error: {e}. Using rule-based fallback.")
        parsed = _fallback_parse(signal)

    return {
        "raw_text": text,
        "source": source,
        "timestamp": timestamp,
        **parsed,
    }


def _fallback_parse(signal: dict) -> dict:
    """
    Rule-based fallback if Gemini fails.
    Does basic keyword detection to produce a usable output.
    """
    text = signal.get("text", "").lower()

    # Determine event type by keywords
    if any(w in text for w in ["flood", "pani", "overflow", "nullah", "submerged", "baarish"]):
        event_type = "FLOOD"
    elif any(w in text for w in ["heat", "garmi", "temperature", "degree", "heatwave"]):
        event_type = "HEATWAVE"
    elif any(w in text for w in ["accident", "hadsa", "crash", "collision"]):
        event_type = "ACCIDENT"
    elif any(w in text for w in ["blocked", "band", "closed", "protest", "rasta"]):
        event_type = "ROAD_BLOCKAGE"
    elif any(w in text for w in ["bijli", "power", "gas", "pipeline"]):
        event_type = "INFRASTRUCTURE"
    else:
        event_type = "UNKNOWN"

    # Determine city
    city = "unknown"
    for c in ["islamabad", "karachi", "lahore", "hyderabad", "peshawar"]:
        if c in text:
            city = c
            break

    return {
        "location": signal.get("location") or "Unknown location",
        "city": city,
        "event_type": event_type,
        "event_keywords": [],
        "language_detected": "unknown",
        "urgency": "MEDIUM",
        "confidence": 0.35,
        "normalized_description": signal.get("text", "")[:100],
    }
