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
