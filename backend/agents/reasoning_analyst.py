"""
Agent 3: Reasoning & Situation Analyst
Aaqib's file. The 'brain' of CIRO.

Uses gemini-1.5-pro (costs from the $5 credit — worth it here, this is the most important agent).
Cross-references:
  - Live weather data from Open-Meteo (via Saad's weather_service.py)
  - City risk data from pakistan_cities.json
  - Signal history from Agent 2

Produces: severity classification, confidence, plain-English explanation, cascade risks.
"""

import os
import json
import google.generativeai as genai
from services.weather_service import get_weather
from dotenv import load_dotenv

load_dotenv()

genai.configure(api_key=os.environ.get("GEMINI_API_KEY", ""))
_pro_model = genai.GenerativeModel("gemini-1.5-pro")

# City coordinates for weather lookup (fallback coords if geocoding unavailable)
_CITY_COORDS = {
    "islamabad": (33.6844, 73.0479),
    "karachi":   (24.8607, 67.0011),
    "lahore":    (31.5204, 74.3587),
    "hyderabad": (25.3960, 68.3578),
    "peshawar":  (34.0151, 71.5249),
}

# ─── Prompt ─────────────────────────────────────────────────────────────────────

_PROMPT_TEMPLATE = """You are the Reasoning & Situation Analyst for CIRO, a real-time crisis intelligence
system monitoring Pakistani cities. Your analysis will be shown to emergency responders and judges.

You have the following verified information about a detected crisis:

CRISIS INFORMATION:
- Type: {crisis_type}
- Location: {location}, {city}
- City baseline risk level: {risk_level}
- Location in known high-risk zone: {is_high_risk}
- Known high-risk areas in this city: {flood_prone_areas}
- Number of independent reports: {signal_count} within {time_window} minutes
- Signal confidence from detection: {detection_confidence:.0%}

REAL-TIME WEATHER (from Open-Meteo):
{weather_summary}

SAMPLE REPORTS RECEIVED:
{signal_texts}

Based on ALL of the above, produce a deep situational analysis.

Respond ONLY with a raw JSON object — NO markdown, NO code fences, NO text before or after.

JSON schema (all fields required):
{{
  "severity": "LOW | MEDIUM | HIGH | CRITICAL",
  "confidence": <float 0.0 to 1.0>,
  "summary": "one sentence max 15 words — what is happening right now",
  "explanation": "2-3 sentences explaining the full situation, the evidence behind it, and why it is serious",
  "cascade_risks": ["specific secondary risk 1", "specific secondary risk 2", "specific secondary risk 3"],
  "recommended_priority": "IMMEDIATE | URGENT | STANDARD",
  "affected_population_estimate": "rough estimate e.g. ~8,000 citizens"
}}"""


# ─── Main Function ──────────────────────────────────────────────────────────────

