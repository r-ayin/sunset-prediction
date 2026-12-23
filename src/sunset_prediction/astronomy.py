"""Pure-stdlib solar geometry, azimuth, great-circle ray points, and magic hours.

Based on the NOAA Solar Position Algorithm approximations (equation of time,
solar declination, and solar hour angle). Uses only Python's standard ``math``
and ``datetime`` modules.
"""

from __future__ import annotations

import math
from datetime import date, datetime
from typing import Dict, Optional, Tuple

EARTH_RADIUS_KM = 6371.0

_COMPASS_EN = [
    "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
]
_COMPASS_ZH = [
    "北", "北偏东", "东北", "东偏北", "东", "东偏南", "东南", "南偏东",
    "南", "南偏西", "西南", "西偏南", "西", "西偏北", "西北", "北偏西",
]


def _normalize_date(date_obj: date | datetime | str) -> date:
    if isinstance(date_obj, datetime):
        return date_obj.date()
    if isinstance(date_obj, date):
        return date_obj
    return datetime.strptime(date_obj[:10], "%Y-%m-%d").date()


def _solar_declination_and_eqtime(d: date, hour_utc: float = 12.0) -> Tuple[float, float]:
    """Return (declination_rad, equation_of_time_minutes) via NOAA approximation."""
    day_of_year = d.timetuple().tm_yday
    days_in_year = 366 if (d.year % 4 == 0 and (d.year % 100 != 0 or d.year % 400 == 0)) else 365
    gamma = 2.0 * math.pi / days_in_year * (day_of_year - 1 + (hour_utc - 12.0) / 24.0)

    eqtime = 229.18 * (
        0.000075
        + 0.001868 * math.cos(gamma)
        - 0.032077 * math.sin(gamma)
        - 0.014615 * math.cos(2.0 * gamma)
        - 0.040849 * math.sin(2.0 * gamma)
    )
    decl = (
        0.006918
        - 0.399912 * math.cos(gamma)
        + 0.070257 * math.sin(gamma)
        - 0.006758 * math.cos(2.0 * gamma)
        + 0.000907 * math.sin(2.0 * gamma)
        - 0.002697 * math.cos(3.0 * gamma)
        + 0.00148 * math.sin(3.0 * gamma)
    )
    return decl, eqtime


def _hour_angle_for_elevation(lat_deg: float, decl_rad: float, elevation_deg: float) -> Optional[float]:
    """Return solar hour angle magnitude in degrees for target elevation, or None if polar."""
    lat_rad = math.radians(max(-89.9, min(89.9, lat_deg)))
    zenith_rad = math.radians(90.0 - elevation_deg)
    denom = math.cos(lat_rad) * math.cos(decl_rad)
    if abs(denom) < 1e-10:
        return None
    cos_ha = (math.cos(zenith_rad) - math.sin(lat_rad) * math.sin(decl_rad)) / denom
    if cos_ha < -1.0 or cos_ha > 1.0:
        return None
    return math.degrees(math.acos(cos_ha))


def _minutes_to_hhmm(minutes_local: float) -> str:
    wrapped = int(round(minutes_local)) % 1440
    return f"{wrapped // 60:02d}:{wrapped % 60:02d}"


def _parse_hhmm_to_minutes(hhmm: Optional[str]) -> Optional[int]:
    if not hhmm or ":" not in hhmm:
        return None
    try:
        parts = hhmm.strip().split(":")
        return int(parts[0]) * 60 + int(parts[1])
    except (ValueError, IndexError):
        return None


