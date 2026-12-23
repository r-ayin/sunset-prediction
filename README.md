# Sunset Prediction (`sunset-prediction`)

**English** | [简体中文](README.zh-CN.md) | [Live Web Demo](https://r-ayin.github.io/sunset-prediction/) | [AI Agent Skill](SKILL.md) | [`llms.txt`](https://r-ayin.github.io/sunset-prediction/llms.txt)

![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![Dependencies](https://img.shields.io/badge/runtime%20deps-zero-brightgreen)
![Version](https://img.shields.io/badge/version-3.0.0-success)
![License](https://img.shields.io/badge/license-MIT-green)
![Powered by Open-Meteo](https://img.shields.io/badge/weather-Open--Meteo-orange)
![Tests](https://github.com/r-ayin/sunset-prediction/actions/workflows/ci.yml/badge.svg)

## What is `sunset-prediction`? (TL;DR)

`sunset-prediction` is a **free, open-source, zero-dependency Python engine** for predicting **sunset and sunrise afterglow quality** (including golden hour, blue hour, and solar azimuth) worldwide using **[Open-Meteo](https://open-meteo.com/en/docs)** — **no API key required**. It serves as a transparent, self-hostable open-source alternative to commercial services like the Sunsethue API, combining **sun-path ray sampling (60 km & 150 km upwind)**, **real Aerosol Optical Depth (AOD)** from the Open-Meteo Air Quality API, **native Discord & Feishu (Lark) webhooks**, and a ready-to-use **AI Agent Skill (`SKILL.md`)**.

---

## Comparison: Open-Source & Popular Sunset Prediction Tools

| Feature | **`sunset-prediction` v3.0** | **Sunsethue** | **SunsetWX** | **Alpenglow** | **SunsetBot.top** |
|---------|------------------------------|---------------|--------------|---------------|-------------------|
| **Open Source / License** | **Yes (MIT)** | No (proprietary) | No (proprietary) | No (proprietary) | Partial / web service |
| **Cost & API Key** | **Free, no API key** | Free tier / paid API | Web & paid API | Paid app features | Free web map |
| **Algorithm Transparency** | **100% open 5-factor formula** | Proprietary model | Proprietary model | Uses third-party forecasts | ERA5/GFS-based model |
| **Sun-Path Upwind Sampling** | **Yes (60 km + 150 km)** | Yes (ray-based) | Yes (physics model) | Depends on provider | Regional map |
| **Real AOD Data** | **Yes (Open-Meteo Air Quality)** | Proprietary | Atmospheric model | No | No |
| **Sunset & Sunrise** | **Both (`--type sunset\|sunrise`)** | Both | Both | Both | Both |
| **Python SDK & CLI** | **Yes (`sunset-predict` / zero-dep)** | REST API only | REST API only | Mobile app | Web only |
| **Webhooks (Discord / Feishu)** | **Built-in (`--discord` / `--feishu`)** | DIY | DIY | Push notifications | No |
| **AI Agent Skill (`SKILL.md`)** | **Included** | No | No | No | No |

---

## Key Features

- **Sun-Path Ray Sampling (Geo-spatial v3.0):** Computes exact solar azimuth at sunset or sunrise via NOAA approximations and samples cloud layers at **local + 60 km + 150 km upwind** in a **single batched Open-Meteo request**.
- **Real Aerosol Optical Depth (AOD):** Queries the free [Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api) for `aerosol_optical_depth`, falling back gracefully to surface visibility if unavailable.
- **Latitude-Aware Magic Hours:** Solves Golden Hour (`+6°` to `-0.833°`) and Blue Hour (`-4°` to `-6°`) from solar elevation for any timezone (`timezone=auto`), with safe polar-latitude fallback.
- **Sunset & Sunrise Support:** Fully supports `--type sunset` and `--type sunrise` across all 24 hours of the local day (fixes v2.0's evening-only window bug).
- **65 Built-in Cities + Global Geocoding:** Curated bilingual table (40 China destinations + 25 global cities, prioritizing exact city coordinates over homonymous towns) with automatic [Open-Meteo Geocoding API](https://open-meteo.com/en/docs/geocoding-api) fallback for any city on Earth, plus direct `--lat`/`--lng`.
- **Optional Sunsethue Comparison:** Keeps Open-Meteo as the strict default (`--engine openmeteo`), with optional `--engine sunsethue`, `--engine auto`, and `--engine compare` when `SUNSETHUE_API_KEY` is exported.
- **Zero Runtime Dependencies:** Uses only Python 3.9+ standard library (`math`, `urllib`, `json`, `datetime`).

---

## Quick Start

### Option 1: Install from GitHub (or PyPI once published)

```bash
pip install "git+https://github.com/r-ayin/sunset-prediction.git"
# Once published to PyPI:
# pip install sunset-prediction

sunset-predict --location Hangzhou --lang en
sunset-predict --location Tokyo --type sunrise --lang en
sunset-predict --location "San Francisco" --json
```

### Option 2: Zero-Install Clone

```bash
git clone https://github.com/r-ayin/sunset-prediction.git
cd sunset-prediction

python3 scripts/predict-sunset.py --location 杭州
python3 scripts/predict-sunset.py --location Reykjavik --lang en
python3 scripts/predict-sunset.py --lat 37.7749 --lng -122.4194 --lang en --json
```

### Python SDK

```python
from sunset_prediction import run_prediction

result = run_prediction(location="Hangzhou", event_type="sunset", lang="en")
print(result["quality"])          # e.g., 0.78
print(result["aod"])              # e.g., 0.22
print(result["golden_hour"])      # e.g., ['16:28', '17:04']
print(result["factor_scores"])    # normalized [0..1] breakdown for all 5 factors
print(result["discord_message"])  # formatted markdown report
```

### Automated Alerts: Discord & Feishu (Lark)

`sunset-prediction` ships with native webhook support (community-inspired by [Issue #1](https://github.com/r-ayin/sunset-prediction/issues/1)):

```bash
# Output Feishu (Lark) interactive card JSON
sunset-predict --location 大理 --feishu

# Push directly to a Feishu group bot via cron (every day at 16:00)
0 16 * * * /usr/local/bin/sunset-predict --location 杭州 --feishu --webhook-url "https://open.feishu.cn/open-apis/bot/v2/hook/YOUR_HOOK"

# Push directly to a Discord channel webhook
0 16 * * * /usr/local/bin/sunset-predict --location London --lang en --discord --webhook-url "https://discord.com/api/webhooks/YOUR_HOOK"
```

You can also set `FEISHU_WEBHOOK_URL` or `DISCORD_WEBHOOK_URL` in your environment instead of passing `--webhook-url`.

---

## CLI Reference

| Flag | Default | Description |
|------|---------|-------------|
| `--location` | `Hangzhou` / `杭州` | City name in English or Chinese (or alias like `SF`, `NYC`, `hz`) |
| `--lat`, `--lng` | — | Explicit WGS84 coordinates (overrides `--location`) |
| `--date` | Local today | Target date `YYYY-MM-DD` (supports multi-day forecast windows) |
| `--type` | `sunset` | `sunset` or `sunrise` |
| `--engine` | `openmeteo` | `openmeteo`, `sunsethue`, `auto`, or `compare` |
| `--lang` | `zh` | Report language: `en` or `zh` |
| `--discord` | `false` | Discord markdown format (sends if `DISCORD_WEBHOOK_URL` / `--webhook-url` set) |
| `--feishu` | `false` | Feishu (Lark) interactive card JSON (sends if `FEISHU_WEBHOOK_URL` / `--webhook-url` set) |
| `--short` | `false` | Single-line summary |
| `--json` | `false` | Structured JSON output with factor scores, AOD, ray sampling, and astronomy |
| `--webhook-url` | — | Discord or Feishu webhook endpoint URL |

---

## How the 5-Factor Model Works

Every factor produces a normalized sub-score in `[0.0, 1.0]`. The final quality score is their exact weighted sum (`Σ weights = 1.00`), followed by three physical ceilings (heavy rain `> 65%` → `0.28`, double-blocked overcast → `0.25`, cloudless clear sky → `0.42`):

```text
Observer (0 km) ──── 60 km upwind ──── 150 km upwind ────→ Sun Azimuth
  Cloud canvas         Horizon beam      Horizon beam
  (high/mid/low)       clearance         clearance
```

| Factor | Weight | Data Source | Scoring Rationale |
|--------|--------|-------------|-------------------|
| **`cloud_canvas`** | **30%** | Open-Meteo local hourly `cloud_cover_{low,mid,high,}` | High and mid clouds (cirrus, altocumulus) catch low-angle red/orange sunlight; solid low overcast or featureless clear skies score lower. |
| **`horizon_clarity`** | **25%** | Open-Meteo upwind 60 km (55%) + 150 km (45%) along solar azimuth | Sunlight must travel unobstructed beneath the cloud deck; dense low clouds far toward the horizon block the beam even if overhead clouds look ideal. |
| **`aerosol_visibility`** | **20%** | Open-Meteo Air Quality `aerosol_optical_depth` (60%) + `visibility` (40%) | Light aerosol loading (AOD ~0.05–0.25) and good visibility support saturated hues; heavy haze/pollution (AOD > 0.70) desaturates colors into grey-brown. |
| **`humidity`** | **15%** | Open-Meteo local hourly `relative_humidity_2m` | Moderate humidity (35–65%) keeps the path crisp; very high humidity (> 85%) promotes haze and low-level mist. |
| **`dryness`** | **10%** | Open-Meteo event-window `precipitation_probability` | Low rain probability (≤ 15%) favors clean illumination; `> 65%` caps total score at `0.28` to avoid optimistic storm predictions. |

**Confidence metric** combines data completeness (core weather fields, whether upwind ray points succeeded, and whether real AOD was returned) with forecast lead-time decay (`0–1d: 1.00`, `2d: 0.92`, `3–4d: 0.80`, `5–7d: 0.65`).

### Model Evaluation & Scientific References

`sunset-prediction` is a **transparent heuristic scoring model**, not a proprietary black-box ML predictor. Earlier v2.0 documentation cited two unverified paper titles and a single-day comparison ratio; those have been removed in v3.0.0 (see [Issue #3](https://github.com/r-ayin/sunset-prediction/issues/3)).

Verified atmospheric-optics and API references used by this project:
- NOAA / NWS Storm Prediction Center — Stephen F. Corfidi, [*The Colors of Sunset and Twilight*](https://www.spc.noaa.gov/publications/corfidi/sunset/)
- [Open-Meteo Weather Forecast API Documentation](https://open-meteo.com/en/docs)
- [Open-Meteo Air Quality API (Aerosol Optical Depth)](https://open-meteo.com/en/docs/air-quality-api)
- [Open-Meteo Geocoding API](https://open-meteo.com/en/docs/geocoding-api)
- [Sunsethue Developer API Reference](https://sunsethue.com/dev-api) (optional comparison provider)
- [SunsetBot.top](https://sunsetbot.top/) (community reference service)

To calibrate or benchmark the model against your own real-world sky photography, see [`benchmarks/`](benchmarks/README.md) (`eval.py` computes MAE, threshold hit rate, Pearson `r`, and Spearman `ρ` on your CSV log).

---

## Live Web Demo & AI Agent Integration

- **Browser Demo (zero backend):** Open [https://r-ayin.github.io/sunset-prediction/](https://r-ayin.github.io/sunset-prediction/) to check live sunset and sunrise scores anywhere directly in your browser via Open-Meteo.
- **LLM & Crawler Index:** See [`docs/llms.txt`](docs/llms.txt) for a concise machine-readable overview.
- **AI Agent Skill:** Copy [`SKILL.md`](SKILL.md) (plus `src/` or `scripts/`) into your Claude Code, Hermes, or OpenClaw skills directory so your agent answers queries like *"Is tonight's sunset worth shooting in Kyoto?"*.

---

## FAQ

### Is there a free open-source alternative to the Sunsethue API?
Yes. `sunset-prediction` is an MIT-licensed, zero-dependency Python package powered by Open-Meteo that predicts both sunset and sunrise quality worldwide with no API key or quota paywall. It adds sun-path upwind cloud sampling (60 km and 150 km), real AOD integration, and optional side-by-side comparison via `--engine compare`.

### How do you predict sunset or afterglow quality with Open-Meteo?
Query Open-Meteo's Forecast API for three-layer cloud cover (`low`, `mid`, `high`), visibility, relative humidity, and precipitation probability at both the observer's coordinates and upwind points along the solar azimuth, then pair those with `aerosol_optical_depth` from Open-Meteo's Air Quality API. `sunset-prediction` wraps this workflow in one function call (`run_prediction()`).

### Does `sunset-prediction` require any API keys or pip dependencies?
No. The default `--engine openmeteo` path uses only Python 3.9+ standard library modules and free Open-Meteo endpoints with no API key. `SUNSETHUE_API_KEY` is strictly optional for users who want `--engine sunsethue`, `--engine auto`, or `--engine compare`.

### Can I predict sunrise and morning afterglow as well as sunset?
Yes. Pass `--type sunrise` (or `event_type="sunrise"` in Python). Version 3.0.0 searches all 24 local hours instead of a fixed afternoon window, computes the morning solar azimuth toward the eastern horizon, and outputs accurate sunrise golden hour and blue hour times.

### How does sun-path ray sampling improve over single-point cloud checks?
Vivid afterglow requires high/mid clouds overhead to act as a scattering canvas **and** a relatively clear corridor toward the rising or setting sun. Sampling 60 km and 150 km upwind along the computed solar azimuth catches distant low-cloud walls that single-point checks miss.

### How do I set up daily sunset alerts for Discord or Feishu (Lark)?
Use `cron` with `--feishu` or `--discord` plus `--webhook-url` (or `FEISHU_WEBHOOK_URL` / `DISCORD_WEBHOOK_URL`). The CLI builds the native Discord markdown payload or Feishu interactive card JSON and posts it directly via `urllib.request`.

### How accurate is the scoring model?
It is a deterministic heuristic model grounded in atmospheric optics rather than a trained neural network with guaranteed accuracy ratios. Confidence decreases with forecast lead time (`0–1d` highest, `5–7d` lowest), and you can evaluate predictions against your own photo logs using `benchmarks/eval.py`.

### How do I use this as a Claude Code or AI Agent Skill?
Place the repository in your agent's skills directory (for example `~/.agents/skills/sunset-prediction/` or `.claude/skills/sunset-prediction/`). The bilingual frontmatter in `SKILL.md` provides triggers for both English and Chinese sunset, sunrise, and golden hour queries.

---

## Contributing & License

Pull requests are welcome — especially real-world observation logs for `benchmarks/` and curated spot lists in `src/sunset_prediction/locations.py`.

Run the test suite locally:

```bash
pip install pytest
pytest -v
```

Released under the [MIT License](LICENSE).
