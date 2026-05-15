# CIRO — Crisis Intelligence & Response Orchestrator
## AAQIB'S BUILD FILE — Multi-Agent AI Pipeline
### AI Seekho 2026 · Google Antigravity Project File

---

> **HOW TO USE THIS FILE:**
> Feed this entire file into Google Antigravity as your project context (GEMINI.md).
> This is YOUR portion of the backend. Saad has a separate file for the server/API layer.
> You build everything listed here. Saad builds everything outside the `agents/` folder.
> You two merge on Day 3 by placing your `agents/` folder into Saad's `backend/` directory.
> Do NOT touch anything outside `agents/` and `services/trace_logger.py`. That is Saad's territory.

---

## Your Responsibility — What You Own

```
backend/
├── agents/                      ← AAQIB'S TERRITORY
│   ├── __init__.py              ← YOU  (empty init file)
│   ├── orchestrator.py          ← YOU  (runs all 5 agents, returns final crisis dict)
│   ├── signal_processor.py      ← YOU  (Agent 1 — normalize raw signals)
│   ├── crisis_detector.py       ← YOU  (Agent 2 — detect & cluster crisis)
│   ├── reasoning_analyst.py     ← YOU  (Agent 3 — deep reasoning, uses gemini-1.5-pro)
│   ├── action_planner.py        ← YOU  (Agent 4 — generate response actions)
│   └── simulation_engine.py     ← YOU  (Agent 5 — simulate before/after)
│
└── services/
    └── trace_logger.py          ← YOU  (logs every agent step for judges to see)
```

Everything else (`main.py`, `api/`, `models/`, `database/`, `data/`) is Saad's. You read from `data/` files directly but never write to them.

---

## The Contract Between You and Saad

Saad calls your orchestrator from his `routes.py`. This is the **only** connection point between your code and his.

**What Saad calls:**
```python
from agents.orchestrator import run_pipeline

result = await run_pipeline(signals=list_of_signal_dicts)
```

**What your `run_pipeline` MUST return (build your code around this exact shape):**
```python
{
    "id": "CRISIS-001",
    "crisis_type": "URBAN_FLOOD",          # URBAN_FLOOD|HEATWAVE|ROAD_BLOCKAGE|ACCIDENT|INFRASTRUCTURE
    "location": "G-10, Islamabad",
    "lat": 33.6844,
    "lon": 73.0479,
    "severity": "HIGH",                    # LOW|MEDIUM|HIGH|CRITICAL
    "confidence": 0.89,                    # 0.0 to 1.0
    "status": "ACTIVE",                    # always ACTIVE on creation
    "created_at": "2026-05-16T14:23:01Z",
    "summary": "Short one-line summary of what happened",
    "explanation": "Full AI reasoning paragraph (2-3 sentences)",
    "cascade_risks": ["Secondary risk 1", "Secondary risk 2"],
    "contributing_signals": [
        {"source": "Social Media", "text": "...", "time": "14:20"}
    ],
    "actions": [
        {"type": "ROUTE_UPDATE", "from": "...", "via": "...", "to": "...", "priority": 1},
        {"type": "DISPATCH", "unit": "...", "destination": "...", "eta_minutes": 8, "priority": 2},
        {"type": "ALERT", "message": "...", "channels": ["App", "SMS"], "priority": 3},
        {"type": "NOTIFY", "authority": "...", "ticket_id": "...", "priority": 4}
    ],
    "simulation_id": "SIM-001"
}
```

**What you import from Saad (he builds these, you just call them):**

| File | What you import | What it does |
|---|---|---|
| `database/store.py` | `save_crisis(crisis: dict)` | Saves crisis to in-memory store |
| `database/store.py` | `save_simulation(sim: dict)` | Saves simulation result |
| `database/store.py` | `save_trace(trace: dict)` | Saves agent trace for `/api/logs` |
| `services/weather_service.py` | `get_weather(lat, lon) -> dict` | Fetches live weather from Open-Meteo |
| `data/pakistan_cities.json` | (read directly with `open()`) | City risk data + resource locations |
| `data/mock_resources.json` | (read directly with `open()`) | Rescue units, hospitals |
| `data/mock_roads.json` | (read directly with `open()`) | Road network + alternate routes |

**Ask Saad for `pakistan_cities.json` and `weather_service.py` on Day 1** — you need them immediately.

---

## Quick Start (Do This Right Now — 20 Minutes)

```bash
# 1. Download Google Antigravity IDE (free)
# https://antigravity.google/download
# Open this file in Antigravity as GEMINI.md

# 2. Navigate into Saad's backend folder (work inside it)
cd backend

# Activate the venv Saad already created
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# 3. Install YOUR extra dependency (Saad's requirements.txt doesn't have this)
pip install google-generativeai==0.8.0

# 4. Create the agents folder
mkdir agents
touch agents/__init__.py

# 5. Verify your Gemini API key works
python -c "
import os, google.generativeai as genai
genai.configure(api_key='YOUR_KEY_HERE')
model = genai.GenerativeModel('gemini-2.0-flash')
r = model.generate_content('Say hello in one word')
print('Gemini works:', r.text)
"

# 6. Get your free Gemini API key at:
# https://aistudio.google.com/ → Get API Key
# Add it to .env: GEMINI_API_KEY=your_key_here

# 7. Start building — run tests as you go from the backend/ directory:
python -c "import asyncio; from agents.signal_processor import process_signal; ..."
```

---

## Your Extra Dependency

Add this line to `requirements.txt` (tell Saad to add it too):

```
google-generativeai==0.8.0
```

This is the only package Saad's requirements.txt does NOT have. Everything else (fastapi, httpx, pydantic) is already there.

---

## Gemini Model Rule

| Agent | Model | Why |
|---|---|---|
| Agent 1: Signal Processor | `gemini-2.0-flash` | Routine NLP — free, fast |
| Agent 2: Crisis Detector | No Gemini (pure Python) | Logic-based clustering — no LLM needed |
| Agent 3: Reasoning Analyst | `gemini-1.5-pro` | Deep reasoning — worth the credit spend |
| Agent 4: Action Planner | `gemini-2.0-flash` | Alert message generation — free |
| Agent 5: Simulation Engine | No Gemini (pure Python) | Math-based simulation — no LLM needed |

**Your $5 credit is spent ONLY on Agent 3 (gemini-1.5-pro). Use it sparingly.**
Agents 1 and 4 use `gemini-2.0-flash` which is completely free.

---

## File 1: `services/trace_logger.py`

