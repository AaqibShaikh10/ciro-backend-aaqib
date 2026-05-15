"""
In-memory data store for CIRO.
Saad's file. Aaqib imports from here to save/get crises and traces.
All data lives in memory — resets on server restart (fine for demo).
Thread-safe enough for a single-server demo.
"""

import uuid
from datetime import datetime, timezone
from typing import Optional


# ─── In-memory storage ───────────────────────────────────────────────────────
_crises: dict[str, dict] = {}
_simulations: dict[str, dict] = {}
_traces: dict[str, dict] = {}   # keyed by crisis_id


# ─── Crisis functions ─────────────────────────────────────────────────────────

def save_crisis(crisis: dict) -> dict:
    """Save a crisis. If no id, generates one. Returns the saved crisis."""
    if "id" not in crisis or not crisis["id"]:
        crisis["id"] = f"CRISIS-{str(uuid.uuid4())[:8].upper()}"
    if "created_at" not in crisis:
        crisis["created_at"] = datetime.now(timezone.utc).isoformat()
    if "status" not in crisis:
        crisis["status"] = "ACTIVE"
    _crises[crisis["id"]] = crisis
    return crisis


def get_crisis(crisis_id: str) -> Optional[dict]:
    """Fetch a single crisis by ID. Returns None if not found."""
    return _crises.get(crisis_id)


def get_all_crises() -> list[dict]:
    """Return all crises, most recent first."""
    return sorted(_crises.values(), key=lambda c: c.get("created_at", ""), reverse=True)


def update_crisis_status(crisis_id: str, status: str) -> Optional[dict]:
    """Update the status of a crisis (ACTIVE → RESPONDING → RESOLVED)."""
    if crisis_id in _crises:
        _crises[crisis_id]["status"] = status
        return _crises[crisis_id]
    return None


def clear_all_crises():
    """Reset store — used between demo scenarios."""
    _crises.clear()
    _simulations.clear()
    _traces.clear()


# ─── Simulation functions ─────────────────────────────────────────────────────

def save_simulation(simulation: dict) -> dict:
    """Save a simulation result."""
    if "simulation_id" not in simulation or not simulation["simulation_id"]:
        simulation["simulation_id"] = f"SIM-{str(uuid.uuid4())[:8].upper()}"
    _simulations[simulation["simulation_id"]] = simulation
    return simulation


def get_simulation(simulation_id: str) -> Optional[dict]:
    """Fetch a simulation by ID."""
    return _simulations.get(simulation_id)


# ─── Trace functions ──────────────────────────────────────────────────────────

def save_trace(trace: dict) -> dict:
    """
    Save an agent trace. Keyed by crisis_id.
    trace must have: trace_id, crisis_id, steps (list of step dicts)
    """
    crisis_id = trace.get("crisis_id")
    if not crisis_id:
        return trace
    _traces[crisis_id] = trace
    return trace


def get_trace(crisis_id: str) -> Optional[dict]:
    """Fetch the agent trace for a crisis."""
    return _traces.get(crisis_id)
