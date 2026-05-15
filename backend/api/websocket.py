"""
WebSocket support for CIRO — real-time crisis broadcasts.
Saad's file (stub). Clients connect here to receive live crisis alerts.
main.py mounts websocket_router at /ws.
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

websocket_router = APIRouter()

# Active WebSocket connections
_connections: list[WebSocket] = []


@websocket_router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint — clients connect here for live updates."""
    await websocket.accept()
    _connections.append(websocket)
    try:
        while True:
            # Keep connection alive — listen for any client messages
            await websocket.receive_text()
    except WebSocketDisconnect:
        _connections.remove(websocket)


async def broadcast(event_type: str, data: dict):
    """
    Broadcast an event to all connected WebSocket clients.
    Called by routes.py after a crisis is detected.
    """
    if not _connections:
        return
    message = {"event": event_type, "data": data}
    dead = []
    for ws in _connections:
        try:
            await ws.send_json(message)
        except Exception:
            dead.append(ws)
    for ws in dead:
        _connections.remove(ws)
