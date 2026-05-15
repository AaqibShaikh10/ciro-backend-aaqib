"""
All FastAPI HTTP routes for CIRO.
Saad's file. Calls Aaqib's orchestrator for the AI pipeline.
"""

from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone

from models.signal import SignalInput, AnalyzeRequest
from database.store import (
    get_all_crises, get_crisis, get_simulation, get_trace, update_crisis_status
)
from data.mock_social_feed import get_demo_signals
from api.websocket import broadcast

router = APIRouter()


# ─── Health & Status ──────────────────────────────────────────────────────────

@router.get("/status")
async def status():
    return {"status": "CIRO API running", "timestamp": datetime.now(timezone.utc).isoformat()}


# ─── Signal Submission ────────────────────────────────────────────────────────

@router.post("/signal")
async def submit_signal(signal: SignalInput):
    """
    Step 1: Accept a raw signal (text report, weather alert, etc.)
    Returns the signal back with a generated ID and timestamp.
    The client collects signals and then calls /analyze.
    """
    from datetime import datetime, timezone
    import uuid
    return {
        "signal_id": f"SIG-{str(uuid.uuid4())[:8].upper()}",
        "text": signal.text,
        "source": signal.source,
        "location": signal.location,
        "timestamp": signal.timestamp or datetime.now(timezone.utc).isoformat(),
        "status": "received",
    }


# ─── Analysis (triggers full 5-agent pipeline) ───────────────────────────────

@router.post("/analyze")
async def analyze_signals(request: AnalyzeRequest):
    """
    Step 2: Send one or more signals to the AI pipeline.
    Calls Aaqib's orchestrator → runs all 5 agents → saves result → returns crisis.
    """
    # Import Aaqib's orchestrator here (available after merge on Day 3)
    try:
        from agents.orchestrator import run_pipeline
    except ImportError:
        # Placeholder response while Aaqib's code is not yet integrated
        raise HTTPException(
            status_code=503,
            detail="Agent pipeline not yet integrated. Aaqib needs to merge agents/ folder."
        )

    signals_as_dicts = [s.model_dump() for s in request.signals]
    crisis = await run_pipeline(signals=signals_as_dicts)

    # Broadcast to all connected WebSocket clients
    await broadcast("CRISIS_DETECTED", {
        "crisis_id": crisis["id"],
        "crisis_type": crisis["crisis_type"],
        "location": crisis["location"],
        "severity": crisis["severity"],
    })

    return crisis


# ─── Crisis List ──────────────────────────────────────────────────────────────

@router.get("/crises")
async def list_crises():
    """Returns all active crises, most recent first."""
    crises = get_all_crises()
    # Return lightweight list items (not full detail)
    return [
        {
            "id": c["id"],
            "crisis_type": c.get("crisis_type", "UNKNOWN"),
            "location": c.get("location", "Unknown"),
            "severity": c.get("severity", "LOW"),
            "confidence": c.get("confidence", 0.0),
            "status": c.get("status", "ACTIVE"),
            "created_at": c.get("created_at", ""),
            "summary": c.get("summary", ""),
        }
        for c in crises
    ]


# ─── Crisis Detail ────────────────────────────────────────────────────────────

@router.get("/crisis/{crisis_id}")
async def get_crisis_detail(crisis_id: str):
    """Returns full crisis detail including actions and simulation ID."""
    crisis = get_crisis(crisis_id)
    if not crisis:
        raise HTTPException(status_code=404, detail=f"Crisis '{crisis_id}' not found.")
    return crisis


# ─── Simulation Result ────────────────────────────────────────────────────────

@router.get("/simulate/{simulation_id}")
async def get_simulation_result(simulation_id: str):
    """Returns the before/after simulation for a given simulation ID."""
    sim = get_simulation(simulation_id)
    if not sim:
        raise HTTPException(status_code=404, detail=f"Simulation '{simulation_id}' not found.")
    return sim


# ─── Agent Trace / Logs ───────────────────────────────────────────────────────

@router.get("/logs/{crisis_id}")
async def get_agent_logs(crisis_id: str):
    """Returns the full 5-step agent reasoning trace for a crisis."""
    trace = get_trace(crisis_id)
    if not trace:
        raise HTTPException(status_code=404, detail=f"No trace found for crisis '{crisis_id}'.")
    return trace


# ─── Demo Scenarios ───────────────────────────────────────────────────────────

@router.get("/demo/{scenario}")
async def run_demo_scenario(scenario: str):
    """
    Triggers one of 3 pre-built demo scenarios.
    Valid values: flood_islamabad | accident_karachi | heatwave_hyderabad
    """
    valid_scenarios = ["flood_islamabad", "accident_karachi", "heatwave_hyderabad"]
    if scenario not in valid_scenarios:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown scenario. Valid options: {valid_scenarios}"
        )

    # Get pre-built signals for this scenario
    signals_raw = get_demo_signals(scenario)
    if not signals_raw:
        raise HTTPException(status_code=500, detail="Could not generate demo signals.")

    # Run through full pipeline (same as /analyze)
    try:
        from agents.orchestrator import run_pipeline
    except ImportError:
        raise HTTPException(status_code=503, detail="Agent pipeline not yet integrated.")

    crisis = await run_pipeline(signals=signals_raw)

    await broadcast("CRISIS_DETECTED", {
        "crisis_id": crisis["id"],
        "scenario": scenario,
        "severity": crisis["severity"],
    })

    return crisis


# ─── Status Update (optional: for demo transitions) ──────────────────────────

@router.patch("/crisis/{crisis_id}/status")
async def update_status(crisis_id: str, status: str):
    """Update crisis status. status: ACTIVE | RESPONDING | RESOLVED"""
    updated = update_crisis_status(crisis_id, status)
    if not updated:
        raise HTTPException(status_code=404, detail="Crisis not found.")
    await broadcast("CRISIS_UPDATED", {"crisis_id": crisis_id, "status": status})
    return updated
