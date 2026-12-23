from unittest.mock import patch

from sunset_prediction.model import MODEL_WEIGHTS, compute_sunset_quality, run_prediction


def _make_meteo(
    days=("2026-12-23", "2026-12-24", "2026-12-25"),
    sunrise_hour=6,
    sunset_hour=17,
    low=0,
    mid=20,
    high=55,
    total=55,
    vis=22000,
    humidity=50,
    rain=5,
    override_hours=None,
):
    hourly_time = []
    h_low, h_mid, h_high, h_tot, h_vis, h_hum, h_rain = [], [], [], [], [], [], []
    for d in days:
        for h in range(24):
            hourly_time.append(f"{d}T{h:02d}:00")
            ov = (override_hours or {}).get((d, h), {})
            h_low.append(ov.get("low", low))
            h_mid.append(ov.get("mid", mid))
            h_high.append(ov.get("high", high))
            h_tot.append(ov.get("total", total))
            h_vis.append(ov.get("vis", vis))
            h_hum.append(ov.get("humidity", humidity))
            h_rain.append(ov.get("rain", rain))

    return {
        "timezone": "Asia/Shanghai",
        "utc_offset_seconds": 28800,
        "elevation": 13.0,
        "daily": {
            "time": list(days),
            "sunrise": [f"{d}T{sunrise_hour:02d}:52" for d in days],
            "sunset": [f"{d}T{sunset_hour:02d}:04" for d in days],
            "precipitation_probability_mean": [rain for _ in days],
        },
        "hourly": {
            "time": hourly_time,
            "cloud_cover_low": h_low,
            "cloud_cover_mid": h_mid,
            "cloud_cover_high": h_high,
            "cloud_cover": h_tot,
            "visibility": h_vis,
            "relative_humidity_2m": h_hum,
            "precipitation_probability": h_rain,
        },
    }


def _make_aod(days=("2026-12-23", "2026-12-24", "2026-12-25"), aod=0.18):
    times = [f"{d}T{h:02d}:00" for d in days for h in range(24)]
    return {
        "hourly": {
            "time": times,
            "aerosol_optical_depth": [aod for _ in times],
            "dust": [5.0 for _ in times],
            "pm2_5": [15.0 for _ in times],
        }
    }


def test_weights_sum_to_one():
    assert abs(sum(MODEL_WEIGHTS.values()) - 1.0) < 1e-9


def test_high_canvas_and_clear_horizon_scores_high():
    local = _make_meteo(low=5, mid=25, high=55, total=55, vis=22000, humidity=50, rain=5)
    ray60 = _make_meteo(low=5, mid=10, high=20, total=25)
    ray150 = _make_meteo(low=0, mid=5, high=15, total=15)
    aod = _make_aod(aod=0.18)

    res = compute_sunset_quality(
        local, event_type="sunset", target_date="2026-12-23",
        ray_60km_data=ray60, ray_150km_data=ray150, aod_data=aod, lead_days=0,
    )
    assert res["quality"] >= 0.85
    assert res["ray_sampled"] is True
    assert res["aod"] == 0.18
    assert res["factors"]["cloud_type"] == "high_mid_canvas"
    assert res["confidence"] >= 0.95


def test_upwind_blocked_horizon_lowers_score_significantly():
    local = _make_meteo(low=5, mid=25, high=55, total=55, vis=22000, humidity=50, rain=5)
    clear_ray = _make_meteo(low=0, mid=5, high=15, total=15)
    blocked_ray = _make_meteo(low=95, mid=80, high=50, total=98)

    r_clear = compute_sunset_quality(local, target_date="2026-12-23", ray_60km_data=clear_ray, ray_150km_data=clear_ray)
    r_block = compute_sunset_quality(local, target_date="2026-12-23", ray_60km_data=blocked_ray, ray_150km_data=blocked_ray)
    assert r_clear["quality"] - r_block["quality"] >= 0.20
    assert r_block["factors"]["horizon_note"] == "blocked"


def test_storm_and_overcast_capped_low():
    local = _make_meteo(low=95, mid=90, high=80, total=100, vis=3000, humidity=96, rain=90)
    ray = _make_meteo(low=95, mid=90, high=80, total=100)
    res = compute_sunset_quality(local, target_date="2026-12-23", ray_60km_data=ray, ray_150km_data=ray)
    assert res["quality"] <= 0.28
    assert res["factors"]["cap_reason"] == "heavy_rain_risk"


