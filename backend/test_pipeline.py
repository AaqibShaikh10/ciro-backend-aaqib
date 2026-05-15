"""
CIRO Pipeline Test Script — Aaqib's build verification.
Run this from the backend/ directory with the venv active.

Usage:
    cd backend
    python test_pipeline.py

Tests:
    1. Agent 1 — Roman Urdu flood signal
    2. Agent 1 — Heatwave signal
    3. Agent 2 — Crisis detection from pre-processed signals
    4. Full pipeline — 3 flood signals end-to-end
    5. Full pipeline — Heatwave scenario
    6. Full pipeline — Accident scenario
"""

import asyncio
import os
import sys

# Load .env so GEMINI_API_KEY is available
from dotenv import load_dotenv
load_dotenv()

# Verify key is set
if not os.environ.get("GEMINI_API_KEY"):
    print("ERROR: GEMINI_API_KEY not found. Check your .env file.")
    sys.exit(1)

print(f"✓ API key loaded: {os.environ['GEMINI_API_KEY'][:10]}...")
print()


# ─── Test 1: Agent 1 — Roman Urdu flood signal ─────────────────────────────────

async def test_agent1_roman_urdu():
    print("=" * 55)
    print("TEST 1: Agent 1 — Roman Urdu flood signal")
    print("=" * 55)
    from agents.signal_processor import process_signal

    result = await process_signal({
        "text": "G-10 mein pani bhar gaya hai, gaariyan phans gayi hain!",
        "source": "Social Media"
    })

    print(f"  event_type:  {result['event_type']}")
    print(f"  city:        {result['city']}")
    print(f"  location:    {result['location']}")
    print(f"  language:    {result['language_detected']}")
    print(f"  confidence:  {result['confidence']:.0%}")
    print(f"  description: {result['normalized_description']}")

    assert result["event_type"] == "FLOOD", f"Expected FLOOD, got {result['event_type']}"
    assert result["city"] == "islamabad", f"Expected islamabad, got {result['city']}"
    print("  ✓ PASSED\n")
    return result


# ─── Test 2: Agent 1 — Heatwave signal ─────────────────────────────────────────

async def test_agent1_heatwave():
    print("=" * 55)
    print("TEST 2: Agent 1 — Heatwave signal")
    print("=" * 55)
    from agents.signal_processor import process_signal

    result = await process_signal({
        "text": "47 degree temperature in Hyderabad, heat stroke cases reported near Latifabad",
        "source": "Social Media"
    })

    print(f"  event_type:  {result['event_type']}")
    print(f"  city:        {result['city']}")
    print(f"  confidence:  {result['confidence']:.0%}")
    print(f"  description: {result['normalized_description']}")

    assert result["event_type"] == "HEATWAVE", f"Expected HEATWAVE, got {result['event_type']}"
    print("  ✓ PASSED\n")
    return result


# ─── Test 3: Agent 2 — Crisis detection ────────────────────────────────────────

async def test_agent2_detection():
    print("=" * 55)
    print("TEST 3: Agent 2 — Crisis detection from pre-processed signals")
    print("=" * 55)
    from agents.crisis_detector import detect_crisis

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
            "raw_text": "G-10 Markaz submerged, roads closed",
            "event_type": "FLOOD",
            "city": "islamabad",
            "location": "G-10 Markaz",
            "source": "Social Media",
            "timestamp": "2026-05-17T10:20:00Z",
            "confidence": 0.75,
            "normalized_description": "G-10 Markaz roads are submerged due to flooding",
        },
    ]

    result = await detect_crisis(signals)
    print(f"  crisis_type:      {result['crisis_type']}")
    print(f"  location:         {result['location']}")
    print(f"  city:             {result['city']}")
    print(f"  confidence_score: {result['confidence_score']:.0%}")
    print(f"  signal_count:     {result['signal_count']}")
    print(f"  cascade_risks:    {len(result['cascade_risks'])} risks identified")
    print(f"  time_window:      {result['time_window_minutes']} minutes")

    assert result["crisis_type"] == "FLOOD", f"Expected FLOOD, got {result['crisis_type']}"
    assert result["city"] == "islamabad"
    assert result["confidence_score"] > 0.65
    assert len(result["cascade_risks"]) > 0
    print("  ✓ PASSED\n")
    return result


# ─── Test 4: Full pipeline — Flood scenario ─────────────────────────────────────