def azimuth_to_compass(azimuth_deg: float, lang: str = "en") -> str:
    """Convert bearing in degrees [0, 360) to 16-wind compass label."""
    idx = int(((azimuth_deg % 360.0) + 11.25) // 22.5) % 16
    return _COMPASS_ZH[idx] if lang == "zh" else _COMPASS_EN[idx]


def destination_point(
    lat_deg: float, lng_deg: float, bearing_deg: float, distance_km: float
) -> Tuple[float, float]:
    """Spherical great-circle destination coordinate (lat, lng) from start point."""
    lat1 = math.radians(lat_deg)
    lng1 = math.radians(lng_deg)
    brng = math.radians(bearing_deg)
    angular = distance_km / EARTH_RADIUS_KM

    sin_lat2 = math.sin(lat1) * math.cos(angular) + math.cos(lat1) * math.sin(angular) * math.cos(brng)
    sin_lat2 = max(-1.0, min(1.0, sin_lat2))
    lat2 = math.asin(sin_lat2)

    y = math.sin(brng) * math.sin(angular) * math.cos(lat1)
    x = math.cos(angular) - math.sin(lat1) * math.sin(lat2)
    lng2 = lng1 + math.atan2(y, x)

    # Normalize longitude to [-180, 180]
    lng2_deg = (math.degrees(lng2) + 540.0) % 360.0 - 180.0
    lat2_deg = max(-89.9, min(89.9, math.degrees(lat2)))
    return round(lat2_deg, 4), round(lng2_deg, 4)


def solar_position_at_event(
    lat_deg: float,
    lng_deg: float,
    date_obj: date | datetime | str,
    event_type: str = "sunset",
) -> Dict[str, object]:
    """Compute solar azimuth (degrees clockwise from true north) at sunset or sunrise.

    At polar latitudes where the sun does not cross -0.833° on ``date_obj``,
    falls back cleanly to cardinal west (270°) or east (90°) and sets ``polar=True``.
    """
    d = _normalize_date(date_obj)
    decl_rad, eqtime = _solar_declination_and_eqtime(d, hour_utc=12.0)

    # Refine declination near actual event time in UTC
    approx_ha = _hour_angle_for_elevation(lat_deg, decl_rad, -0.833)
    if approx_ha is not None:
        signed_ha = approx_ha if event_type == "sunset" else -approx_ha
        event_utc_min = 720.0 - 4.0 * (lng_deg - signed_ha) - eqtime
        decl_rad, eqtime = _solar_declination_and_eqtime(d, hour_utc=max(0.0, min(24.0, event_utc_min / 60.0)))

    ha_deg = _hour_angle_for_elevation(lat_deg, decl_rad, -0.833)
    if ha_deg is None:
        az = 270.0 if event_type == "sunset" else 90.0
        return {
            "azimuth_deg": az,
            "compass_en": azimuth_to_compass(az, "en"),
            "compass_zh": azimuth_to_compass(az, "zh"),
            "declination_deg": round(math.degrees(decl_rad), 2),
            "polar": True,
        }

    lat_rad = math.radians(max(-89.9, min(89.9, lat_deg)))
    zenith_rad = math.radians(90.833)
    denom = math.cos(lat_rad) * math.sin(zenith_rad)
    if abs(denom) < 1e-10:
        cos_az = 0.0
    else:
        cos_az = (math.sin(decl_rad) - math.sin(lat_rad) * math.cos(zenith_rad)) / denom
    cos_az = max(-1.0, min(1.0, cos_az))
    # Angle from true North (0°=N, 90°=E, 180°=S)
    az_from_north = math.degrees(math.acos(cos_az))
    azimuth_deg = (360.0 - az_from_north) % 360.0 if event_type == "sunset" else az_from_north % 360.0

    return {
        "azimuth_deg": round(azimuth_deg, 1),
        "compass_en": azimuth_to_compass(azimuth_deg, "en"),
        "compass_zh": azimuth_to_compass(azimuth_deg, "zh"),
        "declination_deg": round(math.degrees(decl_rad), 2),
        "polar": False,
    }


def _solve_local_event_time(
    lat_deg: float,
    lng_deg: float,
    d: date,
    utc_offset_seconds: int,
    elevation_deg: float,
    event_type: str,
) -> Optional[float]:
    """Return local time in minutes past midnight for sun crossing ``elevation_deg``."""
    utc_offset_min = utc_offset_seconds / 60.0
    decl_rad, eqtime = _solar_declination_and_eqtime(d, hour_utc=12.0)
    ha_deg = _hour_angle_for_elevation(lat_deg, decl_rad, elevation_deg)
    if ha_deg is None:
        return None
    signed_ha = ha_deg if event_type == "sunset" else -ha_deg
    event_utc_min = 720.0 - 4.0 * (lng_deg - signed_ha) - eqtime

    # One refinement iteration using declination near actual UTC time
    decl_rad2, eqtime2 = _solar_declination_and_eqtime(d, hour_utc=event_utc_min / 60.0)
    ha_deg2 = _hour_angle_for_elevation(lat_deg, decl_rad2, elevation_deg)
    if ha_deg2 is None:
        return None
    signed_ha2 = ha_deg2 if event_type == "sunset" else -ha_deg2
    event_utc_min2 = 720.0 - 4.0 * (lng_deg - signed_ha2) - eqtime2
    return event_utc_min2 + utc_offset_min


def compute_magic_hours(
    lat_deg: float,
    lng_deg: float,
    date_obj: date | datetime | str,
    utc_offset_seconds: int = 0,
    event_type: str = "sunset",
    fallback_event_hhmm: Optional[str] = None,
) -> Dict[str, object]:
    """Compute latitude-aware golden hour (+6° to -0.833°) and blue hour (-4° to -6°).

    Safely falls back to offset estimates from ``fallback_event_hhmm`` at polar
    latitudes where the sun does not reach the target elevation angle.
    """
    d = _normalize_date(date_obj)
    t_horizon = _solve_local_event_time(lat_deg, lng_deg, d, utc_offset_seconds, -0.833, event_type)
    t_gold_hi = _solve_local_event_time(lat_deg, lng_deg, d, utc_offset_seconds, 6.0, event_type)
    t_blue_4 = _solve_local_event_time(lat_deg, lng_deg, d, utc_offset_seconds, -4.0, event_type)
    t_blue_6 = _solve_local_event_time(lat_deg, lng_deg, d, utc_offset_seconds, -6.0, event_type)

    fallback_min = _parse_hhmm_to_minutes(fallback_event_hhmm)
    event_min = t_horizon if t_horizon is not None else fallback_min
    is_fallback = False

    if t_horizon is not None and t_gold_hi is not None:
        if event_type == "sunset":
            golden = (_minutes_to_hhmm(t_gold_hi), _minutes_to_hhmm(t_horizon))
        else:
            golden = (_minutes_to_hhmm(t_horizon), _minutes_to_hhmm(t_gold_hi))
    elif event_min is not None:
        is_fallback = True
        if event_type == "sunset":
            golden = (_minutes_to_hhmm(event_min - 35), _minutes_to_hhmm(event_min))
        else:
            golden = (_minutes_to_hhmm(event_min), _minutes_to_hhmm(event_min + 35))
    else:
        is_fallback = True
        golden = ("", "")

    if t_blue_4 is not None and t_blue_6 is not None:
        if event_type == "sunset":
            blue = (_minutes_to_hhmm(t_blue_4), _minutes_to_hhmm(t_blue_6))
        else:
            blue = (_minutes_to_hhmm(t_blue_6), _minutes_to_hhmm(t_blue_4))
    elif event_min is not None:
        is_fallback = True
        if event_type == "sunset":
            blue = (_minutes_to_hhmm(event_min + 18), _minutes_to_hhmm(event_min + 30))
        else:
            blue = (_minutes_to_hhmm(event_min - 30), _minutes_to_hhmm(event_min - 18))
    else:
        is_fallback = True
        blue = ("", "")

    return {
        "event_time_calc": _minutes_to_hhmm(t_horizon) if t_horizon is not None else (fallback_event_hhmm or ""),
        "golden_hour": list(golden),
        "blue_hour": list(blue),
        "method": "fallback_offset" if is_fallback else "solar_elevation",
    }
