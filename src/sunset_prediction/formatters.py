"""Bilingual report, Discord, Feishu (Lark) Interactive Card, and webhook helpers."""

from __future__ import annotations

import json
import urllib.request
from typing import Any, Dict, Tuple

from .locations import get_spots


def quality_emoji(score: float) -> str:
    if score >= 0.75:
        return "🔥"
    if score >= 0.50:
        return "🌤️"
    if score >= 0.25:
        return "🌥️"
    return "☁️"


def quality_label(score: float, lang: str = "zh") -> str:
    if lang == "en":
        if score >= 0.75:
            return "Excellent — vivid afterglow potential"
        if score >= 0.60:
            return "Good — worth shooting"
        if score >= 0.45:
            return "Fair — moderate color possible"
        if score >= 0.25:
            return "Weak — low expectations"
        return "Poor — skip or shoot indoors"
    if score >= 0.75:
        return "绝佳！火烧云级别"
    if score >= 0.60:
        return "不错，值得出工"
    if score >= 0.45:
        return "一般，可拍可不拍"
    if score >= 0.25:
        return "偏弱，别抱太高期望"
    return "很差，改天吧"


_CLOUD_LABELS = {
    "high_mid_canvas": ("高/中云主导（卷云/高积云，最佳散射幕布）", "High/mid cloud canvas (ideal scattering)"),
    "low_cloud_dominant": ("低云主导（层积云，需地平线有缝隙）", "Low cloud dominant (needs horizon gap)"),
    "mixed": ("混合云层", "Mixed cloud layers"),
    "clear": ("晴空（缺乏散射云层，色彩偏淡）", "Clear sky (limited scattering canvas)"),
    "low_overcast": ("厚低云阴天（光线易被遮挡）", "Low overcast (likely blocked)"),
    "overcast": ("阴天（云层过厚）", "Overcast (heavily blocked)"),
}

_HORIZON_LABELS = {
    "clear_path": ("光路通透", "Clear beam path"),
    "partial_opening": ("局部透光", "Partial openings"),
    "partially_blocked": ("局部受阻", "Partially blocked"),
    "blocked": ("地平线受阻", "Blocked horizon"),
}


def _confidence_tag(conf: float, lang: str) -> str:
    if lang == "en":
        level = "High" if conf >= 0.80 else "Medium" if conf >= 0.60 else "Low"
        return f"{conf:.0%} ({level})"
    level = "🟢高" if conf >= 0.80 else "🟡中" if conf >= 0.60 else "🔴低"
    return f"{conf:.0%}（{level}）"


