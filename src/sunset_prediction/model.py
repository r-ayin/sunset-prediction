"""Normalized 5-factor sunset/sunrise quality scoring model (v3.0.0).

All five factor sub-scores live strictly in ``[0.0, 1.0]`` and combine using
``MODEL_WEIGHTS`` (which sum to exactly ``1.00``):

- ``cloud_canvas`` (0.30): Local 3-layer cloud geometry (high/mid clouds are the canvas)
- ``horizon_clarity`` (0.25): Upwind 60 km & 150 km sun-path cloud clearance
- ``aerosol_visibility`` (0.20): Real AOD (Open-Meteo Air Quality) + visibility
- ``humidity`` (0.15): Surface relative humidity (35–65% optimal)
- ``dryness`` (0.10): Event-window precipitation probability (dry air favored)

Note: This is an open-source, transparent heuristic model grounded in standard
atmospheric-optics principles (see NOAA/NWS Corfidi's *The Colors of Sunset and
Twilight*). It is designed for reproducibility and community calibration rather
than claiming unverified benchmark multipliers.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from .astronomy import azimuth_to_compass, compute_magic_hours, solar_position_at_event
from .locations import resolve_location
from .providers import fetch_openmeteo_aod, fetch_openmeteo_bundle, predict_sunsethue

MODEL_WEIGHTS: Dict[str, float] = {
    "cloud_canvas": 0.30,
    "horizon_clarity": 0.25,
    "aerosol_visibility": 0.20,
    "humidity": 0.15,
    "dryness": 0.10,
}


def _find_day_index(daily_times: List[str], target_date: str) -> Optional[int]:
    """Find exact index of ``target_date`` (YYYY-MM-DD) inside Open-Meteo ``daily.time``."""
    for i, t in enumerate(daily_times):
        if str(t)[:10] == target_date:
            return i
    return None


def _hour_index_for_date(hourly_times: List[str], target_date: str, event_hour: int) -> Optional[int]:
    """Select the hour index on ``target_date`` closest to ``event_hour`` across all 24 hours."""
    target_prefix = target_date + "T"
    best: Optional[Tuple[int, int]] = None
    for i, t in enumerate(hourly_times):
        if str(t).startswith(target_prefix):
            try:
                h = int(str(t).split("T", 1)[1].split(":", 1)[0])
            except (ValueError, IndexError):
                continue
            dist = abs(h - event_hour)
            if best is None or dist < best[0]:
                best = (dist, i)
    return best[1] if best is not None else None


def _window_avg(
    hourly: Dict[str, List[Any]], key: str, center_idx: int, before: int = 1, after: int = 1
) -> Optional[float]:
    arr = hourly.get(key) or []
    if not arr:
        return None
    start = max(0, center_idx - before)
    end = min(len(arr), center_idx + after + 1)
    vals = [float(v) for v in arr[start:end] if v is not None]
    if not vals:
        return None
    return sum(vals) / len(vals)


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def _score_cloud_canvas(
    low_c: Optional[float],
    mid_c: Optional[float],
    high_c: Optional[float],
    total_c: Optional[float],
) -> Tuple[float, str]:
    """Score local cloud layers as a light-scattering canvas in [0.0, 1.0]."""
    lc = low_c if low_c is not None else 0.0
    mc = mid_c if mid_c is not None else 0.0
    hc = high_c if high_c is not None else 0.0
    tc = total_c if total_c is not None else max(lc, mc, hc)

    upper_c = min(100.0, hc * 0.85 + mc * 0.65)
    multi_layer = (hc >= 15.0 or mc >= 15.0) and (5.0 <= lc <= 40.0)

    if tc > 88.0 and lc > 60.0:
        return 0.05, "overcast"
    if lc > 75.0:
        return 0.12, "low_overcast"
    if tc < 8.0 and upper_c < 10.0:
        return 0.22, "clear"

    if upper_c >= 20.0 and lc < 40.0:
        # Optimal high/mid canvas (cirrus, cirrocumulus, altocumulus)
        if 25.0 <= upper_c <= 75.0:
            base = 0.88
        elif upper_c > 75.0:
            base = 0.72 if tc <= 92.0 else 0.56
        else:
            base = 0.68
        if multi_layer:
            base += 0.10
        elif hc >= 40.0:
            base += 0.05
        return round(_clamp01(base), 3), "high_mid_canvas"

    if 20.0 <= lc <= 55.0 and upper_c < 25.0:
        base = 0.64 if 25.0 <= lc <= 45.0 else 0.54
        if 15.0 <= tc <= 65.0:
            base += 0.06
        return round(_clamp01(base), 3), "low_cloud_dominant"

    if 10.0 <= tc <= 75.0:
        # Mixed layers; reward moderate upper cloud share and penalize heavy low cover
        base = 0.56 + 0.20 * (upper_c / 100.0) - 0.20 * (lc / 100.0)
        return round(_clamp01(base), 3), "mixed"

    if tc > 75.0:
        # High overcast without dominant low cover can still glow mildly underneath
        return (0.36 if lc < 35.0 else 0.16), "overcast"

    return 0.28, "clear"


def _point_clearance_score(low_c: Optional[float], mid_c: Optional[float]) -> Optional[float]:
    """Estimate light-beam transmittance through a single upwind point in [0.0, 1.0]."""
    if low_c is None and mid_c is None:
        return None
    lc = low_c if low_c is not None else 0.0
    mc = mid_c if mid_c is not None else 0.0
    # Low horizon clouds block grazing sunlight far more strongly than mid clouds
    eff_block = min(100.0, lc * 0.85 + mc * 0.30)
    if eff_block <= 15.0:
        return 1.0
    if eff_block <= 30.0:
        return round(1.0 - (eff_block - 15.0) / 15.0 * 0.18, 3)
    if eff_block <= 55.0:
        return round(0.82 - (eff_block - 30.0) / 25.0 * 0.34, 3)
    if eff_block <= 80.0:
        return round(0.48 - (eff_block - 55.0) / 25.0 * 0.33, 3)
    return round(max(0.05, 0.15 - (eff_block - 80.0) / 20.0 * 0.10), 3)


def _score_horizon_clarity(
    ray60_low: Optional[float],
    ray60_mid: Optional[float],
    ray150_low: Optional[float],
    ray150_mid: Optional[float],
    local_low: Optional[float],
    local_mid: Optional[float],
) -> Tuple[float, bool, str]:
    """Score sun-path clearance using 60 km (0.55) + 150 km (0.45) upwind points."""
    s60 = _point_clearance_score(ray60_low, ray60_mid)
    s150 = _point_clearance_score(ray150_low, ray150_mid)

    if s60 is not None and s150 is not None:
        val = 0.55 * s60 + 0.45 * s150
        sampled = True
    elif s60 is not None:
        val = s60
        sampled = True
    elif s150 is not None:
        val = s150
        sampled = True
    else:
        fallback = _point_clearance_score(local_low, local_mid)
        val = fallback if fallback is not None else 0.5
        sampled = False

    if val >= 0.80:
        note = "clear_path"
    elif val >= 0.55:
        note = "partial_opening"
    elif val >= 0.30:
        note = "partially_blocked"
    else:
        note = "blocked"
    return round(_clamp01(val), 3), sampled, note


def _score_aod(aod: Optional[float]) -> Optional[float]:
    if aod is None:
        return None
    if 0.05 <= aod <= 0.25:
        return 0.96
    if aod < 0.05:
        # Ultra-clean air gives crisp pastel tones slightly less intense than light aerosol
        return 0.85
    if aod <= 0.45:
        return round(0.90 - (aod - 0.25) / 0.20 * 0.25, 3)
    if aod <= 0.70:
        return round(0.65 - (aod - 0.45) / 0.25 * 0.35, 3)
    return round(max(0.10, 0.30 - (aod - 0.70) / 0.60 * 0.20), 3)


def _score_visibility(vis_km: Optional[float]) -> Optional[float]:
    if vis_km is None:
        return None
    if vis_km >= 24.0:
        return 1.0
    if vis_km >= 20.0:
        return 0.94
    if vis_km >= 12.0:
        return round(0.75 + (vis_km - 12.0) / 8.0 * 0.19, 3)
    if vis_km >= 6.0:
        return round(0.42 + (vis_km - 6.0) / 6.0 * 0.33, 3)
    return round(max(0.10, 0.10 + max(0.0, vis_km) / 6.0 * 0.32), 3)


def _score_aerosol_visibility(aod: Optional[float], vis_km: Optional[float]) -> Tuple[float, str]:
    s_aod = _score_aod(aod)
    s_vis = _score_visibility(vis_km)
    if s_aod is not None and s_vis is not None:
        return round(_clamp01(0.60 * s_aod + 0.40 * s_vis), 3), "aod+visibility"
    if s_aod is not None:
        return round(_clamp01(s_aod), 3), "aod"
    if s_vis is not None:
        return round(_clamp01(s_vis), 3), "visibility"
    return 0.50, "missing"


def _score_humidity(humidity: Optional[float]) -> Tuple[float, str]:
    if humidity is None:
        return 0.55, "missing"
    if 35.0 <= humidity <= 65.0:
        return 0.96, "optimal"
    if 25.0 <= humidity < 35.0 or 65.0 < humidity <= 75.0:
        return 0.78, "good"
    if humidity < 25.0:
        return 0.68, "dry"
    if humidity <= 85.0:
        return 0.45, "humid"
    return 0.15, "too_wet"


def _score_dryness(rain_prob: Optional[float]) -> Tuple[float, str]:
    rp = rain_prob if rain_prob is not None else 0.0
    if rp <= 15.0:
        return 1.0, "dry"
    if rp <= 35.0:
        return 0.70, "low_risk"
    if rp <= 55.0:
        return 0.35, "moderate_risk"
    return 0.05, "high_risk"


def _extract_ray_clouds(
    ray_data: Optional[Dict[str, Any]], target_date: str, event_hour: int
) -> Tuple[Optional[float], Optional[float]]:
    if not isinstance(ray_data, dict):
        return None, None
    hourly = ray_data.get("hourly") or {}
    idx = _hour_index_for_date(hourly.get("time") or [], target_date, event_hour)
    if idx is None:
        return None, None
    return (
        _window_avg(hourly, "cloud_cover_low", idx, 1, 1),
        _window_avg(hourly, "cloud_cover_mid", idx, 1, 1),
    )


def _extract_aod_metrics(
    aod_data: Optional[Dict[str, Any]], target_date: str, event_hour: int
) -> Tuple[Optional[float], Optional[float], Optional[float]]:
    if not isinstance(aod_data, dict):
        return None, None, None
    hourly = aod_data.get("hourly") or {}
    idx = _hour_index_for_date(hourly.get("time") or [], target_date, event_hour)
    if idx is None:
        return None, None, None
    return (
        _window_avg(hourly, "aerosol_optical_depth", idx, 1, 1),
        _window_avg(hourly, "dust", idx, 1, 1),
        _window_avg(hourly, "pm2_5", idx, 1, 1),
    )


def _horizon_decay(lead_days: int) -> float:
    if lead_days <= 1:
        return 1.00
    if lead_days == 2:
        return 0.92
    if lead_days <= 4:
        return 0.80
    return 0.65


def compute_sunset_quality(
    meteo_data: Dict[str, Any],
    day_index: Optional[int] = None,
    event_type: str = "sunset",
    target_date: Optional[str] = None,
    ray_60km_data: Optional[Dict[str, Any]] = None,
    ray_150km_data: Optional[Dict[str, Any]] = None,
    aod_data: Optional[Dict[str, Any]] = None,
    lead_days: Optional[int] = None,
) -> Optional[Dict[str, Any]]:
    """Compute normalized 5-factor sunset/sunrise quality from Open-Meteo data."""
    daily = meteo_data.get("daily") or {}
    hourly = meteo_data.get("hourly") or {}
    if not daily or not hourly:
        return None

    daily_times = daily.get("time") or []
    if not daily_times:
        return None

    if target_date is not None:
        resolved_day_idx = _find_day_index(daily_times, target_date)
        if resolved_day_idx is None:
            return {"error": f"Requested date {target_date} is outside forecast range ({daily_times[0]}..{daily_times[-1]})."}
    else:
        resolved_day_idx = day_index if day_index is not None else 0
        if resolved_day_idx < 0 or resolved_day_idx >= len(daily_times):
            return {"error": f"day_index {resolved_day_idx} out of range for {len(daily_times)} forecast days."}
        target_date = str(daily_times[resolved_day_idx])[:10]

    time_key = "sunset" if event_type == "sunset" else "sunrise"
    event_times = daily.get(time_key) or []
    event_iso = str(event_times[resolved_day_idx]) if resolved_day_idx < len(event_times) and event_times[resolved_day_idx] else ""

    default_hour = 18 if event_type == "sunset" else 6
    event_hour = default_hour
    if event_iso and "T" in event_iso:
        try:
            event_hour = int(event_iso.split("T", 1)[1].split(":", 1)[0])
        except (ValueError, IndexError):
            event_hour = default_hour

    hourly_times = hourly.get("time") or []
    idx = _hour_index_for_date(hourly_times, target_date, event_hour)
    if idx is None:
        return {"error": f"No hourly data found for {target_date} near {event_type} hour {event_hour:02d}:00."}

    low_cloud = _window_avg(hourly, "cloud_cover_low", idx, 1, 1)
    mid_cloud = _window_avg(hourly, "cloud_cover_mid", idx, 1, 1)
    high_cloud = _window_avg(hourly, "cloud_cover_high", idx, 1, 1)
    total_cloud = _window_avg(hourly, "cloud_cover", idx, 1, 1)
    humidity = _window_avg(hourly, "relative_humidity_2m", idx, 1, 1)
    visibility = _window_avg(hourly, "visibility", idx, 1, 1)
    vis_km = (visibility / 1000.0) if visibility is not None else None

    rain_hourly = _window_avg(hourly, "precipitation_probability", idx, 1, 1)
    daily_rain_list = daily.get("precipitation_probability_mean") or []
    daily_rain = (
        float(daily_rain_list[resolved_day_idx])
        if resolved_day_idx < len(daily_rain_list) and daily_rain_list[resolved_day_idx] is not None
        else None
    )
    rain_prob = rain_hourly if rain_hourly is not None else (daily_rain if daily_rain is not None else 0.0)

    # Upwind sun-path ray points
    r60_low, r60_mid = _extract_ray_clouds(ray_60km_data, target_date, event_hour)
    r150_low, r150_mid = _extract_ray_clouds(ray_150km_data, target_date, event_hour)

    # Real AOD / Dust / PM2.5
    aod, dust, pm2_5 = _extract_aod_metrics(aod_data, target_date, event_hour)

    # ── 5 normalized sub-scores in [0.0, 1.0] ──
    s_cloud, cloud_type = _score_cloud_canvas(low_cloud, mid_cloud, high_cloud, total_cloud)
    s_horizon, ray_sampled, horizon_note = _score_horizon_clarity(
        r60_low, r60_mid, r150_low, r150_mid, low_cloud, mid_cloud
    )
    s_aerosol, aerosol_mode = _score_aerosol_visibility(aod, vis_km)
    s_humidity, humidity_note = _score_humidity(humidity)
    s_dryness, dryness_note = _score_dryness(rain_prob)

    factor_scores = {
        "cloud_canvas": s_cloud,
        "horizon_clarity": s_horizon,
        "aerosol_visibility": s_aerosol,
        "humidity": s_humidity,
        "dryness": s_dryness,
    }

    weighted = sum(MODEL_WEIGHTS[k] * factor_scores[k] for k in MODEL_WEIGHTS)

    # Physical hard caps prevent unrealistic high scores in storms, double-blocked overcast,
    # or cloudless skies lacking a scattering canvas.
    cap_reason: Optional[str] = None
    if rain_prob > 65.0:
        weighted = min(weighted, 0.28)
        cap_reason = "heavy_rain_risk"
    elif (low_cloud is not None and low_cloud > 75.0) and s_horizon < 0.25:
        weighted = min(weighted, 0.25)
        cap_reason = "double_blocked_overcast"
    elif cloud_type == "clear":
        weighted = min(weighted, 0.42)
        cap_reason = "clear_sky_limited_canvas"

    score = round(_clamp01(weighted), 2)

    # Confidence: data completeness × forecast lead-time decay
    present_core = sum(
        1 for v in [low_cloud, mid_cloud, high_cloud, total_cloud, humidity, vis_km] if v is not None
    )
    completeness = 0.72 * (present_core / 6.0) + (0.16 if ray_sampled else 0.0) + (0.12 if aod is not None else 0.0)
    eff_lead = lead_days if lead_days is not None else resolved_day_idx
    confidence = round(_clamp01(completeness * _horizon_decay(max(0, eff_lead))), 2)

    event_hhmm = event_iso.split("T", 1)[1][:5] if ("T" in event_iso) else ""
    sunrise_list = daily.get("sunrise") or []
    sunset_list = daily.get("sunset") or []
    sunrise_iso = str(sunrise_list[resolved_day_idx]) if resolved_day_idx < len(sunrise_list) and sunrise_list[resolved_day_idx] else ""
    sunset_iso = str(sunset_list[resolved_day_idx]) if resolved_day_idx < len(sunset_list) and sunset_list[resolved_day_idx] else ""

    return {
        "quality": score,
        "source": "open-meteo",
        "confidence": confidence,
        "target_date": target_date,
        "event_type": event_type,
        "event_time_local": event_hhmm,
        "sunset_time": sunset_iso,
        "sunrise_time": sunrise_iso,
        "timezone": meteo_data.get("timezone", "UTC"),
        "utc_offset_seconds": int(meteo_data.get("utc_offset_seconds") or 0),
        "elevation_m": meteo_data.get("elevation"),
        "cloud_cover_low": round(low_cloud, 0) if low_cloud is not None else None,
        "cloud_cover_mid": round(mid_cloud, 0) if mid_cloud is not None else None,
        "cloud_cover_high": round(high_cloud, 0) if high_cloud is not None else None,
        "total_cloud_cover": round(total_cloud, 0) if total_cloud is not None else None,
        "ray_sampled": ray_sampled,
        "ray_60km_low": round(r60_low, 0) if r60_low is not None else None,
        "ray_60km_mid": round(r60_mid, 0) if r60_mid is not None else None,
        "ray_150km_low": round(r150_low, 0) if r150_low is not None else None,
        "ray_150km_mid": round(r150_mid, 0) if r150_mid is not None else None,
        "aod": round(aod, 2) if aod is not None else None,
        "dust": round(dust, 1) if dust is not None else None,
        "pm2_5": round(pm2_5, 1) if pm2_5 is not None else None,
        "visibility_km": round(vis_km, 1) if vis_km is not None else None,
        "humidity": round(humidity, 0) if humidity is not None else None,
        "rain_probability": round(rain_prob, 0),
        "weights": dict(MODEL_WEIGHTS),
        "factor_scores": factor_scores,
        "factors": {
            "cloud_type": cloud_type,
            "horizon_note": horizon_note,
            "aerosol_mode": aerosol_mode,
            "humidity_note": humidity_note,
            "dryness_note": dryness_note,
            "cap_reason": cap_reason,
            **{f"{k}_weighted": round(MODEL_WEIGHTS[k] * factor_scores[k], 3) for k in MODEL_WEIGHTS},
        },
    }


def _parse_sunsethue_raw(data: Dict[str, Any], utc_offset_seconds: int = 0) -> Dict[str, Any]:
    inner = data.get("data") or {}
    tz_obj = timezone(timedelta(seconds=utc_offset_seconds))

    def _convert(iso_str: str) -> str:
        if not iso_str:
            return ""
        if len(iso_str) == 5 and ":" in iso_str:
            return iso_str
        try:
            dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
            return dt.astimezone(tz_obj).strftime("%H:%M")
        except Exception:
            return iso_str

    magics = inner.get("magics") or {}
    gh = magics.get("golden_hour") or []
    bh = magics.get("blue_hour") or []
    return {
        "quality": round(_clamp01(float(inner.get("quality", 0.5))), 2),
        "quality_text": inner.get("quality_text"),
        "cloud_cover": inner.get("cloud_cover"),
        "total_cloud_cover": round(float(inner["cloud_cover"]) * 100, 0) if inner.get("cloud_cover") is not None else None,
        "azimuth_deg": inner.get("direction"),
        "event_time_local": _convert(inner.get("time", "")),
        "golden_hour": [_convert(gh[0]), _convert(gh[1])] if len(gh) == 2 else [],
        "blue_hour": [_convert(bh[0]), _convert(bh[1])] if len(bh) == 2 else [],
        "source": "sunsethue",
    }


def _build_local_result(
    raw: Dict[str, Any],
    location_name: str,
    lat: float,
    lng: float,
    date_str: str,
    event_type: str,
    solar: Dict[str, Any],
    lang: str,
    comparison: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    from .formatters import format_report, quality_emoji

    utc_offset_seconds = int(raw.get("utc_offset_seconds") or 0)
    if raw.get("source") != "sunsethue":
        magics = compute_magic_hours(
            lat,
            lng,
            date_str,
            utc_offset_seconds=utc_offset_seconds,
            event_type=event_type,
            fallback_event_hhmm=raw.get("event_time_local") or None,
        )
        raw.setdefault("golden_hour", magics["golden_hour"])
        raw.setdefault("blue_hour", magics["blue_hour"])
        raw.setdefault("magic_hour_method", magics["method"])
        if not raw.get("event_time_local") and magics.get("event_time_calc"):
            raw["event_time_local"] = magics["event_time_calc"]
        raw["azimuth_deg"] = solar["azimuth_deg"]
        raw["compass_en"] = solar["compass_en"]
        raw["compass_zh"] = solar["compass_zh"]
    else:
        az = raw.get("azimuth_deg") if raw.get("azimuth_deg") is not None else solar["azimuth_deg"]
        raw["azimuth_deg"] = round(float(az), 1)
        raw["compass_en"] = azimuth_to_compass(float(az), "en")
        raw["compass_zh"] = azimuth_to_compass(float(az), "zh")

    merged: Dict[str, Any] = {
        **raw,
        "location": location_name,
        "coordinates": [lat, lng],
        "date": date_str,
        "event_type": event_type,
        "lang": lang,
    }
    if comparison is not None:
        merged["comparison"] = comparison

    merged["short_summary"] = f"{quality_emoji(merged['quality'])} {location_name} {date_str} ({event_type}): {merged['quality']:.0%}"
    merged["discord_message"] = format_report(merged, lang=lang)
    return merged


def run_prediction(
    location: Optional[str] = None,
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    date_str: Optional[str] = None,
    event_type: str = "sunset",
    engine: str = "openmeteo",
    lang: str = "zh",
    allow_geocoding: bool = True,
) -> Dict[str, Any]:
    """Execute a sunset or sunrise quality prediction.

    Args:
      location: City name (Chinese or English) or alias.
      lat, lng: Optional explicit WGS84 coordinates.
      date_str: Optional ``YYYY-MM-DD`` target date (defaults to local date at coordinates).
      event_type: ``"sunset"`` or ``"sunrise"``.
      engine:
        - ``"openmeteo"`` (default): Always use free Open-Meteo 5-factor model.
        - ``"sunsethue"``: Force optional Sunsethue API (requires ``SUNSETHUE_API_KEY``).
        - ``"auto"``: Prefer Sunsethue if key is set, else Open-Meteo.
        - ``"compare"``: Run Open-Meteo and Sunsethue side by side.
      lang: ``"zh"`` or ``"en"``.
    """
    if event_type not in ("sunset", "sunrise"):
        return {"error": f"Invalid event_type '{event_type}'. Use 'sunset' or 'sunrise'.", "source": "failed"}
    if engine not in ("openmeteo", "sunsethue", "auto", "compare"):
        return {"error": f"Invalid engine '{engine}'. Use openmeteo|sunsethue|auto|compare.", "source": "failed"}

    try:
        resolved_lat, resolved_lng, location_name = resolve_location(
            location=location, lat=lat, lng=lng, lang=lang, allow_geocoding=allow_geocoding
        )
    except ValueError as exc:
        return {"error": str(exc), "source": "failed"}

    # Provisional date for solar azimuth (refined once local timezone is known if omitted)
    provisional_date = date_str or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    solar = solar_position_at_event(resolved_lat, resolved_lng, provisional_date, event_type=event_type)

    if engine == "sunsethue":
        sh = predict_sunsethue(resolved_lat, resolved_lng, provisional_date, event_type=event_type)
        if sh is None:
            return {"error": "SUNSETHUE_API_KEY is not set. Use --engine openmeteo or export SUNSETHUE_API_KEY.", "source": "failed"}
        if "error" in sh:
            return {"error": f"Sunsethue request failed: {sh['error']}", "source": "failed"}
        raw = _parse_sunsethue_raw(sh, utc_offset_seconds=0)
        return _build_local_result(raw, location_name, resolved_lat, resolved_lng, provisional_date, event_type, solar, lang)

    if engine == "auto":
        sh = predict_sunsethue(resolved_lat, resolved_lng, provisional_date, event_type=event_type)
        if sh and "error" not in sh:
            raw = _parse_sunsethue_raw(sh, utc_offset_seconds=0)
            return _build_local_result(raw, location_name, resolved_lat, resolved_lng, provisional_date, event_type, solar, lang)

    # Fetch Open-Meteo bundle (local + upwind 60km + 150km) and optional real AOD
    forecast_days = 7
    if date_str:
        try:
            delta_days = (datetime.strptime(date_str[:10], "%Y-%m-%d").date() - datetime.now(timezone.utc).date()).days
            forecast_days = max(3, min(16, delta_days + 2))
        except ValueError:
            return {"error": f"Invalid date format '{date_str}'. Use YYYY-MM-DD.", "source": "failed"}

    bundle = fetch_openmeteo_bundle(resolved_lat, resolved_lng, float(solar["azimuth_deg"]), forecast_days=forecast_days)
    if "_error" in bundle:
        return {"error": f"Open-Meteo request failed: {bundle['_error']}", "source": "failed"}

    local_meteo = bundle["local"]
    utc_offset = int(local_meteo.get("utc_offset_seconds") or 0)
    local_today = (datetime.now(timezone.utc) + timedelta(seconds=utc_offset)).strftime("%Y-%m-%d")
    effective_date = date_str[:10] if date_str else local_today

    # Recompute azimuth for exact local date if date shifted across UTC midnight
    if effective_date != provisional_date:
        solar = solar_position_at_event(resolved_lat, resolved_lng, effective_date, event_type=event_type)

    try:
        lead_days = (
            datetime.strptime(effective_date, "%Y-%m-%d").date()
            - datetime.strptime(local_today, "%Y-%m-%d").date()
        ).days
    except ValueError:
        lead_days = 0

    aod_data = fetch_openmeteo_aod(resolved_lat, resolved_lng, forecast_days=min(5, forecast_days))

    raw = compute_sunset_quality(
        local_meteo,
        event_type=event_type,
        target_date=effective_date,
        ray_60km_data=bundle.get("ray_60km"),
        ray_150km_data=bundle.get("ray_150km"),
        aod_data=aod_data,
        lead_days=max(0, lead_days),
    )
    if raw is None or "error" in raw:
        return {"error": (raw or {}).get("error", "Failed to compute quality score."), "source": "failed"}

    comparison: Optional[Dict[str, Any]] = None
    if engine == "compare":
        sh = predict_sunsethue(resolved_lat, resolved_lng, effective_date, event_type=event_type)
        if sh is None:
            comparison = {"sunsethue": {"available": False, "reason": "SUNSETHUE_API_KEY not set"}}
        elif "error" in sh:
            comparison = {"sunsethue": {"available": False, "reason": sh["error"]}}
        else:
            parsed = _parse_sunsethue_raw(sh, utc_offset_seconds=utc_offset)
            comparison = {
                "sunsethue": {
                    "available": True,
                    "quality": parsed["quality"],
                    "quality_text": parsed.get("quality_text"),
                    "cloud_cover": parsed.get("cloud_cover"),
                    "delta": round(raw["quality"] - parsed["quality"], 2),
                }
            }

    return _build_local_result(
        raw, location_name, resolved_lat, resolved_lng, effective_date, event_type, solar, lang, comparison=comparison
    )
