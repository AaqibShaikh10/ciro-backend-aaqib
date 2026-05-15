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