def format_report(result: Dict[str, Any], lang: str = "zh") -> str:
    """Format a human- and Discord-friendly bilingual sunset/sunrise forecast."""
    quality = float(result.get("quality", 0.0))
    emoji = quality_emoji(quality)
    label = quality_label(quality, lang=lang)
    source = result.get("source", "open-meteo")
    event_type = result.get("event_type", "sunset")
    loc = result.get("location", "")
    date_str = result.get("date", "")
    factors = result.get("factors") or {}
    fscores = result.get("factor_scores") or {}

    if lang == "en":
        ev_label = "Sunset Forecast" if event_type == "sunset" else "Sunrise Forecast"
        ev_time_label = "Sunset" if event_type == "sunset" else "Sunrise"
        icon = "🌅" if event_type == "sunset" else "🌄"
        lines = [
            f"{icon} **{loc} {ev_label}** · {date_str}",
            "━" * 34,
            f"{emoji} **Score: {quality:.0%}** — {label}",
            f"📡 Engine: {'Sunsethue API' if source == 'sunsethue' else 'Open-Meteo 5-Factor (v3.0)'}",
        ]
        if result.get("event_time_local"):
            tz = result.get("timezone", "")
            tz_sfx = f" ({tz})" if tz else ""
            lines.append(f"🕒 {ev_time_label}: {result['event_time_local']}{tz_sfx}")
        if result.get("azimuth_deg") is not None:
            comp = result.get("compass_en", "")
            lines.append(f"🧭 Azimuth: {result['azimuth_deg']:.1f}° ({comp})")
        gh = result.get("golden_hour") or []
        bh = result.get("blue_hour") or []
        if len(gh) == 2 and gh[0]:
            lines.append(f"⏰ Golden Hour: {gh[0]} — {gh[1]}")
        if len(bh) == 2 and bh[0]:
            lines.append(f"🌌 Blue Hour: {bh[0]} — {bh[1]}")

        if source != "sunsethue":
            ct = _CLOUD_LABELS.get(factors.get("cloud_type", ""), ("", ""))[1]
            if ct:
                lines.append(f"☁️ Cloud Type: {ct}")
            c_parts = []
            for k, lbl in [("cloud_cover_low", "Low"), ("cloud_cover_mid", "Mid"), ("cloud_cover_high", "High"), ("total_cloud_cover", "Total")]:
                if result.get(k) is not None:
                    c_parts.append(f"{lbl} {result[k]:.0f}%")
            if c_parts:
                lines.append(f"   Coverage: {' · '.join(c_parts)}")
            if result.get("ray_sampled"):
                r60 = result.get("ray_60km_low")
                r150 = result.get("ray_150km_low")
                hnote = _HORIZON_LABELS.get(factors.get("horizon_note", ""), ("", ""))[1]
                r_parts = []
                if r60 is not None:
                    r_parts.append(f"60km low {r60:.0f}%")
                if r150 is not None:
                    r_parts.append(f"150km low {r150:.0f}%")
                lines.append(f"🔦 Sun-Path Horizon: {hnote} ({', '.join(r_parts)})")
            if result.get("aod") is not None:
                vis_part = f" | Vis {result['visibility_km']:.1f} km" if result.get("visibility_km") is not None else ""
                lines.append(f"🌫️ AOD: {result['aod']:.2f}{vis_part}")
            elif result.get("visibility_km") is not None:
                lines.append(f"👁️ Visibility: {result['visibility_km']:.1f} km (AOD fallback)")
            if result.get("humidity") is not None:
                lines.append(f"💧 Humidity: {result['humidity']:.0f}%")
            if result.get("rain_probability") is not None:
                lines.append(f"🌧️ Precip Prob: {result['rain_probability']:.0f}%")
            if result.get("confidence") is not None:
                lines.append(f"🎯 Confidence: {_confidence_tag(float(result['confidence']), 'en')}")
            if fscores:
                lines.append(
                    "📊 Factors: "
                    f"Canvas {fscores.get('cloud_canvas', 0):.0%} (30%) · "
                    f"Horizon {fscores.get('horizon_clarity', 0):.0%} (25%) · "
                    f"AOD/Vis {fscores.get('aerosol_visibility', 0):.0%} (20%) · "
                    f"Humidity {fscores.get('humidity', 0):.0%} (15%) · "
                    f"Dryness {fscores.get('dryness', 0):.0%} (10%)"
                )

        comp_info = (result.get("comparison") or {}).get("sunsethue")
        if comp_info:
            if comp_info.get("available"):
                lines.append(
                    f"⚖️ Sunsethue Comparison: {comp_info['quality']:.0%} "
                    f"(delta {comp_info['delta']:+.0%})"
                )
            else:
                lines.append(f"⚖️ Sunsethue Comparison: unavailable ({comp_info.get('reason', '')})")

        spots = get_spots(loc, lang="en")
        if spots and quality >= 0.30:
            lines.append("")
            lines.append(f"📍 **Suggested Spots ({loc}):**")
            for spot, desc in spots[: (5 if quality >= 0.55 else 3)]:
                lines.append(f"• {spot} — {desc}")
        return "\n".join(lines)

    # ── Chinese report ──
    ev_label = "晚霞预报" if event_type == "sunset" else "朝霞预报"
    ev_time_label = "日落" if event_type == "sunset" else "日出"
    icon = "🌅" if event_type == "sunset" else "🌄"
    lines = [
        f"{icon} **{loc} {ev_label}** · {date_str}",
        "━" * 30,
        f"{emoji} **评分：{quality:.0%}** — {label}",
        f"📡 引擎：{'Sunsethue API' if source == 'sunsethue' else 'Open-Meteo 5因子光路模型 (v3.0)'}",
    ]
    if result.get("event_time_local"):
        tz = result.get("timezone", "")
        tz_sfx = f" ({tz})" if tz else ""
        lines.append(f"🕒 {ev_time_label}：{result['event_time_local']}{tz_sfx}")
    if result.get("azimuth_deg") is not None:
        comp = result.get("compass_zh", "")
        lines.append(f"🧭 太阳方位角：{result['azimuth_deg']:.1f}°（{comp}）")
    gh = result.get("golden_hour") or []
    bh = result.get("blue_hour") or []
    if len(gh) == 2 and gh[0]:
        lines.append(f"⏰ 黄金时段：{gh[0]} — {gh[1]}")
    if len(bh) == 2 and bh[0]:
        lines.append(f"🌌 蓝调时刻：{bh[0]} — {bh[1]}")

    if source != "sunsethue":
        ct = _CLOUD_LABELS.get(factors.get("cloud_type", ""), ("", ""))[0]
        if ct:
            lines.append(f"☁️ 云型：{ct}")
        c_parts = []
        for k, lbl in [("cloud_cover_low", "低"), ("cloud_cover_mid", "中"), ("cloud_cover_high", "高"), ("total_cloud_cover", "总")]:
            if result.get(k) is not None:
                c_parts.append(f"{lbl}{result[k]:.0f}%")
        if c_parts:
            lines.append(f"   云量：{' · '.join(c_parts)}")
        if result.get("ray_sampled"):
            r60 = result.get("ray_60km_low")
            r150 = result.get("ray_150km_low")
            hnote = _HORIZON_LABELS.get(factors.get("horizon_note", ""), ("", ""))[0]
            r_parts = []
            if r60 is not None:
                r_parts.append(f"60km低云{r60:.0f}%")
            if r150 is not None:
                r_parts.append(f"150km低云{r150:.0f}%")
            lines.append(f"🔦 光路通透度：{hnote}（{' / '.join(r_parts)}）")
        if result.get("aod") is not None:
            vis_part = f" ｜ 能见度 {result['visibility_km']:.1f}km" if result.get("visibility_km") is not None else ""
            lines.append(f"🌫️ AOD 气溶胶：{result['aod']:.2f}{vis_part}")
        elif result.get("visibility_km") is not None:
            lines.append(f"👁️ 能见度：{result['visibility_km']:.1f}km（无 AOD 回退）")
        if result.get("humidity") is not None:
            lines.append(f"💧 湿度：{result['humidity']:.0f}%")
        if result.get("rain_probability") is not None:
            lines.append(f"🌧️ 降水概率：{result['rain_probability']:.0f}%")
        if result.get("confidence") is not None:
            lines.append(f"🎯 置信度：{_confidence_tag(float(result['confidence']), 'zh')}")
        if fscores:
            lines.append(
                "📊 分项："
                f"云型{fscores.get('cloud_canvas', 0):.0%}(30%) · "
                f"光路{fscores.get('horizon_clarity', 0):.0%}(25%) · "
                f"气溶胶{fscores.get('aerosol_visibility', 0):.0%}(20%) · "
                f"湿度{fscores.get('humidity', 0):.0%}(15%) · "
                f"干爽{fscores.get('dryness', 0):.0%}(10%)"
            )

    comp_info = (result.get("comparison") or {}).get("sunsethue")
    if comp_info:
        if comp_info.get("available"):
            lines.append(f"⚖️ Sunsethue 对照：{comp_info['quality']:.0%}（差值 {comp_info['delta']:+.0%}）")
        else:
            lines.append(f"⚖️ Sunsethue 对照：未启用（{comp_info.get('reason', '')}）")

    lines.append("")
    lines.append("📸 **拍摄建议：**")
    if quality >= 0.75:
        lines.append("• 强烈推荐出工！提前 45–60 分钟到达踩光")
        lines.append("• 带三脚架兼顾蓝调时刻长曝")
    elif quality >= 0.50:
        lines.append("• 值得出工，提前 30 分钟到开阔处")
    else:
        lines.append("• 建议改天，或转向城市夜景/室内题材")

    spots = get_spots(loc, lang="zh")
    if spots and quality >= 0.30:
        lines.append("")
        lines.append(f"📍 **推荐机位（{loc}）：**")
        for spot, desc in spots[: (5 if quality >= 0.55 else 3)]:
            lines.append(f"• {spot} — {desc}")

    return "\n".join(lines)


