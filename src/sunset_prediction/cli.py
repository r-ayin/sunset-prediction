"""Command-line interface for sunset-prediction (``sunset-predict``)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Dict, Optional

from .formatters import format_feishu_card, format_report, send_webhook
from .model import run_prediction


def _json_safe_payload(result: Dict[str, Any]) -> Dict[str, Any]:
    keys = [
        "quality",
        "source",
        "location",
        "coordinates",
        "date",
        "event_type",
        "event_time_local",
        "timezone",
        "utc_offset_seconds",
        "elevation_m",
        "azimuth_deg",
        "compass_en",
        "compass_zh",
        "golden_hour",
        "blue_hour",
        "magic_hour_method",
        "cloud_cover_low",
        "cloud_cover_mid",
        "cloud_cover_high",
        "total_cloud_cover",
        "ray_sampled",
        "ray_60km_low",
        "ray_60km_mid",
        "ray_150km_low",
        "ray_150km_mid",
        "aod",
        "dust",
        "pm2_5",
        "visibility_km",
        "humidity",
        "rain_probability",
        "confidence",
        "weights",
        "factor_scores",
        "factors",
        "comparison",
        "short_summary",
    ]
    out: Dict[str, Any] = {k: result.get(k) for k in keys if k in result}
    out["short"] = result.get("short_summary")
    return out


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sunset-predict",
        description="Free open-source sunset & sunrise quality prediction engine (Open-Meteo, zero API key).",
    )
    parser.add_argument("--location", type=str, default=None, help="City name (zh/en) or alias, e.g. 杭州, Hangzhou, Tokyo.")
    parser.add_argument("--lat", type=float, default=None, help="Latitude (WGS84).")
    parser.add_argument("--lng", type=float, default=None, help="Longitude (WGS84).")
    parser.add_argument("--date", type=str, default=None, help="Target date YYYY-MM-DD (defaults to local today).")
    parser.add_argument("--type", dest="event_type", choices=["sunset", "sunrise"], default="sunset", help="Event type.")
    parser.add_argument(
        "--engine",
        choices=["openmeteo", "sunsethue", "auto", "compare"],
        default="openmeteo",
        help="Forecast engine (default: openmeteo).",
    )
    parser.add_argument("--lang", choices=["zh", "en"], default="zh", help="Output language (default: zh).")
    parser.add_argument("--discord", action="store_true", help="Format output for Discord markdown.")
    parser.add_argument("--feishu", action="store_true", help="Output Feishu (Lark) interactive card JSON.")
    parser.add_argument("--short", action="store_true", help="Print a single-line summary.")
    parser.add_argument("--json", action="store_true", help="Print structured JSON output.")
    parser.add_argument(
        "--webhook-url",
        type=str,
        default=None,
        help="Optional Discord or Feishu webhook URL to push the forecast directly.",
    )
    return parser


def main(argv: Optional[list[str]] = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    result = run_prediction(
        location=args.location,
        lat=args.lat,
        lng=args.lng,
        date_str=args.date,
        event_type=args.event_type,
        engine=args.engine,
        lang=args.lang,
    )

    if "error" in result:
        print(f"Error: {result['error']}", file=sys.stderr)
        sys.exit(1)

    webhook_url = args.webhook_url
    if not webhook_url:
        if args.feishu:
            webhook_url = os.environ.get("FEISHU_WEBHOOK_URL", "").strip() or None
        elif args.discord:
            webhook_url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip() or None

    if args.feishu:
        card = format_feishu_card(result, lang=args.lang)
        if webhook_url:
            ok, msg = send_webhook(webhook_url, card)
            if not ok:
                print(f"Webhook failed: {msg}", file=sys.stderr)
                sys.exit(1)
        print(json.dumps(card, ensure_ascii=False, indent=2))
        return

    report = format_report(result, lang=args.lang)
    if webhook_url:
        payload: Dict[str, Any]
        if "feishu" in webhook_url or "larksuite" in webhook_url:
            payload = format_feishu_card(result, lang=args.lang)
        else:
            payload = {"content": report}
        ok, msg = send_webhook(webhook_url, payload)
        if not ok:
            print(f"Webhook failed: {msg}", file=sys.stderr)
            sys.exit(1)

    if args.short:
        print(result["short_summary"])
    elif args.json:
        print(json.dumps(_json_safe_payload(result), ensure_ascii=False, indent=2))
    else:
        print(report)


if __name__ == "__main__":
    main()
