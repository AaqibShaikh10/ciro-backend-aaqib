"""
Quick test for Agent 2 (Crisis Detector) and Agent 5 (Simulation Engine).
These agents use no Gemini — they work fully offline.
Run: python test_no_gemini.py
"""
import asyncio
import os
import sys

os.environ["PYTHONIOENCODING"] = "utf-8"

from dotenv import load_dotenv
load_dotenv()


async def main():
    from agents.crisis_detector import detect_crisis
    from agents.simulation_engine import run_simulation

    # ── Test Agent 2 ──────────────────────────────────────────────────────────
    print("=" * 55)
    print("Agent 2: Crisis Detector (pure Python — no Gemini)")
    print("=" * 55)

    signals = [
        {
            "raw_text": "pani bhar gaya G-10",
            "event_type": "FLOOD",
            "city": "islamabad",
            "location": "G-10",
            "source": "Social Media",
            "timestamp": "2026-05-17T10:00:00Z",
            "confidence": 0.85,
            "normalized_description": "Water flooding at G-10 sector",
        },
        {
            "raw_text": "Flash flood G-10 Islamabad",
            "event_type": "FLOOD",
            "city": "islamabad",
            "location": "G-10, Islamabad",
            "source": "Direct Report",
            "timestamp": "2026-05-17T10:12:00Z",
            "confidence": 0.9,
            "normalized_description": "Flash flood reported in G-10 Islamabad",
        },
        {
            "raw_text": "Road submerged G-10 Markaz",
            "event_type": "FLOOD",
            "city": "islamabad",
            "location": "G-10 Markaz",
            "source": "Social Media",
            "timestamp": "2026-05-17T10:20:00Z",
            "confidence": 0.75,
            "normalized_description": "G-10 Markaz road is submerged due to flooding",
        },
    ]

    det = await detect_crisis(signals)
    print(f"  crisis_type:      {det['crisis_type']}")
    print(f"  location:         {det['location']}")
    print(f"  city:             {det['city']}")
    print(f"  confidence_score: {det['confidence_score']:.0%}")
    print(f"  signal_count:     {det['signal_count']}")
    print(f"  cascade_risks:    {len(det['cascade_risks'])} identified")
    print(f"  time_window:      {det['time_window_minutes']} minutes")

    assert det["crisis_type"] == "FLOOD", f"Expected FLOOD, got {det['crisis_type']}"
    assert det["city"] == "islamabad"
    assert det["confidence_score"] > 0.65
    assert len(det["cascade_risks"]) > 0
    print("  PASSED")

    # ── Test Agent 5 ──────────────────────────────────────────────────────────
    print()
    print("=" * 55)
    print("Agent 5: Simulation Engine (pure Python — no Gemini)")
    print("=" * 55)

    analysis = {"severity": "HIGH", "confidence": 0.85}
    actions = [
        {
            "type": "ROUTE_UPDATE",
            "via": "Kashmir Highway via Faizabad",
            "affected_road": "Srinagar Highway",
            "congestion_reduction_estimate": 0.52,
        },
        {
            "type": "DISPATCH",
            "unit": "Rescue 1122 G-9 Base",
            "destination": "G-10",
            "eta_minutes": 8,
        },
        {
            "type": "ALERT",
            "estimated_reach": 10000,
            "channels": ["App", "SMS"],
        },
        {
            "type": "NOTIFY",
            "authority": "NDMA Emergency Operations Centre",
            "ticket_id": "ISB-20260517-1200-A1B2",
            "severity": "HIGH",
        },
    ]

    sim = await run_simulation(det, analysis, actions, "CRISIS-TEST001")
    print(f"  simulation_id:        {sim['simulation_id']}")
    print(f"  before congestion:    {sim['before']['congestion_level']:.0%}")
    print(f"  after congestion:     {sim['after']['congestion_level']:.0%}")
    print(f"  stranded before:      {sim['before']['stranded_vehicles']}")
    print(f"  stranded after:       {sim['after']['stranded_vehicles']}")
    print(f"  citizens alerted:     {sim['after']['citizens_alerted']:,}")
    print(f"  units deployed:       {sim['after']['emergency_units_deployed']}")
    print(f"  clearance hrs before: {sim['before']['estimated_clearance_hours']}")
    print(f"  clearance hrs after:  {sim['after']['estimated_clearance_hours']}")
    print(f"  outcome:              {sim['outcome_summary']}")
    print()
    print("  Steps:")
    for s in sim["steps"]:
        print(f"    Step {s['step']} [{s['timestamp']}]: {s['action']}")

    assert sim["after"]["congestion_level"] < sim["before"]["congestion_level"]
    assert sim["after"]["citizens_alerted"] == 10000
    assert sim["after"]["emergency_units_deployed"] == 1
    print()
    print("  PASSED")

    # ── Test weather stub ──────────────────────────────────────────────────────
    print()
    print("=" * 55)
    print("Weather Service Stub")
    print("=" * 55)

    from services.weather_service import get_weather
    w = await get_weather(33.6844, 73.0479)  # Islamabad
    print(f"  temp:        {w['temperature_c']}C")
    print(f"  rain:        {w['rain_mm_per_hr']} mm/hr")
    print(f"  conditions:  {w['weather_description']}")
    print(f"  flood_risk:  {w['flood_risk_weather']}")
    assert w["flood_risk_weather"] is True  # Islamabad stub has rain
    print("  PASSED")

    print()
    print("=" * 55)
    print("ALL OFFLINE TESTS PASSED")
    print("Gemini agents (1, 3, 4) will work once daily quota resets.")
    print("=" * 55)


if __name__ == "__main__":
    asyncio.run(main())