```python
"""
Agent step trace logger for CIRO.
Aaqib's file. Logs every agent's input, reasoning, and output during a pipeline run.
The trace is stored per crisis_id and displayed by judges via GET /api/logs/{crisis_id}.
Saad's store.py provides save_trace() — import it from there.
"""

from datetime import datetime, timezone
from database.store import save_trace


class TraceLogger:
    """
    Collects agent steps during a single pipeline run.
    Usage:
        logger = TraceLogger(crisis_id)
        logger.log_step(1, "SignalProcessorAgent", input_data, reasoning, output_data)
        logger.log_step(2, "CrisisDetectorAgent", ...)
        ...
        logger.finalize()  # saves to store
    """

    def __init__(self, crisis_id: str):
        self.crisis_id = crisis_id
        self.trace_id = f"TRACE-{crisis_id}"
        self.steps: list[dict] = []

    def log_step(
        self,
        step_number: int,
        agent_name: str,
        input_data: dict,
        reasoning: str,
        output_data: dict,
    ):
        """
        Log a single agent step.

        Args:
            step_number: 1 through 5
            agent_name: e.g. "SignalProcessorAgent"
            input_data: dict of what this agent received
            reasoning: plain English explanation of what this agent concluded and why
            output_data: dict of what this agent produced
        """
        step = {
            "step": step_number,
            "agent": agent_name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "input": input_data,
            "reasoning": reasoning,
            "output": output_data,
        }
        self.steps.append(step)
        print(f"  [Trace] Step {step_number} — {agent_name}: {reasoning[:100]}...")

    def finalize(self) -> dict:
        """
        Save the complete trace to the store.
        Call this at the end of the pipeline, after all 5 agents have run.
        Returns the full trace dict.
        """
        trace = {
            "trace_id": self.trace_id,
            "crisis_id": self.crisis_id,
            "steps": self.steps,
            "total_steps": len(self.steps),
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }
        save_trace(trace)
        print(f"  [Trace] Trace finalized and saved: {self.trace_id} ({len(self.steps)} steps)")
        return trace
```

---

## File 2: `agents/__init__.py`

```python
# agents package — CIRO Multi-Agent Pipeline
# Aaqib's agents. Saad calls run_pipeline() from orchestrator.py.
```

---

## File 3: `agents/signal_processor.py`

```python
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
```

---

## File 4: `agents/crisis_detector.py`

```python
"""
Agent 2: Crisis Detector
Aaqib's file. Clusters multiple processed signals to detect if a crisis is forming.

This agent uses PURE PYTHON logic — no Gemini call needed here.
Speed matters: this runs on every batch of signals, so keep it fast.

Key features:
  - Clusters signals by location and event type
  - Scores confidence based on signal count + source diversity
  - Cascade detection: predicts secondary crises (flood → traffic, power, etc.)
"""

from datetime import datetime, timezone


# ─── Crisis Classification Keywords ────────────────────────────────────────────

CRISIS_KEYWORDS = {
    "FLOOD": [
        "flood", "pani", "bhar gaya", "overflow", "submerged", "nullah",
        "waterlogged", "rain", "baarish", "water", "drainage",
    ],
    "HEATWAVE": [
        "heat", "garmi", "temperature", "degree", "celsius",
        "heat stroke", "collapsed", "hot", "47", "48", "45",
    ],
    "ROAD_BLOCKAGE": [
        "blocked", "band", "protest", "blockage", "closed",
        "closure", "barricade", "rasta band", "road closed",
    ],
    "ACCIDENT": [
        "accident", "hadsa", "crash", "collision", "vehicle",
        "truck", "bus", "zakhmi", "injured", "multi-car",
    ],
    "INFRASTRUCTURE": [
        "bijli", "power", "electricity", "gas", "pipeline",
        "explosion", "outage", "gul", "burst",
    ],
}

# Cascade risks for each crisis type
CASCADE_RULES = {
    "FLOOD": [
        "Traffic gridlock on major roads near affected area",
        "Possible power disruption near grid stations",
        "Risk of waterborne disease outbreak in coming days",
        "Potential displacement of residents in low-lying areas",
    ],
    "HEATWAVE": [
        "Increased hospital admissions expected",
        "Power grid overload due to high AC demand",
        "Risk of water shortage in affected areas",
    ],
    "ACCIDENT": [
        "Traffic congestion on surrounding roads",
        "Emergency service route blockage to nearby areas",
    ],
    "ROAD_BLOCKAGE": [
        "Diversion of emergency vehicles causing delays",
        "Supply chain disruption to nearby commercial areas",
    ],
    "INFRASTRUCTURE": [
        "Cascading utility failures possible",
        "Evacuation of nearby residential areas may be required",
    ],
    "UNKNOWN": [
        "Situation unclear — increased monitoring recommended",
    ],
}


# ─── Helper Functions ───────────────────────────────────────────────────────────

def _score_event_type(signals: list[dict]) -> str:
    """
    Determine dominant crisis type by counting keyword matches across all signals.
    Agent 1's classified event_type is weighted 3x over raw keyword matches.
    """
    scores = {crisis_type: 0 for crisis_type in CRISIS_KEYWORDS}

    for signal in signals:
        # Combine raw text + normalized description for matching
        text = (
            signal.get("raw_text", "") + " " +
            signal.get("normalized_description", "")
        ).lower()

        for crisis_type, keywords in CRISIS_KEYWORDS.items():
            for kw in keywords:
                if kw.lower() in text:
                    scores[crisis_type] += 1

        # Agent 1's classification is most reliable — weight it heavily
        agent1_type = signal.get("event_type", "UNKNOWN")
        if agent1_type in scores:
            scores[agent1_type] += 3

    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "UNKNOWN"


def _extract_primary_location(signals: list[dict]) -> tuple[str, str]:
    """
    Find the most frequently mentioned location and city across all signals.
    Returns: (location_str, city_str)
    """
    city_counts: dict[str, int] = {}
    location_counts: dict[str, int] = {}

    for signal in signals:
        city = signal.get("city", "unknown")
        if city and city != "unknown":
            city_counts[city] = city_counts.get(city, 0) + 1

        location = signal.get("location", "")
        if location and location not in ("Unknown location", "Unknown", ""):
            location_counts[location] = location_counts.get(location, 0) + 1

    primary_city = max(city_counts, key=city_counts.get) if city_counts else "unknown"
    primary_location = (
        max(location_counts, key=location_counts.get)
        if location_counts else "Unknown location"
    )

    return primary_location, primary_city


def _calculate_confidence(signals: list[dict]) -> float:
    """
    Confidence score based on:
      - Number of independent signals (more = more confident, max 0.85)
      - Source diversity (social + weather + direct report = higher)
      - Average confidence from Agent 1 across all signals
    """
    n = len(signals)

    # Base score scales with signal count, capped at 0.85
    base = min(0.45 + (n * 0.12), 0.85)

    # Bonus for different source types
    sources = set(s.get("source", "Unknown") for s in signals)
    diversity_bonus = 0.04 * max(0, len(sources) - 1)

    # Factor in Agent 1's per-signal confidence
    avg_agent1_confidence = (
        sum(float(s.get("confidence", 0.5)) for s in signals) / n
        if n > 0 else 0.5
    )
    confidence_factor = (avg_agent1_confidence - 0.5) * 0.15

    final = base + diversity_bonus + confidence_factor
    return round(min(final, 0.97), 2)


def _calculate_time_window(signals: list[dict]) -> int:
    """Calculate the time span in minutes between earliest and latest signal."""
    timestamps = [s.get("timestamp", "") for s in signals if s.get("timestamp")]
    if len(timestamps) < 2:
        return 0
    try:
        times = sorted([
            datetime.fromisoformat(t.replace("Z", "+00:00"))
            for t in timestamps
        ])
        delta_minutes = abs((times[-1] - times[0]).total_seconds() / 60)
        return int(delta_minutes)
    except Exception:
        return 0


# ─── Main Function ──────────────────────────────────────────────────────────────

async def detect_crisis(processed_signals: list[dict]) -> dict:
    """
    Agent 2: Detect and classify a crisis from a batch of processed signals.

    Input:
        processed_signals: list of dicts from Agent 1 (signal_processor.process_signal)

    Output:
        {
            "crisis_type": str,
            "location": str,
            "city": str,
            "confidence_score": float,
            "contributing_signals": list[dict],
            "cascade_risks": list[str],
            "signal_count": int,
            "time_window_minutes": int,
        }
    """
    if not processed_signals:
        return {
            "crisis_type": "UNKNOWN",
            "location": "Unknown",
            "city": "unknown",
            "confidence_score": 0.0,
            "contributing_signals": [],
            "cascade_risks": [],
            "signal_count": 0,
            "time_window_minutes": 0,
        }

    crisis_type = _score_event_type(processed_signals)
    location, city = _extract_primary_location(processed_signals)
    confidence = _calculate_confidence(processed_signals)
    time_window = _calculate_time_window(processed_signals)

    # Build contributing_signals list (shown in the app and to judges)
    contributing = []
    for s in processed_signals:
        ts = s.get("timestamp", "")
        # Extract HH:MM from ISO timestamp for display
        time_str = ts[11:16] if len(ts) >= 16 else ts
        contributing.append({
            "source": s.get("source", "Unknown"),
            "text": s.get("raw_text", ""),
            "time": time_str,
        })

    # Cascade risks from rules table
    cascade_risks = CASCADE_RULES.get(crisis_type, CASCADE_RULES["UNKNOWN"])[:3]

    return {
        "crisis_type": crisis_type,
        "location": location,
        "city": city,
        "confidence_score": confidence,
        "contributing_signals": contributing,
        "cascade_risks": cascade_risks,
        "signal_count": len(processed_signals),
        "time_window_minutes": time_window,
    }
```