async def analyze_situation(crisis_detection: dict, city_data: dict) -> dict:
    """
    Agent 3: Deep reasoning on the detected crisis using real weather + city data.

    Input:
        crisis_detection: full output dict from Agent 2 (crisis_detector)
        city_data: the dict for this city from pakistan_cities.json
                   (pass {} if city not found — fallback handles it)

    Output:
        {
            "severity": str,
            "confidence": float,
            "summary": str,
            "explanation": str,
            "cascade_risks": list[str],
            "recommended_priority": str,
            "affected_population_estimate": str,
            "weather": dict,  ← raw weather dict from Open-Meteo
        }
    """
    crisis_type   = crisis_detection.get("crisis_type", "UNKNOWN")
    location      = crisis_detection.get("location", "Unknown")
    city          = crisis_detection.get("city", "unknown")
    signal_count  = crisis_detection.get("signal_count", 1)
    time_window   = crisis_detection.get("time_window_minutes", 0)
    det_conf      = crisis_detection.get("confidence_score", 0.5)
    contributing  = crisis_detection.get("contributing_signals", [])

    # ── Fetch real weather ──────────────────────────────────────────────────────
    coords = _CITY_COORDS.get(city.lower())
    weather = {}
    if coords:
        weather = await get_weather(coords[0], coords[1])

    # ── City risk context ───────────────────────────────────────────────────────
    flood_prone   = city_data.get("flood_prone_areas", [])
    risk_level    = city_data.get("risk_level", "MEDIUM")
    is_high_risk  = any(
        fp.lower() in location.lower() or location.lower() in fp.lower()
        for fp in flood_prone
    )

    # ── Build weather summary string for prompt ─────────────────────────────────
    if weather and not weather.get("error"):
        weather_summary = (
            f"Temperature: {weather.get('temperature_c')}°C | "
            f"Rainfall: {weather.get('rain_mm_per_hr', 0)} mm/hr | "
            f"Conditions: {weather.get('weather_description', 'N/A')} | "
            f"Wind: {weather.get('wind_speed_kmh', 'N/A')} km/h | "
            f"Flood risk threshold crossed: {weather.get('flood_risk_weather', False)}"
        )
    else:
        weather_summary = "Weather data temporarily unavailable — rely on signal reports only."

    # ── Build signal sample for prompt ─────────────────────────────────────────
    signal_texts = "\n".join(
        f'  - [{s.get("source", "?")}] "{s.get("text", "")}"'
        for s in contributing[:3]
    )

    # ── Call gemini-1.5-pro ─────────────────────────────────────────────────────
    prompt = _PROMPT_TEMPLATE.format(
        crisis_type=crisis_type,
        location=location,
        city=city.title(),
        risk_level=risk_level,
        is_high_risk=is_high_risk,
        flood_prone_areas=", ".join(flood_prone) if flood_prone else "Not mapped",
        signal_count=signal_count,
        time_window=time_window,
        detection_confidence=det_conf,
        weather_summary=weather_summary,
        signal_texts=signal_texts if signal_texts else "  - (no sample texts available)",
    )

    try:
        response = _pro_model.generate_content(prompt)
        raw = response.text.strip().replace("```json", "").replace("```", "").strip()
        analysis = json.loads(raw)

    except json.JSONDecodeError as e:
        print(f"[ReasoningAnalyst] JSON parse error: {e}. Using rule-based fallback.")
        analysis = _rule_based_fallback(
            crisis_type, signal_count, time_window, is_high_risk, weather, det_conf,
            crisis_detection.get("cascade_risks", [])
        )

    except Exception as e:
        print(f"[ReasoningAnalyst] Gemini error: {e}. Using rule-based fallback.")
        analysis = _rule_based_fallback(
            crisis_type, signal_count, time_window, is_high_risk, weather, det_conf,
            crisis_detection.get("cascade_risks", [])
        )

    # Always attach weather dict to output (Orchestrator stores it in trace)
    analysis["weather"] = weather
    return analysis


def _rule_based_fallback(
    crisis_type: str,
    signal_count: int,
    time_window: int,
    is_high_risk: bool,
    weather: dict,
    det_conf: float,
    cascade_risks: list[str],
) -> dict:
    """
    Rule-based severity assessment when Gemini is unavailable.
    Ensures the pipeline never crashes even without an API call.
    """
    rain_mm = weather.get("rain_mm_per_hr", 0) or 0
    flood_risk_weather = weather.get("flood_risk_weather", False)

    # Severity decision tree
    if crisis_type == "FLOOD":
        if signal_count >= 3 and flood_risk_weather:
            severity = "CRITICAL"
        elif signal_count >= 3 or (flood_risk_weather and is_high_risk):
            severity = "HIGH"
        elif signal_count >= 2 or is_high_risk:
            severity = "MEDIUM"
        else:
            severity = "LOW"
    elif crisis_type == "HEATWAVE":
        temp_c = weather.get("temperature_c", 35) or 35
        severity = "CRITICAL" if temp_c >= 47 else "HIGH" if temp_c >= 44 else "MEDIUM"
    elif crisis_type == "ACCIDENT":
        severity = "HIGH" if signal_count >= 2 else "MEDIUM"
    else:
        severity = "HIGH" if signal_count >= 3 else "MEDIUM" if signal_count >= 2 else "LOW"

    confidence = round(min(det_conf + 0.05, 0.92), 2)

    return {
        "severity": severity,
        "confidence": confidence,
        "summary": f"{crisis_type.replace('_', ' ').title()} confirmed — {signal_count} independent reports",
        "explanation": (
            f"{signal_count} independent report(s) received within {time_window} minutes. "
            f"Weather conditions: {weather.get('weather_description', 'N/A')} "
            f"with {rain_mm} mm/hr rainfall. "
            f"Location {'is' if is_high_risk else 'is not'} in a known high-risk zone."
        ),
        "cascade_risks": cascade_risks[:3],
        "recommended_priority": (
            "IMMEDIATE" if severity == "CRITICAL"
            else "URGENT" if severity == "HIGH"
            else "STANDARD"
        ),
        "affected_population_estimate": "~5,000–10,000 citizens",
    }