def test_clear_sky_capped_below_fire_clouds():
    local = _make_meteo(low=0, mid=0, high=0, total=0, vis=35000, humidity=50, rain=0)
    ray = _make_meteo(low=0, mid=0, high=0, total=0)
    aod = _make_aod(aod=0.12)
    res = compute_sunset_quality(local, target_date="2026-12-23", ray_60km_data=ray, ray_150km_data=ray, aod_data=aod)
    assert res["factors"]["cloud_type"] == "clear"
    assert res["factors"]["cap_reason"] == "clear_sky_limited_canvas"
    assert res["quality"] <= 0.42


def test_sunrise_picks_morning_hours_not_evening():
    # Make morning (05-07) ideal high clouds, while evening (16-19) is terrible overcast rain
    overrides = {}
    for h in [16, 17, 18, 19]:
        overrides[("2026-12-23", h)] = {"low": 100, "mid": 100, "high": 100, "total": 100, "humidity": 95, "rain": 90, "vis": 2000}
    local = _make_meteo(low=0, mid=20, high=55, total=55, vis=24000, humidity=50, rain=0, override_hours=overrides)
    ray = _make_meteo(low=5, mid=10, high=20, total=25, override_hours=overrides)

    sunrise_res = compute_sunset_quality(local, event_type="sunrise", target_date="2026-12-23", ray_60km_data=ray, ray_150km_data=ray)
    sunset_res = compute_sunset_quality(local, event_type="sunset", target_date="2026-12-23", ray_60km_data=ray, ray_150km_data=ray)

    assert sunrise_res["quality"] >= 0.80
    assert sunset_res["quality"] <= 0.28
    assert sunrise_res["event_time_local"] == "06:52"


def test_exact_date_matching_multi_day_and_lead_decay():
    days = tuple(f"2026-12-{23 + i}" for i in range(6))
    local = _make_meteo(days=days, low=5, mid=20, high=50, total=50)
    r_d0 = compute_sunset_quality(local, target_date="2026-12-23", lead_days=0)
    r_d5 = compute_sunset_quality(local, target_date="2026-12-28", lead_days=5)
    assert r_d0["target_date"] == "2026-12-23"
    assert r_d5["target_date"] == "2026-12-28"
    assert r_d5["confidence"] < r_d0["confidence"]


def test_aod_missing_falls_back_to_visibility_and_zero_preserved():
    local = _make_meteo(low=0, mid=0, high=50, total=50, vis=22000, humidity=50, rain=0)
    res = compute_sunset_quality(local, target_date="2026-12-23", aod_data=None)
    assert res["aod"] is None
    assert res["factors"]["aerosol_mode"] == "visibility"
    # Ensure 0 is preserved, not converted to None!
    assert res["cloud_cover_low"] == 0.0
    assert res["cloud_cover_mid"] == 0.0


def test_default_engine_openmeteo_not_hijacked_by_sunsethue_env(monkeypatch):
    monkeypatch.setenv("SUNSETHUE_API_KEY", "fake-key-should-not-be-used")
    fake_bundle = {
        "local": _make_meteo(),
        "ray_60km": _make_meteo(low=5, mid=5),
        "ray_150km": _make_meteo(low=5, mid=5),
        "ray_coords": {},
    }
    with patch("sunset_prediction.model.fetch_openmeteo_bundle", return_value=fake_bundle), \
         patch("sunset_prediction.model.fetch_openmeteo_aod", return_value=_make_aod()), \
         patch("sunset_prediction.model.predict_sunsethue") as mock_sh:
        res = run_prediction(location="Hangzhou", date_str="2026-12-23", engine="openmeteo", lang="en")
    mock_sh.assert_not_called()
    assert res["source"] == "open-meteo"


def test_compare_engine_reports_sunsethue_delta(monkeypatch):
    monkeypatch.setenv("SUNSETHUE_API_KEY", "test-key")
    fake_bundle = {
        "local": _make_meteo(low=5, mid=20, high=55, total=55, vis=22000, humidity=50, rain=5),
        "ray_60km": _make_meteo(low=5, mid=5),
        "ray_150km": _make_meteo(low=5, mid=5),
        "ray_coords": {},
    }
    fake_sh = {"data": {"quality": 0.40, "quality_text": "Fair", "cloud_cover": 0.55, "direction": 244.0, "time": "2026-12-23T09:04:00Z"}}
    with patch("sunset_prediction.model.fetch_openmeteo_bundle", return_value=fake_bundle), \
         patch("sunset_prediction.model.fetch_openmeteo_aod", return_value=_make_aod()), \
         patch("sunset_prediction.model.predict_sunsethue", return_value=fake_sh):
        res = run_prediction(location="Hangzhou", date_str="2026-12-23", engine="compare", lang="en")
    assert res["comparison"]["sunsethue"]["available"] is True
    assert abs(res["comparison"]["sunsethue"]["delta"] - (res["quality"] - 0.40)) < 1e-6
