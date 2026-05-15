"""
Free geocoding via Nominatim (OpenStreetMap).
Saad's file. No API key needed.
"""

import httpx
from typing import Optional

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"


async def geocode(location_name: str) -> Optional[dict]:
    """
    Convert a location name to lat/lon coordinates.
    Always appends ', Pakistan' to improve accuracy.
    Returns None if not found.
    """
    params = {
        "q": f"{location_name}, Pakistan",
        "format": "json",
        "limit": 1,
        "addressdetails": 1,
    }
    headers = {"User-Agent": "CIRO-App/1.0 (AI Seekho 2026 Hackathon)"}
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.get(NOMINATIM_URL, params=params, headers=headers)
            data = r.json()
            if data:
                return {
                    "lat": float(data[0]["lat"]),
                    "lon": float(data[0]["lon"]),
                    "display_name": data[0].get("display_name", location_name),
                }
    except Exception as e:
        print(f"[GeocodingService] Error: {e}")
    return None