async def test_full_pipeline_flood():
    print("=" * 55)
    print("TEST 4: Full Pipeline — G-10 Islamabad Flood")
    print("=" * 55)
    from agents.orchestrator import run_pipeline

    result = await run_pipeline([
        {"text": "G-10 mein pani bhar gaya hai, gaariyan phans gayi hain!", "source": "Social Media"},
        {"text": "Flash flood in G-10 sector, Islamabad. Road completely submerged.", "source": "Direct Report"},
        {"text": "Srinagar Highway blocked due to flooding near G-10", "source": "Social Media"},
    ])

    print(f"\n  Crisis ID:     {result['id']}")
    print(f"  Type:          {result['crisis_type']}")
    print(f"  Location:      {result['location']}")
    print(f"  Severity:      {result['severity']}")
    print(f"  Confidence:    {result['confidence']:.0%}")
    print(f"  Summary:       {result['summary']}")
    print(f"  Actions:       {len(result['actions'])} generated")
    print(f"  Simulation ID: {result['simulation_id']}")
    print(f"  Cascade risks: {len(result['cascade_risks'])}")

    assert result["id"].startswith("CRISIS-")
    assert result["severity"] in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    assert len(result["actions"]) >= 3
    assert "simulation_id" in result
    assert result["lat"] != 0
    assert result["lon"] != 0
    print("  ✓ PASSED\n")
    return result


# ─── Test 5: Full pipeline — Heatwave scenario ──────────────────────────────────

async def test_full_pipeline_heatwave():
    print("=" * 55)
    print("TEST 5: Full Pipeline — Heatwave in Hyderabad")
    print("=" * 55)
    from agents.orchestrator import run_pipeline

    result = await run_pipeline([
        {"text": "47 degree heat in Hyderabad today, multiple heat stroke cases in Latifabad", "source": "Social Media"},
        {"text": "Emergency: Extreme heatwave in Hyderabad. Hospital admissions rising.", "source": "Weather Alert"},
    ])

    print(f"\n  Crisis ID:     {result['id']}")
    print(f"  Type:          {result['crisis_type']}")
    print(f"  Location:      {result['location']}")
    print(f"  Severity:      {result['severity']}")
    print(f"  Confidence:    {result['confidence']:.0%}")
    print(f"  Summary:       {result['summary']}")
    print(f"  Actions:       {len(result['actions'])} generated")

    assert result["id"].startswith("CRISIS-")
    assert result["severity"] in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    assert len(result["actions"]) >= 3
    print("  ✓ PASSED\n")
    return result


# ─── Test 6: Full pipeline — Accident scenario ──────────────────────────────────

async def test_full_pipeline_accident():
    print("=" * 55)
    print("TEST 6: Full Pipeline — Accident in Karachi")
    print("=" * 55)
    from agents.orchestrator import run_pipeline

    result = await run_pipeline([
        {"text": "Major truck accident on Korangi Road Karachi, multiple vehicles involved", "source": "Social Media"},
        {"text": "Road blocked near Korangi Industrial Area due to accident. Ambulance needed.", "source": "Direct Report"},
    ])

    print(f"\n  Crisis ID:     {result['id']}")
    print(f"  Type:          {result['crisis_type']}")
    print(f"  Location:      {result['location']}")
    print(f"  Severity:      {result['severity']}")
    print(f"  Confidence:    {result['confidence']:.0%}")
    print(f"  Summary:       {result['summary']}")
    print(f"  Actions:       {len(result['actions'])} generated")

    assert result["id"].startswith("CRISIS-")
    assert result["severity"] in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    assert len(result["actions"]) >= 3
    print("  ✓ PASSED\n")
    return result


# ─── Run all tests ──────────────────────────────────────────────────────────────

async def main():
    print("\n" + "█" * 55)
    print("█  CIRO — Aaqib's Pipeline Test Suite              █")
    print("█" * 55 + "\n")

    passed = 0
    failed = 0

    tests = [
        ("Agent 1 — Roman Urdu",    test_agent1_roman_urdu),
        ("Agent 1 — Heatwave",      test_agent1_heatwave),
        ("Agent 2 — Detection",     test_agent2_detection),
        ("Full Pipeline — Flood",   test_full_pipeline_flood),
        ("Full Pipeline — Heatwave",test_full_pipeline_heatwave),
        ("Full Pipeline — Accident",test_full_pipeline_accident),
    ]

    for name, test_fn in tests:
        try:
            await test_fn()
            passed += 1
        except AssertionError as e:
            print(f"  ✗ FAILED: {e}\n")
            failed += 1
        except Exception as e:
            print(f"  ✗ ERROR: {e}\n")
            failed += 1

    print("█" * 55)
    print(f"█  Results: {passed} passed, {failed} failed out of {len(tests)} tests")
    print("█" * 55 + "\n")

    if failed == 0:
        print("🎉 All tests passed! Pipeline is ready to merge with Saad.\n")
    else:
        print(f"⚠  {failed} test(s) failed — check output above.\n")


if __name__ == "__main__":
    asyncio.run(main())
