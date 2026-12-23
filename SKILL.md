---
name: sunset-prediction
description: Free open-source sunset & sunrise afterglow quality prediction engine powered by Open-Meteo (zero API key, zero runtime dependencies — open-source alternative to Sunsethue API). Computes 5-factor quality score with 60 km / 150 km upwind sun-path ray sampling, real AOD, latitude-aware golden/blue hour, solar azimuth, and Discord / Feishu (Lark) webhook cards. 免费开源晚霞/朝霞/火烧云预测技能（太阳光路采样 + 真实AOD + 零依赖 + 飞书/Discord推送）。
version: 3.0.0
tags:
  - sunset
  - sunrise
  - sunset-prediction
  - golden-hour
  - blue-hour
  - afterglow
  - sunsethue-alternative
  - open-meteo
  - photography
  - weather
  - feishu
  - discord
triggers:
  - sunset prediction
  - sunrise prediction
  - sunset forecast
  - golden hour forecast
  - blue hour
  - sunsethue alternative
  - is tonight's sunset worth shooting
  - fire cloud forecast
  - afterglow forecast
  - 今晚晚霞怎么样
  - 明天晚霞
  - 朝霞预测
  - 今天适合拍照吗
  - 晚霞预测
  - 黄金时段
  - 蓝调时刻
  - 日落摄影
  - 火烧云
---

# Sunset Prediction Skill (v3.0.0)

Transparent, zero-dependency Python engine using free [Open-Meteo](https://open-meteo.com/en/docs) APIs (no API key required) to forecast **sunset and sunrise** afterglow quality worldwide.

## Capabilities

- **5-Factor Normalized Model (`Σ = 1.00`)**:
  - `cloud_canvas` (30%): local high/mid/low cloud layers
  - `horizon_clarity` (25%): upwind 60 km (55%) & 150 km (45%) sun-path cloud clearance along exact solar azimuth
  - `aerosol_visibility` (20%): real `aerosol_optical_depth` (Open-Meteo Air Quality API) + visibility fallback
  - `humidity` (15%): relative humidity (35–65% optimal)
  - `dryness` (10%): event-window precipitation probability (physical caps: rain `> 65%` → `0.28`, double-blocked overcast → `0.25`, cloudless clear sky → `0.42`)
- **Astronomy**: NOAA-based solar azimuth, latitude-aware golden hour (`+6°` to `-0.833°`) and blue hour (`-4°` to `-6°`), safe polar fallback, global `timezone=auto`.
- **Both Events**: `--type sunset` and `--type sunrise` across all 24 hours.
- **Locations**: 65 curated bilingual cities (40 China + 25 global) + Open-Meteo Geocoding fallback + explicit `--lat`/`--lng`.
- **Optional Comparison**: `--engine compare` compares Open-Meteo against Sunsethue when `SUNSETHUE_API_KEY` is set.
- **Webhooks**: Built-in `--discord` and `--feishu` (Feishu/Lark interactive card JSON) with `--webhook-url`.

## Usage Commands

```bash
# Installed CLI (after pip install)
sunset-predict --location Hangzhou --lang en
sunset-predict --location 杭州 --type sunrise
sunset-predict --location 大理 --feishu
sunset-predict --location "San Francisco" --json

# Zero-install wrapper script (runs from repo root)
python3 scripts/predict-sunset.py --location Tokyo --type sunset --lang en
python3 scripts/predict-sunset.py --lat 30.2741 --lng 120.1551 --date 2026-12-24 --json
```

## Python Integration

```python
from sunset_prediction import run_prediction

result = run_prediction(location="Hangzhou", event_type="sunset", lang="en")
# Keys: quality, confidence, source, event_time_local, timezone,
#       azimuth_deg, golden_hour, blue_hour, aod, ray_sampled,
#       ray_60km_low, ray_150km_low, factor_scores, short_summary, discord_message
```

## References

- NOAA / NWS — Stephen F. Corfidi, [*The Colors of Sunset and Twilight*](https://www.spc.noaa.gov/publications/corfidi/sunset/)
- [Open-Meteo Weather Forecast API](https://open-meteo.com/en/docs)
- [Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api)
- [Open-Meteo Geocoding API](https://open-meteo.com/en/docs/geocoding-api)
- [Sunsethue Developer API](https://sunsethue.com/dev-api)

*Note: This is a transparent heuristic model grounded in atmospheric optics. See `benchmarks/` to validate against real-world sky photography logs.*
