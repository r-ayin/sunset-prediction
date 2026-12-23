"""Weather, air-quality (AOD), and optional Sunsethue API providers."""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional

from .astronomy import destination_point

OPENMETEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
OPENMETEO_AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
SUNSETHUE_EVENT_URL = "https://api.sunsethue.com/event"


def _http_get_json(url: str, headers: Optional[Dict[str, str]] = None, timeout: int = 12) -> Any:
    """Perform HTTP GET and decode JSON; returns {'_error': ...} on failure."""
    req_headers = {"Accept": "application/json", "User-Agent": "sunset-prediction/3.0"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        return {"_error": str(exc)}


def fetch_openmeteo_bundle(
    lat: float,
    lng: float,
    azimuth_deg: float,
    forecast_days: int = 7,
) -> Dict[str, Any]:
    """Fetch local + upwind 60km/150km sun-path forecasts in one Open-Meteo request.

    Falls back to a single-point local query if multi-coordinate batch fails.
    """
    lat60, lng60 = destination_point(lat, lng, azimuth_deg, 60.0)
    lat150, lng150 = destination_point(lat, lng, azimuth_deg, 150.0)

    daily_vars = "sunrise,sunset,precipitation_probability_mean"
    hourly_vars = (
        "cloud_cover_low,cloud_cover_mid,cloud_cover_high,"
        "cloud_cover,visibility,relative_humidity_2m,precipitation_probability"
    )
    clamped_days = max(1, min(16, int(forecast_days)))

    multi_params = urllib.parse.urlencode({
        "latitude": f"{lat:.4f},{lat60:.4f},{lat150:.4f}",
        "longitude": f"{lng:.4f},{lng60:.4f},{lng150:.4f}",
        "daily": daily_vars,
        "hourly": hourly_vars,
        "timezone": "auto",
        "forecast_days": clamped_days,
    })
    raw = _http_get_json(f"{OPENMETEO_FORECAST_URL}?{multi_params}")

    if isinstance(raw, list) and len(raw) >= 3 and all(isinstance(x, dict) and "_error" not in x for x in raw[:3]):
        return {
            "local": raw[0],
            "ray_60km": raw[1],
            "ray_150km": raw[2],
            "ray_coords": {"ray_60km": (lat60, lng60), "ray_150km": (lat150, lng150)},
        }

    # Fallback: single local point
    single_params = urllib.parse.urlencode({
        "latitude": f"{lat:.4f}",
        "longitude": f"{lng:.4f}",
        "daily": daily_vars,
        "hourly": hourly_vars,
        "timezone": "auto",
        "forecast_days": clamped_days,
    })
    single = _http_get_json(f"{OPENMETEO_FORECAST_URL}?{single_params}")
    if isinstance(single, dict) and "_error" in single:
        return {"_error": single["_error"]}
    return {
        "local": single,
        "ray_60km": None,
        "ray_150km": None,
        "ray_coords": {"ray_60km": (lat60, lng60), "ray_150km": (lat150, lng150)},
    }


def fetch_openmeteo_aod(lat: float, lng: float, forecast_days: int = 5) -> Optional[Dict[str, Any]]:
    """Fetch real Aerosol Optical Depth (AOD), dust, and PM2.5 from Open-Meteo Air Quality API."""
    params = urllib.parse.urlencode({
        "latitude": f"{lat:.4f}",
        "longitude": f"{lng:.4f}",
        "hourly": "aerosol_optical_depth,dust,pm2_5",
        "timezone": "auto",
        "forecast_days": max(1, min(5, int(forecast_days))),
    })
    data = _http_get_json(f"{OPENMETEO_AIR_QUALITY_URL}?{params}", timeout=10)
    if not isinstance(data, dict) or "_error" in data or "hourly" not in data:
        return None
    return data


def predict_sunsethue(lat: float, lng: float, date_str: str, event_type: str = "sunset") -> Optional[Dict[str, Any]]:
    """Call optional Sunsethue API using X-API-Key header. Returns None if key is unset."""
    api_key = os.environ.get("SUNSETHUE_API_KEY", "").strip()
    if not api_key:
        return None

    params = urllib.parse.urlencode({
        "latitude": f"{lat:.4f}",
        "longitude": f"{lng:.4f}",
        "date": date_str,
        "type": event_type,
    })
    data = _http_get_json(
        f"{SUNSETHUE_EVENT_URL}?{params}",
        headers={"X-API-Key": api_key},
    )
    if not isinstance(data, dict):
        return {"error": "Invalid Sunsethue response", "source": "sunsethue"}
    if "_error" in data:
        return {"error": data["_error"], "source": "sunsethue"}
    return data