---

## File 5: `agents/reasoning_analyst.py`

```python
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
```

---

## File 6: `agents/action_planner.py`

```python
"""
Agent 4: Action Planner
Aaqib's file. Generates a coordinated crisis response plan.

Uses:
  - mock_resources.json (Saad's file) to find nearest rescue units and hospitals
  - mock_roads.json (Saad's file) to find alternate routes
  - pakistan_cities.json (Saad's file) for city coordinates
  - gemini-2.0-flash (free) to generate public alert message text

Returns: a list of action dicts that Agent 5 will simulate.
"""

import os
import json
import math
import uuid
import google.generativeai as genai
from datetime import datetime, timezone

genai.configure(api_key=os.environ.get("GEMINI_API_KEY", ""))
_model = genai.GenerativeModel("gemini-2.0-flash")

# ─── Load data files once at module import ──────────────────────────────────────

_BASE_DIR = os.path.dirname(__file__)
_DATA_DIR = os.path.join(_BASE_DIR, "../data")


def _load_json(filename: str) -> dict | list:
    path = os.path.join(_DATA_DIR, filename)
    try:
        with open(path) as f:
            return json.load(f)
    except Exception as e:
        print(f"[ActionPlanner] WARNING: Could not load {filename}: {e}")
        return {}


_RESOURCES = _load_json("mock_resources.json")
_ROADS     = _load_json("mock_roads.json")
_CITIES    = _load_json("pakistan_cities.json")

# ─── Authority notification mapping ────────────────────────────────────────────

_AUTHORITY_MAP = {
    "FLOOD":          "NDMA Emergency Operations Centre",
    "HEATWAVE":       "Provincial Disaster Management Authority (PDMA)",
    "ACCIDENT":       "Traffic Police Emergency Wing",
    "ROAD_BLOCKAGE":  "City Traffic Police HQ",
    "INFRASTRUCTURE": "WAPDA / Utility Emergency Desk",
    "UNKNOWN":        "Local Emergency Coordination Cell",
}


# ─── Helper: Haversine distance ─────────────────────────────────────────────────

def _distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in kilometres between two lat/lon points."""
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    return R * 2 * math.asin(math.sqrt(a))


# ─── Helper: Find nearest rescue unit ───────────────────────────────────────────

def _find_nearest_rescue_unit(city: str, ref_lat: float, ref_lon: float) -> dict | None:
    """Find the nearest available rescue unit in the given city."""
    units = [
        u for u in _RESOURCES.get("rescue_units", [])
        if u.get("city") == city and u.get("status") == "available"
    ]
    if not units:
        return None
    units.sort(key=lambda u: _distance_km(ref_lat, ref_lon, u["lat"], u["lon"]))
    return units[0]


# ─── Helper: Find nearest hospital ──────────────────────────────────────────────

def _find_nearest_hospital(city: str, ref_lat: float, ref_lon: float) -> dict | None:
    """Find the nearest hospital in the given city."""
    hospitals = [h for h in _RESOURCES.get("hospitals", []) if h.get("city") == city]
    if not hospitals:
        return None
    hospitals.sort(key=lambda h: _distance_km(ref_lat, ref_lon, h["lat"], h["lon"]))
    return hospitals[0]


# ─── Helper: Find alternate route ───────────────────────────────────────────────

def _find_alternate_route(city: str) -> dict | None:
    """Return the most relevant road/alternate route for the given city."""
    city_roads = _ROADS.get(city, [])
    return city_roads[0] if city_roads else None


# ─── Helper: Generate alert message with Gemini ──────────────────────────────────

async def _generate_alert_message(
    crisis_type: str, location: str, city: str, severity: str
) -> str:
    """Use gemini-2.0-flash to write a concise, actionable public safety alert."""
    prompt = (
        f"Write a public safety alert message (exactly 2 sentences, plain text, no symbols) for:\n"
        f"Crisis: {crisis_type.replace('_', ' ')}\n"
        f"Location: {location}, {city.title()}\n"
        f"Severity: {severity}\n\n"
        f"Sentence 1: Describe what is happening and where.\n"
        f"Sentence 2: Tell citizens what they should do right now.\n"
        f"Return ONLY the 2-sentence alert text. No labels, no formatting."
    )
    try:
        response = _model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"[ActionPlanner] Alert message generation failed: {e}. Using template.")
        return (
            f"Emergency alert: {crisis_type.replace('_', ' ').title()} reported at {location}, {city.title()}. "
            f"Please follow official instructions and stay away from the affected area."
        )


# ─── Main Function ──────────────────────────────────────────────────────────────

async def plan_actions(crisis_detection: dict, analysis: dict) -> list[dict]:
    """
    Agent 4: Generate a coordinated response action plan.

    Input:
        crisis_detection: output from Agent 2 (crisis_detector)
        analysis: output from Agent 3 (reasoning_analyst)

    Output:
        list of action dicts. Each action has a "type" field:
          ROUTE_UPDATE   — alternate traffic route
          DISPATCH       — rescue unit assignment
          ALERT          — public safety message
          NOTIFY         — authority ticket creation
          HOSPITAL_ALERT — hospital put on standby (accident/heatwave only)
    """
    city       = crisis_detection.get("city", "unknown")
    location   = crisis_detection.get("location", "Unknown")
    crisis_type = crisis_detection.get("crisis_type", "UNKNOWN")
    severity   = analysis.get("severity", "MEDIUM")

    # Get city centre coordinates for distance calculations
    city_info = _CITIES.get(city, {})
    city_lat  = city_info.get("lat", 33.6844)
    city_lon  = city_info.get("lon", 73.0479)

    # Estimate citizens reachable by alert (larger cities = bigger reach)
    alert_reach = {
        "karachi": 18000, "lahore": 15000, "islamabad": 10000,
        "hyderabad": 6000, "peshawar": 5000,
    }.get(city, 5000)

    actions = []

    # ── Action 1: Traffic rerouting (not for heatwave) ──────────────────────────
    if crisis_type in ("FLOOD", "ROAD_BLOCKAGE", "ACCIDENT"):
        route = _find_alternate_route(city)
        if route:
            actions.append({
                "type": "ROUTE_UPDATE",
                "from": location,
                "via": route.get("alternate_route", "Alternate road"),
                "to": "City centre",
                "description": route.get("alternate_description", "Use alternate route to avoid affected area."),
                "congestion_reduction_estimate": route.get("congestion_reduction_estimate", 0.45),
                "affected_road": route.get("road_name", "Main road"),
                "priority": 1,
            })

    # ── Action 2: Emergency rescue unit dispatch ─────────────────────────────────
    unit = _find_nearest_rescue_unit(city, city_lat, city_lon)
    if unit:
        dist_km = _distance_km(city_lat, city_lon, unit["lat"], unit["lon"])
        # Assume 30 km/h average speed for emergency vehicles in traffic
        eta_minutes = max(5, int(dist_km / 0.5))
        actions.append({
            "type": "DISPATCH",
            "unit": unit["name"],
            "unit_id": unit.get("id", ""),
            "destination": location,
            "eta_minutes": eta_minutes,
            "contact": unit.get("contact", ""),
            "unit_capacity": unit.get("capacity", 0),
            "priority": 2,
        })

    # ── Action 3: Public alert ────────────────────────────────────────────────────
    alert_message = await _generate_alert_message(crisis_type, location, city, severity)
    actions.append({
        "type": "ALERT",
        "message": alert_message,
        "channels": ["App", "SMS"],
        "estimated_reach": alert_reach,
        "priority": 3,
    })

    # ── Action 4: Authority notification ─────────────────────────────────────────
    ticket_id = f"{city[:3].upper()}-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M')}-{str(uuid.uuid4())[:4].upper()}"
    actions.append({
        "type": "NOTIFY",
        "authority": _AUTHORITY_MAP.get(crisis_type, "Emergency Coordination Cell"),
        "ticket_id": ticket_id,
        "severity": severity,
        "location": location,
        "city": city,
        "priority": 4,
    })

    # ── Action 5: Hospital standby (accident or heatwave only) ───────────────────
    if crisis_type in ("ACCIDENT", "HEATWAVE"):
        hospital = _find_nearest_hospital(city, city_lat, city_lon)
        if hospital:
            actions.append({
                "type": "HOSPITAL_ALERT",
                "hospital": hospital["name"],
                "beds_available": hospital.get("beds_available", 0),
                "emergency_capable": hospital.get("emergency", True),
                "coordinates": f"{hospital['lat']}, {hospital['lon']}",
                "priority": 5,
            })

    return actions
```