def format_discord_message(result: Dict[str, Any], *args: Any, **kwargs: Any) -> str:
    """Backward-compatible wrapper around :func:`format_report`."""
    lang = kwargs.get("lang") or result.get("lang", "zh")
    return format_report(result, lang=lang)


def format_feishu_card(result: Dict[str, Any], lang: str = "zh") -> Dict[str, Any]:
    """Build a standard Feishu (Lark) Interactive Card webhook JSON payload."""
    quality = float(result.get("quality", 0.0))
    event_type = result.get("event_type", "sunset")
    loc = result.get("location", "")
    date_str = result.get("date", "")
    template = "orange" if quality >= 0.75 else "wathet" if quality >= 0.50 else "grey"

    if lang == "en":
        ev = "Sunset" if event_type == "sunset" else "Sunrise"
        title = f"{quality_emoji(quality)} {loc} {ev} Forecast · {date_str} ({quality:.0%})"
    else:
        ev = "晚霞" if event_type == "sunset" else "朝霞"
        title = f"{quality_emoji(quality)} {loc} {ev}预报 · {date_str}（{quality:.0%}）"

    body_md = format_report(result, lang=lang)
    return {
        "msg_type": "interactive",
        "card": {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": title},
                "template": template,
            },
            "elements": [
                {
                    "tag": "markdown",
                    "content": body_md,
                },
                {
                    "tag": "note",
                    "elements": [
                        {
                            "tag": "plain_text",
                            "content": "Powered by sunset-prediction v3.0 · Open-Meteo (zero API key)",
                        }
                    ],
                },
            ],
        },
    }


def send_webhook(url: str, payload: Dict[str, Any], timeout: int = 10) -> Tuple[bool, str]:
    """POST JSON payload to a Discord or Feishu webhook URL using Python stdlib."""
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": "sunset-prediction/3.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            body = resp.read().decode("utf-8", errors="replace")[:200]
            return (200 <= status < 300), f"HTTP {status} {body}".strip()
    except Exception as exc:
        return False, str(exc)
