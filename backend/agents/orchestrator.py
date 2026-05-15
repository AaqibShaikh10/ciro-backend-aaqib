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
from dotenv import load_dotenv

load_dotenv()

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