---

## File 7: `agents/simulation_engine.py`

```python
"""
Agent 5: Simulation Engine
Aaqib's file. Simulates the execution of the action plan and shows before/after state.

This is the most visually impressive part of CIRO for judges — it shows
quantified impact: congestion reduced by X%, Y citizens notified, Z units deployed.

Pure Python — no Gemini call needed. Speed matters here.
"""

import uuid
from datetime import datetime, timezone


# ─── Before State Calculation ───────────────────────────────────────────────────

def _compute_before_state(crisis_detection: dict, analysis: dict) -> dict:
    """
    Compute a realistic 'before' state based on crisis severity and type.
    These numbers represent the situation BEFORE any CIRO actions are taken.
    """
    severity    = analysis.get("severity", "MEDIUM")
    crisis_type = crisis_detection.get("crisis_type", "UNKNOWN")

    # Baseline parameters per severity level
    severity_params = {
        "CRITICAL": {"congestion": 0.95, "stranded": 80, "clearance_hrs": 6.0},
        "HIGH":     {"congestion": 0.87, "stranded": 47, "clearance_hrs": 4.0},
        "MEDIUM":   {"congestion": 0.65, "stranded": 20, "clearance_hrs": 2.5},
        "LOW":      {"congestion": 0.35, "stranded": 5,  "clearance_hrs": 1.0},
    }
    params = severity_params.get(severity, severity_params["MEDIUM"])

    # Heatwave doesn't cause traffic congestion or stranded vehicles
    if crisis_type == "HEATWAVE":
        params = {**params, "congestion": 0.20, "stranded": 0}

    # Infrastructure outage causes moderate congestion (traffic signals down)
    if crisis_type == "INFRASTRUCTURE":
        params = {**params, "congestion": min(params["congestion"], 0.65)}

    return {
        "congestion_level": params["congestion"],
        "stranded_vehicles": params["stranded"],
        "emergency_units_deployed": 0,
        "citizens_alerted": 0,
        "estimated_clearance_hours": params["clearance_hrs"],
    }


# ─── After State Calculation ─────────────────────────────────────────────────────

def _compute_after_state(before: dict, actions: list[dict]) -> dict:
    """
    Apply each action's effect to compute the 'after' state.
    Each action type has a realistic impact on the state variables.
    """
    congestion    = before["congestion_level"]
    stranded      = before["stranded_vehicles"]
    units_deployed = 0
    citizens_alerted = 0
    clearance_hrs = before["estimated_clearance_hours"]

    for action in actions:
        action_type = action.get("type")

        if action_type == "ROUTE_UPDATE":
            # Rerouting reduces congestion and stranded vehicle count
            reduction = action.get("congestion_reduction_estimate", 0.45)
            congestion = round(congestion * (1.0 - reduction), 3)
            stranded   = int(stranded * 0.70)

        elif action_type == "DISPATCH":
            # Rescue unit reduces stranded count and speeds up clearance
            units_deployed += 1
            stranded       = max(0, int(stranded * 0.75))
            clearance_hrs  = round(clearance_hrs * 0.70, 1)

        elif action_type == "ALERT":
            # Alert reaches estimated population
            citizens_alerted += action.get("estimated_reach", 5000)

        elif action_type == "HOSPITAL_ALERT":
            # Hospital standby doesn't change traffic but speeds case handling
            clearance_hrs = round(clearance_hrs * 0.90, 1)

        elif action_type == "NOTIFY":
            # Authority notification improves clearance time
            clearance_hrs = round(clearance_hrs * 0.85, 1)

    return {
        "congestion_level": max(0.05, round(congestion, 2)),
        "stranded_vehicles": max(0, stranded),
        "emergency_units_deployed": units_deployed,
        "citizens_alerted": citizens_alerted,
        "estimated_clearance_hours": max(0.5, round(clearance_hrs, 1)),
    }


# ─── Step Description Templates ──────────────────────────────────────────────────

_STEP_DESCRIPTIONS = {
    "ROUTE_UPDATE": lambda a: (
        f"Traffic rerouted via {a.get('via', 'alternate route')} — "
        f"congestion easing on {a.get('affected_road', 'main road')}"
    ),
    "DISPATCH": lambda a: (
        f"{a.get('unit', 'Rescue unit')} dispatched to {a.get('destination', 'affected area')} "
        f"— ETA {a.get('eta_minutes', '?')} minutes"
    ),
    "ALERT": lambda a: (
        f"Public alert sent to ~{a.get('estimated_reach', 0):,} citizens "
        f"via {' + '.join(a.get('channels', ['App']))}"
    ),
    "NOTIFY": lambda a: (
        f"Ticket {a.get('ticket_id', 'N/A')} created for {a.get('authority', 'authority')} "
        f"— {a.get('severity', '')} severity flagged"
    ),
    "HOSPITAL_ALERT": lambda a: (
        f"{a.get('hospital', 'Hospital')} put on emergency standby "
        f"({a.get('beds_available', 0)} beds available)"
    ),
}


# ─── Main Function ──────────────────────────────────────────────────────────────

async def run_simulation(
    crisis_detection: dict,
    analysis: dict,
    actions: list[dict],
    crisis_id: str,
) -> dict:
    """
    Agent 5: Simulate the action plan execution and compute before/after impact.

    Input:
        crisis_detection: from Agent 2
        analysis: from Agent 3
        actions: from Agent 4
        crisis_id: the crisis this simulation belongs to

    Output:
        {
            "simulation_id": str,
            "crisis_id": str,
            "before": SimulationState dict,
            "steps": list of step dicts (one per action),
            "after": SimulationState dict,
            "outcome_summary": str,
        }
    """
    simulation_id = f"SIM-{str(uuid.uuid4())[:8].upper()}"

    before = _compute_before_state(crisis_detection, analysis)
    after  = _compute_after_state(before, actions)

    # Build step-by-step log (each action becomes one simulation step)
    steps = []
    for i, action in enumerate(actions):
        action_type = action.get("type", "UNKNOWN")
        describe = _STEP_DESCRIPTIONS.get(action_type)
        description = describe(action) if describe else f"{action_type} executed"

        steps.append({
            "step": i + 1,
            "action": description,
            "type": action_type,
            "timestamp": f"+{i * 2}min",  # Simulated elapsed time
        })

    # Calculate outcome metrics for the summary
    congestion_before = before["congestion_level"]
    congestion_after  = after["congestion_level"]

    if congestion_before > 0:
        congestion_reduction_pct = int(
            (congestion_before - congestion_after) / congestion_before * 100
        )
    else:
        congestion_reduction_pct = 0

    units   = after["emergency_units_deployed"]
    alerted = after["citizens_alerted"]

    outcome_summary = (
        f"Congestion reduced by {congestion_reduction_pct}%. "
        f"{units} rescue unit{'s' if units != 1 else ''} responding. "
        f"{alerted:,} citizens notified."
    )

    return {
        "simulation_id": simulation_id,
        "crisis_id": crisis_id,
        "before": before,
        "steps": steps,
        "after": after,
        "outcome_summary": outcome_summary,
    }
```

