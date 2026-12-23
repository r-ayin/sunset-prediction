import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from sunset_prediction.cli import main as cli_main
from sunset_prediction.formatters import format_feishu_card, format_report


def _sample_result(event_type="sunset", lang="en"):
    return {
        "quality": 0.82,
        "source": "open-meteo",
        "location": "Hangzhou" if lang == "en" else "杭州",
        "coordinates": [30.2741, 120.1551],
        "date": "2026-12-23",
        "event_type": event_type,
        "event_time_local": "17:04" if event_type == "sunset" else "06:52",
        "timezone": "Asia/Shanghai",
        "utc_offset_seconds": 28800,
        "azimuth_deg": 242.5 if event_type == "sunset" else 117.5,
        "compass_en": "WSW" if event_type == "sunset" else "ESE",
        "compass_zh": "西偏南" if event_type == "sunset" else "东偏南",
        "golden_hour": ["16:28", "17:04"] if event_type == "sunset" else ["06:52", "07:28"],
        "blue_hour": ["17:20", "17:32"] if event_type == "sunset" else ["06:24", "06:36"],
        "cloud_cover_low": 5.0,
        "cloud_cover_mid": 20.0,
        "cloud_cover_high": 55.0,
        "total_cloud_cover": 55.0,
        "ray_sampled": True,
        "ray_60km_low": 5.0,
        "ray_150km_low": 10.0,
        "aod": 0.18,
        "visibility_km": 22.0,
        "humidity": 50.0,
        "rain_probability": 5.0,
        "confidence": 0.96,
        "weights": {"cloud_canvas": 0.30, "horizon_clarity": 0.25, "aerosol_visibility": 0.20, "humidity": 0.15, "dryness": 0.10},
        "factor_scores": {"cloud_canvas": 0.93, "horizon_clarity": 0.95, "aerosol_visibility": 0.96, "humidity": 0.96, "dryness": 1.0},
        "factors": {"cloud_type": "high_mid_canvas", "horizon_note": "clear_path"},
        "short_summary": "🔥 Hangzhou 2026-12-23 (sunset): 82%",
        "lang": lang,
    }


def test_format_report_bilingual_and_sunrise():
    en_txt = format_report(_sample_result("sunrise", "en"), lang="en")
    assert "Sunrise Forecast" in en_txt
    assert "Sunrise: 06:52" in en_txt
    assert "Sun-Path Horizon" in en_txt
    assert "AOD: 0.18" in en_txt

    zh_txt = format_report(_sample_result("sunrise", "zh"), lang="zh")
    assert "朝霞预报" in zh_txt
    assert "日出：06:52" in zh_txt
    assert "光路通透度" in zh_txt


def test_format_feishu_card_structure():
    card = format_feishu_card(_sample_result("sunset", "zh"), lang="zh")
    assert card["msg_type"] == "interactive"
    assert "header" in card["card"]
    assert card["card"]["header"]["template"] == "orange"
    assert any(el["tag"] == "markdown" for el in card["card"]["elements"])


def test_cli_json_short_feishu_and_discord(capsys):
    fake = _sample_result("sunset", "en")
    with patch("sunset_prediction.cli.run_prediction", return_value=fake):
        cli_main(["--location", "Hangzhou", "--lang", "en", "--json"])
        out_json = json.loads(capsys.readouterr().out)
        assert out_json["quality"] == 0.82
        assert out_json["aod"] == 0.18
        assert out_json["ray_sampled"] is True

        cli_main(["--location", "Hangzhou", "--lang", "en", "--short"])
        assert "82%" in capsys.readouterr().out

        cli_main(["--location", "Hangzhou", "--lang", "en", "--feishu"])
        out_card = json.loads(capsys.readouterr().out)
        assert out_card["msg_type"] == "interactive"

        cli_main(["--location", "Hangzhou", "--lang", "en", "--discord"])
        assert "Sunset Forecast" in capsys.readouterr().out


def test_wrapper_script_help():
    script = Path(__file__).resolve().parent.parent / "scripts" / "predict-sunset.py"
    proc = subprocess.run([sys.executable, str(script), "--help"], capture_output=True, text=True, check=True)
    assert "--engine" in proc.stdout
    assert "--feishu" in proc.stdout
    assert "--lang" in proc.stdout
