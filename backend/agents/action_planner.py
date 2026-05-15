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
from typing import Optional, Union
import google.generativeai as genai
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

genai.configure(api_key=os.environ.get("GEMINI_API_KEY", ""))
_model = genai.GenerativeModel("gemini-2.0-flash")

# ─── Load data files once at module import ──────────────────────────────────────
# NOTE: Saad's pakistan_cities.json has resources embedded inside each city:
#   cities[city]["resources"]["rescue_units"] → list of units
#   cities[city]["resources"]["hospitals"]    → list of hospitals
#   cities[city]["alternate_routes"]          → dict of {road_name: alternate_str}

_BASE_DIR = os.path.dirname(__file__)
_DATA_DIR = os.path.join(_BASE_DIR, "../data")


def _load_json(filename: str) -> Union[dict, list]:
    path = os.path.join(_DATA_DIR, filename)
    try:
        with open(path) as f:
            return json.load(f)
    except Exception as e:
        print(f"[ActionPlanner] WARNING: Could not load {filename}: {e}")
        return {}


_CITIES = _load_json("pakistan_cities.json")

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

def _find_nearest_rescue_unit(city: str, ref_lat: float, ref_lon: float) -> Optional[dict]:
    """Find the nearest available rescue unit from Saad's city data."""
    city_data = _CITIES.get(city, {})
    units = [
        u for u in city_data.get("resources", {}).get("rescue_units", [])
        if u.get("status") == "available"
    ]
    if not units:
        return None
    units.sort(key=lambda u: _distance_km(ref_lat, ref_lon, u["lat"], u["lon"]))
    return units[0]


# ─── Helper: Find nearest hospital ──────────────────────────────────────────────

def _find_nearest_hospital(city: str, ref_lat: float, ref_lon: float) -> Optional[dict]:
    """Find the nearest hospital from Saad's city data."""
    city_data = _CITIES.get(city, {})
    hospitals = city_data.get("resources", {}).get("hospitals", [])
    if not hospitals:
        return None
    hospitals.sort(key=lambda h: _distance_km(ref_lat, ref_lon, h["lat"], h["lon"]))
    return hospitals[0]


# ─── Helper: Find alternate route ───────────────────────────────────────────────

def _find_alternate_route(city: str) -> Optional[dict]:
    """
    Return an alternate route dict from Saad's city data.
    Saad stores alternate_routes as {road_name: alternate_description}.
    We convert the first entry into the dict shape our actions expect.
    """
    city_data = _CITIES.get(city, {})
    alt_routes = city_data.get("alternate_routes", {})
    if not alt_routes:
        return None
    # Take the first entry and unpack into our standard shape
    road_name, alternate = next(iter(alt_routes.items()))
    return {
        "road_name": road_name,
        "alternate_route": alternate,
        "alternate_description": f"Use {alternate} to avoid {road_name}. Follow signs for alternate routing.",
        "congestion_reduction_estimate": 0.45,
    }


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
    city        = crisis_detection.get("city", "unknown")
    location    = crisis_detection.get("location", "Unknown")
    crisis_type = crisis_detection.get("crisis_type", "UNKNOWN")
    severity    = analysis.get("severity", "MEDIUM")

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