---

## File 8: `agents/orchestrator.py`

```python
"""
Orchestrator: Runs the full 5-agent CIRO pipeline end-to-end.
Aaqib's file. This is the ONLY function Saad calls from his routes.py.

Pipeline flow:
  Input signals
      ↓
  Agent 1: SignalProcessor  — normalize each signal (gemini-2.0-flash)
      ↓
  Agent 2: CrisisDetector   — cluster & classify crisis (pure Python)
      ↓
  Agent 3: ReasoningAnalyst — severity + explanation (gemini-1.5-pro)
      ↓
  Agent 4: ActionPlanner    — response plan (gemini-2.0-flash + data files)
      ↓
  Agent 5: SimulationEngine — before/after simulation (pure Python)
      ↓
  Save crisis, simulation, trace to Saad's store
      ↓
  Return full crisis dict to Saad's routes.py
"""

import os
import json
import uuid
from datetime import datetime, timezone

from agents.signal_processor   import process_signal
from agents.crisis_detector    import detect_crisis
from agents.reasoning_analyst  import analyze_situation
from agents.action_planner     import plan_actions
from agents.simulation_engine  import run_simulation
from services.trace_logger     import TraceLogger
from database.store            import save_crisis, save_simulation

# ─── Load cities data once at module level ──────────────────────────────────────

_BASE_DIR    = os.path.dirname(__file__)
_CITIES_PATH = os.path.join(_BASE_DIR, "../data/pakistan_cities.json")

def _load_cities() -> dict:
    try:
        with open(_CITIES_PATH) as f:
            return json.load(f)
    except Exception as e:
        print(f"[Orchestrator] WARNING: Could not load pakistan_cities.json: {e}")
        return {}

_CITIES = _load_cities()


# ─── Main Entry Point ───────────────────────────────────────────────────────────

async def run_pipeline(signals: list[dict]) -> dict:
    """
    Run the complete CIRO multi-agent pipeline.

    This is the ONLY public function in this file. Saad calls it from routes.py.

    Input:
        signals: list of raw signal dicts, each containing:
            {
                "text": str,               ← the report text (required)
                "source": str,             ← "Social Media" | "Direct Report" | "Weather Alert"
                "timestamp": Optional[str] ← ISO format; defaults to now
                "location": Optional[str]  ← optional pre-supplied location
            }

    Output:
        Full crisis dict saved to store and returned to caller.
        Shape matches the contract defined at the top of this file.
    """
    if not signals:
        raise ValueError("[Orchestrator] run_pipeline called with empty signals list.")

    # Generate a unique crisis ID for this entire pipeline run
    crisis_id = f"CRISIS-{str(uuid.uuid4())[:8].upper()}"
    logger    = TraceLogger(crisis_id)

    print(f"\n{'='*60}")
    print(f"[Orchestrator] Pipeline START — {crisis_id}")
    print(f"[Orchestrator] Processing {len(signals)} signal(s)...")
    print(f"{'='*60}")

    # ╔══════════════════════════════════════════════════════════╗
    # ║  AGENT 1: Signal Processor                              ║
    # ╚══════════════════════════════════════════════════════════╝
    print("\n[Agent 1] Signal Processor — normalizing signals...")
    processed_signals = []
    for sig in signals:
        processed = await process_signal(sig)
        processed_signals.append(processed)
        print(f"  → [{processed.get('source')}] {processed.get('event_type')} "
              f"at {processed.get('location')} (confidence: {processed.get('confidence', 0):.0%})")

    logger.log_step(
        step_number=1,
        agent_name="SignalProcessorAgent",
        input_data={
            "signal_count": len(signals),
            "sources": [s.get("source", "Unknown") for s in signals],
        },
        reasoning=(
            f"Processed {len(signals)} signal(s). "
            f"Languages detected: {set(s.get('language_detected', 'unknown') for s in processed_signals)}. "
            f"Event types extracted: {set(s.get('event_type', 'UNKNOWN') for s in processed_signals)}. "
            f"Average confidence: {sum(s.get('confidence', 0) for s in processed_signals) / len(processed_signals):.0%}."
        ),
        output_data={
            "processed_count": len(processed_signals),
            "signals": [
                {
                    "location": s.get("location"),
                    "city": s.get("city"),
                    "event_type": s.get("event_type"),
                    "confidence": s.get("confidence"),
                    "language": s.get("language_detected"),
                }
                for s in processed_signals
            ],
        },
    )

    # ╔══════════════════════════════════════════════════════════╗
    # ║  AGENT 2: Crisis Detector                               ║
    # ╚══════════════════════════════════════════════════════════╝
    print("\n[Agent 2] Crisis Detector — clustering and classifying...")
    crisis_detection = await detect_crisis(processed_signals)
    print(f"  → Crisis type: {crisis_detection['crisis_type']}")
    print(f"  → Location: {crisis_detection['location']}, {crisis_detection['city']}")
    print(f"  → Detection confidence: {crisis_detection['confidence_score']:.0%}")
    print(f"  → Cascade risks: {len(crisis_detection['cascade_risks'])} identified")

    logger.log_step(
        step_number=2,
        agent_name="CrisisDetectorAgent",
        input_data={
            "signals_count": len(processed_signals),
            "time_window_minutes": crisis_detection.get("time_window_minutes", 0),
        },
        reasoning=(
            f"{crisis_detection['signal_count']} signals clustered by location and event type. "
            f"Dominant crisis: {crisis_detection['crisis_type']}. "
            f"Primary location: {crisis_detection['location']}, {crisis_detection['city'].title()}. "
            f"Source diversity: {len(set(s['source'] for s in crisis_detection['contributing_signals']))} source type(s). "
            f"Detection confidence: {crisis_detection['confidence_score']:.0%}."
        ),
        output_data={
            "crisis_type": crisis_detection["crisis_type"],
            "location": crisis_detection["location"],
            "city": crisis_detection["city"],
            "confidence_score": crisis_detection["confidence_score"],
            "cascade_risks": crisis_detection["cascade_risks"],
        },
    )

    # ╔══════════════════════════════════════════════════════════╗
    # ║  AGENT 3: Reasoning Analyst (gemini-1.5-pro)            ║
    # ╚══════════════════════════════════════════════════════════╝
    print("\n[Agent 3] Reasoning Analyst — deep analysis with gemini-1.5-pro + live weather...")
    city      = crisis_detection.get("city", "unknown")
    city_data = _CITIES.get(city, {})
    analysis  = await analyze_situation(crisis_detection, city_data)
    print(f"  → Severity: {analysis['severity']}")
    print(f"  → Confidence: {analysis['confidence']:.0%}")
    print(f"  → Summary: {analysis.get('summary', '')}")
    weather = analysis.get("weather", {})
    if weather:
        print(f"  → Weather: {weather.get('weather_description', 'N/A')}, "
              f"{weather.get('rain_mm_per_hr', 0)} mm/hr rain")

    logger.log_step(
        step_number=3,
        agent_name="ReasoningAnalystAgent",
        input_data={
            "crisis_type": crisis_detection["crisis_type"],
            "city": city,
            "weather_rain_mm": weather.get("rain_mm_per_hr", 0),
            "weather_description": weather.get("weather_description", "N/A"),
            "city_risk_level": city_data.get("risk_level", "MEDIUM"),
        },
        reasoning=(
            f"Severity assessed as {analysis['severity']} with {analysis['confidence']:.0%} confidence. "
            f"Weather: {weather.get('weather_description', 'N/A')} with "
            f"{weather.get('rain_mm_per_hr', 0)} mm/hr rainfall. "
            f"Flood risk threshold crossed: {weather.get('flood_risk_weather', False)}. "
            f"Priority: {analysis.get('recommended_priority', 'URGENT')}."
        ),
        output_data={
            "severity": analysis["severity"],
            "confidence": analysis["confidence"],
            "summary": analysis.get("summary", ""),
            "explanation": analysis.get("explanation", ""),
            "cascade_risks": analysis.get("cascade_risks", []),
            "recommended_priority": analysis.get("recommended_priority", "URGENT"),
            "affected_population_estimate": analysis.get("affected_population_estimate", "Unknown"),
        },
    )

    # ╔══════════════════════════════════════════════════════════╗
    # ║  AGENT 4: Action Planner (gemini-2.0-flash)             ║
    # ╚══════════════════════════════════════════════════════════╝
    print("\n[Agent 4] Action Planner — generating response plan...")
    actions = await plan_actions(crisis_detection, analysis)
    print(f"  → Generated {len(actions)} actions: {[a['type'] for a in actions]}")

    logger.log_step(
        step_number=4,
        agent_name="ActionPlannerAgent",
        input_data={
            "severity": analysis["severity"],
            "crisis_type": crisis_detection["crisis_type"],
            "city": city,
            "location": crisis_detection["location"],
        },
        reasoning=(
            f"Generated {len(actions)} response actions for "
            f"{analysis['severity']} severity {crisis_detection['crisis_type']}. "
            f"Action types: {[a['type'] for a in actions]}. "
            f"Rescue unit assigned: {next((a.get('unit') for a in actions if a['type'] == 'DISPATCH'), 'None')}."
        ),
        output_data={
            "action_count": len(actions),
            "actions": [
                {
                    "type": a["type"],
                    "priority": a.get("priority"),
                    "key_detail": (
                        a.get("via") or a.get("unit") or
                        a.get("authority") or a.get("hospital") or
                        f"~{a.get('estimated_reach', 0):,} citizens"
                    ),
                }
                for a in actions
            ],
        },
    )

    # ╔══════════════════════════════════════════════════════════╗
    # ║  AGENT 5: Simulation Engine                             ║
    # ╚══════════════════════════════════════════════════════════╝
    print("\n[Agent 5] Simulation Engine — computing before/after impact...")
    simulation = await run_simulation(crisis_detection, analysis, actions, crisis_id)
    print(f"  → Simulation ID: {simulation['simulation_id']}")
    print(f"  → Before: congestion {simulation['before']['congestion_level']:.0%}, "
          f"{simulation['before']['stranded_vehicles']} stranded vehicles")
    print(f"  → After:  congestion {simulation['after']['congestion_level']:.0%}, "
          f"{simulation['after']['stranded_vehicles']} stranded vehicles")
    print(f"  → Outcome: {simulation['outcome_summary']}")

    logger.log_step(
        step_number=5,
        agent_name="SimulationEngineAgent",
        input_data={
            "action_count": len(actions),
            "crisis_id": crisis_id,
            "severity": analysis["severity"],
        },
        reasoning=(
            f"Simulated {len(simulation['steps'])} action steps. "
            f"Congestion: {simulation['before']['congestion_level']:.0%} → "
            f"{simulation['after']['congestion_level']:.0%}. "
            f"Stranded vehicles: {simulation['before']['stranded_vehicles']} → "
            f"{simulation['after']['stranded_vehicles']}. "
            f"{simulation['outcome_summary']}"
        ),
        output_data={
            "simulation_id": simulation["simulation_id"],
            "before": simulation["before"],
            "after": simulation["after"],
            "steps": simulation["steps"],
            "outcome_summary": simulation["outcome_summary"],
        },
    )

    # ╔══════════════════════════════════════════════════════════╗
    # ║  SAVE TO STORE + FINALIZE TRACE                         ║
    # ╚══════════════════════════════════════════════════════════╝
    print("\n[Orchestrator] Saving simulation and trace to store...")
    save_simulation(simulation)
    logger.finalize()   # saves trace to store via save_trace()

    # ╔══════════════════════════════════════════════════════════╗
    # ║  ASSEMBLE FINAL CRISIS DICT (matches Saad's contract)   ║
    # ╚══════════════════════════════════════════════════════════╝
    lat = city_data.get("lat", 33.6844)
    lon = city_data.get("lon", 73.0479)

    crisis = {
        "id":                   crisis_id,
        "crisis_type":          crisis_detection["crisis_type"],
        "location":             crisis_detection["location"],
        "lat":                  lat,
        "lon":                  lon,
        "severity":             analysis["severity"],
        "confidence":           analysis["confidence"],
        "status":               "ACTIVE",
        "created_at":           datetime.now(timezone.utc).isoformat(),
        "summary":              analysis.get("summary", f"{crisis_detection['crisis_type']} at {crisis_detection['location']}"),
        "explanation":          analysis.get("explanation", ""),
        "cascade_risks":        analysis.get("cascade_risks", crisis_detection.get("cascade_risks", [])),
        "contributing_signals": crisis_detection["contributing_signals"],
        "actions":              actions,
        "simulation_id":        simulation["simulation_id"],
    }

    save_crisis(crisis)

    print(f"\n[Orchestrator] Pipeline COMPLETE — {crisis_id}")
    print(f"  Severity: {crisis['severity']} | Confidence: {crisis['confidence']:.0%}")
    print(f"  Simulation: {simulation['simulation_id']} | Trace saved.")
    print(f"{'='*60}\n")

    return crisis
```

