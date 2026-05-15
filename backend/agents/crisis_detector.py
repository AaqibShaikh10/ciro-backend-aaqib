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
