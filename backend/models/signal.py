"""
Pydantic models for CIRO API request bodies.
Saad's models — built to match his routes.py.
"""
from pydantic import BaseModel
from typing import Optional


class SignalInput(BaseModel):
    """A single raw signal submitted to /api/signal."""
    text: str
    source: str = "Direct Report"          # Social Media | Direct Report | Weather Alert
    location: Optional[str] = None
    timestamp: Optional[str] = None


class AnalyzeRequest(BaseModel):
    """One or more signals submitted to /api/analyze."""
    signals: list[SignalInput]