---

## Day Plan — Aaqib Only

### Day 1 — Saturday May 16 (TODAY)
**Goal: Signal Processor working + project structure ready**

- [ ] Download Google Antigravity IDE: `https://antigravity.google/download`
- [ ] Open this file as `GEMINI.md` in Antigravity
- [ ] Inside Saad's `backend/` folder: `pip install google-generativeai==0.8.0`
- [ ] Create folder: `mkdir agents && touch agents/__init__.py`
- [ ] Write `services/trace_logger.py` exactly as above — test it:
  ```python
  from services.trace_logger import TraceLogger
  logger = TraceLogger("TEST-001")
  logger.log_step(1, "TestAgent", {"input": "hello"}, "Test reasoning", {"output": "world"})
  print(logger.steps)  # Should print one step dict
  ```
- [ ] Write `agents/signal_processor.py` exactly as above — test it:
  ```python
  import asyncio, os
  os.environ["GEMINI_API_KEY"] = "your_key_here"
  from agents.signal_processor import process_signal
  result = asyncio.run(process_signal({
      "text": "G-10 mein pani bhar gaya hai, gaariyan phans gayi hain!",
      "source": "Social Media"
  }))
  print(result)
  # Expected: event_type=FLOOD, city=islamabad, language=roman_urdu
  ```
