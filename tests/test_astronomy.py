import math
from datetime import date

from sunset_prediction.astronomy import (
    azimuth_to_compass,
    compute_magic_hours,
    destination_point,
    solar_position_at_event,
)


def _haversine_km(lat1, lng1, lat2, lng2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def test_solar_azimuth_hangzhou_summer_and_winter():
    summer_set = solar_position_at_event(30.2741, 120.1551, date(2026, 6, 21), "sunset")
    winter_set = solar_position_at_event(30.2741, 120.1551, date(2026, 12, 21), "sunset")
    summer_rise = solar_position_at_event(30.2741, 120.1551, date(2026, 6, 21), "sunrise")

    assert 290 <= summer_set["azimuth_deg"] <= 305
    assert 235 <= winter_set["azimuth_deg"] <= 250
    assert 55 <= summer_rise["azimuth_deg"] <= 70
    assert summer_set["polar"] is False


def test_solar_azimuth_sydney_southern_hemisphere():
    dec_set = solar_position_at_event(-33.8688, 151.2093, date(2026, 12, 21), "sunset")
    dec_rise = solar_position_at_event(-33.8688, 151.2093, date(2026, 12, 21), "sunrise")
    assert 235 <= dec_set["azimuth_deg"] <= 250
    assert 110 <= dec_rise["azimuth_deg"] <= 125


def test_great_circle_destination_point():
    lat2, lng2 = destination_point(30.2741, 120.1551, 242.0, 60.0)
    dist = _haversine_km(30.2741, 120.1551, lat2, lng2)
    assert abs(dist - 60.0) < 0.5

    lat3, lng3 = destination_point(30.2741, 120.1551, 242.0, 150.0)
    dist3 = _haversine_km(30.2741, 120.1551, lat3, lng3)
    assert abs(dist3 - 150.0) < 0.5


def test_magic_hours_hangzhou_and_reykjavik_polar_safety():
    hz = compute_magic_hours(30.2741, 120.1551, date(2026, 12, 23), utc_offset_seconds=8 * 3600, event_type="sunset")
    assert hz["method"] == "solar_elevation"
    assert len(hz["golden_hour"]) == 2 and ":" in hz["golden_hour"][0]
    assert hz["golden_hour"][0] < hz["golden_hour"][1]
    assert hz["blue_hour"][0] < hz["blue_hour"][1]

    # Reykjavik near summer solstice: blue hour sun angle (-6°) does not occur; must not crash
    rk = compute_magic_hours(
        64.1466, -21.9426, date(2026, 6, 21),
        utc_offset_seconds=0, event_type="sunset", fallback_event_hhmm="23:55",
    )
    assert len(rk["golden_hour"]) == 2
    assert len(rk["blue_hour"]) == 2
    assert rk["method"] == "fallback_offset"

    # High arctic midnight sun fallback
    polar = compute_magic_hours(
        78.22, 15.63, date(2026, 6, 21),
        utc_offset_seconds=2 * 3600, event_type="sunset", fallback_event_hhmm="00:00",
    )
    assert polar["method"] == "fallback_offset"
    assert polar["golden_hour"][0] != ""


def test_azimuth_to_compass():
    assert azimuth_to_compass(0, "en") == "N"
    assert azimuth_to_compass(90, "en") == "E"
    assert azimuth_to_compass(270, "zh") == "西"
