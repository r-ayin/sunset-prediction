from unittest.mock import patch

import pytest

from sunset_prediction.locations import resolve_location


def test_builtin_bilingual_aliases():
    lat, lng, name = resolve_location("杭州", lang="zh", allow_geocoding=False)
    assert abs(lat - 30.2741) < 0.01 and abs(lng - 120.1551) < 0.01
    assert name == "杭州"

    lat_en, _, name_en = resolve_location("Hangzhou", lang="en", allow_geocoding=False)
    assert abs(lat_en - 30.2741) < 0.01
    assert name_en == "Hangzhou"

    # Previously missing Dali must be in built-in table with correct Yunnan coordinates
    dlat, dlng, dname = resolve_location("大理", lang="zh", allow_geocoding=False)
    assert 25.4 <= dlat <= 25.8 and 100.1 <= dlng <= 100.4
    assert dname == "大理"

    tlat, tlng, tname = resolve_location("东京", lang="en", allow_geocoding=False)
    assert 35.5 <= tlat <= 35.9 and 139.5 <= tlng <= 139.9
    assert tname == "Tokyo"

    slat, _, sname = resolve_location("SF", lang="en", allow_geocoding=False)
    assert 37.7 <= slat <= 37.9
    assert sname == "San Francisco"


def test_explicit_coordinates():
    lat, lng, name = resolve_location(lat=40.7128, lng=-74.0060)
    assert lat == 40.7128 and lng == -74.0060
    assert "40.7128" in name


def test_default_when_no_location_given(monkeypatch):
    monkeypatch.delenv("SUNSET_LOCATION", raising=False)
    lat, lng, name = resolve_location(lang="zh", allow_geocoding=False)
    assert name == "杭州" and abs(lat - 30.2741) < 0.01


def test_unknown_city_raises_instead_of_falling_back_to_hangzhou():
    with pytest.raises(ValueError, match="Unknown location"):
        resolve_location("DefinitelyNotARealCityXYZ", allow_geocoding=False)


def test_geocoding_prefers_highest_population():
    fake_payload = {
        "results": [
            {"name": "Smallville", "latitude": 1.0, "longitude": 1.0, "population": 200, "feature_code": "PPL", "country_code": "XX"},
            {"name": "BigCity", "latitude": 52.52, "longitude": 13.405, "population": 3600000, "feature_code": "PPLC", "country_code": "DE"},
        ]
    }

    class FakeResp:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self):
            import json
            return json.dumps(fake_payload).encode("utf-8")

    with patch("urllib.request.urlopen", return_value=FakeResp()):
        lat, lng, name = resolve_location("BigCity", lang="en", allow_geocoding=True)
    assert abs(lat - 52.52) < 0.01 and abs(lng - 13.405) < 0.01
    assert "BigCity" in name