- [ ] Test with English: `"Flash flood in G-10 sector, road submerged"` → FLOOD
- [ ] Test with heatwave: `"47 degree heat in Hyderabad, people collapsing"` → HEATWAVE
- [ ] **Ask Saad to send you:** `data/pakistan_cities.json` and `services/weather_service.py` — you need both today

**Checkpoint end of Day 1:** Signal Processor normalizes Roman Urdu/English/Urdu into clean JSON. ✓

---

### Day 2 — Sunday May 17
**Goal: Crisis Detection + Reasoning working end-to-end**

- [ ] Write `agents/crisis_detector.py` exactly as above — test with multiple signals:
  ```python
  import asyncio
  from agents.crisis_detector import detect_crisis
  signals = [
      {"raw_text": "G-10 mein pani", "event_type": "FLOOD", "city": "islamabad",
       "location": "G-10", "source": "Social Media", "timestamp": "2026-05-17T10:00:00Z", "confidence": 0.8},
      {"raw_text": "Flash flood G-10", "event_type": "FLOOD", "city": "islamabad",
       "location": "G-10, Islamabad", "source": "Direct Report", "timestamp": "2026-05-17T10:15:00Z", "confidence": 0.9},
      {"raw_text": "Road submerged near G-10", "event_type": "FLOOD", "city": "islamabad",
       "location": "G-10 Markaz", "source": "Social Media", "timestamp": "2026-05-17T10:20:00Z", "confidence": 0.75},
  ]
  result = asyncio.run(detect_crisis(signals))
  print(result)
  # Expected: crisis_type=FLOOD, city=islamabad, confidence > 0.7
  ```
- [ ] Write `agents/reasoning_analyst.py` exactly as above
- [ ] Test reasoning analyst with a crisis detection result + empty city_data `{}`
- [ ] Test end-to-end chain: `process_signal` → `detect_crisis` → `analyze_situation`
- [ ] Make sure `get_weather()` works (Saad's service — call it with Islamabad coords)

**Checkpoint end of Day 2:** 3 signals → detected crisis → reasoned analysis with real weather. ✓

---

### Day 3 — Monday May 18
**Goal: Full pipeline working — merge with Saad**

- [ ] Write `agents/action_planner.py` exactly as above
  - Test: verify it loads `mock_resources.json` and `mock_roads.json` correctly (get from Saad)
  - Test: run `plan_actions(crisis_detection_dict, analysis_dict)` → get list of 4–5 actions
- [ ] Write `agents/simulation_engine.py` exactly as above
  - Test: run `run_simulation(...)` → verify before/after state changes make sense
- [ ] Write `agents/orchestrator.py` exactly as above
- [ ] Test the full pipeline end-to-end:
  ```python
  import asyncio, os
  os.environ["GEMINI_API_KEY"] = "your_key"
  from agents.orchestrator import run_pipeline
  result = asyncio.run(run_pipeline(signals=[
      {"text": "G-10 mein pani bhar gaya", "source": "Social Media"},
      {"text": "Flash flood in G-10, Islamabad", "source": "Direct Report"},
      {"text": "Srinagar Highway blocked due to flooding", "source": "Social Media"},
  ]))
  print(result["id"])          # CRISIS-XXXXXXXX
  print(result["severity"])    # HIGH or CRITICAL
  print(result["simulation_id"])  # SIM-XXXXXXXX
  ```
- [ ] **Zip your `agents/` folder + `services/trace_logger.py` and send to Saad**
- [ ] Saad places your folder into his `backend/` and runs: `POST /api/demo/flood_islamabad`
- [ ] Fix any import errors together

**Checkpoint end of Day 3:** Full pipeline runs via Saad's API. ✓

---

### Day 4 — Tuesday May 19
- [ ] Test all 3 demo scenarios via deployed API:
  - `GET /api/demo/flood_islamabad`
  - `GET /api/demo/accident_karachi`
  - `GET /api/demo/heatwave_hyderabad`
- [ ] Check agent trace at `GET /api/logs/{crisis_id}` — verify all 5 steps are visible
- [ ] Check simulation at `GET /api/simulate/{sim_id}` — verify before/after numbers look right
- [ ] Tune Gemini prompts if outputs are wrong (adjust _SYSTEM_PROMPT in signal_processor.py)
- [ ] Verify WebSocket broadcasts fire when pipeline runs (check browser console)

---

### Day 5 — Wednesday May 20
- [ ] Help Saqib & Fahad connect Flutter app to the deployed API
- [ ] Run demo video: show Antigravity IDE managing agents, show agent trace in app
- [ ] Final check: all 3 scenarios produce clean, realistic outputs
- [ ] Final submission checklist

---

## Merge Instructions (Day 3)

When you're done with your agents on Day 2/3, here is **exactly** how to merge with Saad:

```bash
# Step 1: Zip your work
# From your machine, zip these:
#   agents/                     (entire folder)
#   services/trace_logger.py    (your addition to Saad's services/ folder)

# Step 2: Send zip to Saad

# Step 3: Saad places them here:
backend/
├── agents/                     ← your entire folder goes here
│   ├── __init__.py
│   ├── orchestrator.py
│   ├── signal_processor.py
│   ├── crisis_detector.py
│   ├── reasoning_analyst.py
│   ├── action_planner.py
│   └── simulation_engine.py
│
├── services/
│   ├── weather_service.py      ← Saad's
│   ├── geocoding_service.py    ← Saad's
│   └── trace_logger.py         ← YOUR file goes here
│
├── main.py                     ← Saad's
├── api/                        ← Saad's
├── models/                     ← Saad's
├── data/                       ← Saad's (you read from here)
└── database/                   ← Saad's (you import from here)

# Step 4: Saad installs your dependency
pip install google-generativeai==0.8.0

# Step 5: Test the merge
uvicorn main:app --reload --port 8000
# Then: GET http://localhost:8000/api/demo/flood_islamabad
# Should return full crisis dict with actions + simulation
```

---

## Testing Checklist

Run each test from the `backend/` directory with your venv active.

### Test 1 — Agent 1 (Signal Processor)
```python
import asyncio, os
os.environ["GEMINI_API_KEY"] = "your_key"
from agents.signal_processor import process_signal

# Roman Urdu test
r = asyncio.run(process_signal({"text": "G-10 mein pani bhar gaya hai, gaariyan phans gayi hain!", "source": "Social Media"}))
assert r["event_type"] == "FLOOD", f"Expected FLOOD, got {r['event_type']}"
assert r["city"] == "islamabad"
print("✓ Agent 1 — Roman Urdu flood signal normalized correctly")

# Heatwave test
r2 = asyncio.run(process_signal({"text": "47 degree temperature in Hyderabad, heat stroke cases reported", "source": "Social Media"}))
assert r2["event_type"] == "HEATWAVE"
print("✓ Agent 1 — Heatwave signal normalized correctly")
```

### Test 2 — Agent 2 (Crisis Detector)
```python
import asyncio
from agents.crisis_detector import detect_crisis

signals = [
    {"raw_text": "pani bhar gaya G-10", "event_type": "FLOOD", "city": "islamabad",
     "location": "G-10", "source": "Social Media", "timestamp": "2026-05-17T10:00:00Z", "confidence": 0.85},
    {"raw_text": "Flash flood G-10", "event_type": "FLOOD", "city": "islamabad",
     "location": "G-10", "source": "Direct Report", "timestamp": "2026-05-17T10:12:00Z", "confidence": 0.9},
    {"raw_text": "G-10 submerged", "event_type": "FLOOD", "city": "islamabad",
     "location": "G-10 Markaz", "source": "Social Media", "timestamp": "2026-05-17T10:20:00Z", "confidence": 0.75},
]
result = asyncio.run(detect_crisis(signals))
assert result["crisis_type"] == "FLOOD"
assert result["city"] == "islamabad"
assert result["confidence_score"] > 0.65
assert len(result["cascade_risks"]) > 0
print(f"✓ Agent 2 — Crisis detected: {result['crisis_type']} at {result['location']} (confidence: {result['confidence_score']:.0%})")
```

### Test 3 — Full Pipeline
```python
import asyncio, os
os.environ["GEMINI_API_KEY"] = "your_key"
from agents.orchestrator import run_pipeline

result = asyncio.run(run_pipeline([
    {"text": "G-10 mein pani bhar gaya hai", "source": "Social Media"},
    {"text": "Flash flood in G-10 sector, Islamabad. Road submerged.", "source": "Direct Report"},
]))

assert "id" in result and result["id"].startswith("CRISIS-")
assert result["crisis_type"] in ["FLOOD", "URBAN_FLOOD"]
assert result["severity"] in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
assert len(result["actions"]) >= 3
assert "simulation_id" in result

print(f"✓ Full pipeline — {result['id']}")
print(f"  Severity: {result['severity']} | Actions: {len(result['actions'])} | Sim: {result['simulation_id']}")
print(f"  Summary: {result['summary']}")
```

---

## Common Errors and Fixes

| Error | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: database.store` | Running Python from wrong directory | Always run from `backend/` folder, not from `agents/` |
| `KeyError: GEMINI_API_KEY` | `.env` not loaded | Run `from dotenv import load_dotenv; load_dotenv()` at top, or set env var manually |
| `json.JSONDecodeError` in signal_processor | Gemini returned markdown | Already handled by `.replace("```json", "")` — if still failing, check your prompt |
| `FileNotFoundError: mock_resources.json` | Wrong base directory | Check `_DATA_DIR` path in `action_planner.py` — should be `../data` relative to `agents/` |
| `ImportError: cannot import name 'get_weather'` | Saad's file not yet placed | Ask Saad to share `services/weather_service.py` on Day 1 |
| Gemini API `quota exceeded` | Using pro model too often | Check you're only calling `gemini-1.5-pro` in `reasoning_analyst.py`, everything else uses flash |

---

*Your job is the intelligence layer. Saad's API is the face, but your agents are what make CIRO actually smart.*
*Focus on getting Agent 1 and Agent 2 working cleanly by end of Day 1 — everything builds on them.*
*The trace logger output is what judges will read closely — make sure every reasoning string is clear and specific.*
