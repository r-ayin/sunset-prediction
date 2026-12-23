# Benchmarks & Real-World Calibration

`sunset-prediction` v3.0.0 intentionally removes unverified benchmark multipliers from the README and provides this open schema and evaluation script so anyone can validate model predictions against real sky observations (see [Issue #3](https://github.com/r-ayin/sunset-prediction/issues/3)).

> **Important:** The rows in `sample_observations.csv` are **synthetic format-validation examples only** (`notes=EXAMPLE_TEMPLATE_NOT_A_REAL_BENCHMARK`). They are **not** claimed accuracy results.

## CSV Schema

| Column | Type | Description |
|--------|------|-------------|
| `date` | `YYYY-MM-DD` | Observation date |
| `location` | string | City or spot name |
| `event_type` | `sunset` / `sunrise` | Event observed |
| `predicted_score` | float `[0..1]` | `sunset-prediction` output score |
| `sunsethue_score` | float `[0..1]` or empty | Optional Sunsethue score for side-by-side comparison |
| `observed_score` | float `[0..1]` | Photographer's actual rating (`0.0`=flat/overcast, `0.5`=moderate, `0.8+`=vivid fire clouds) |
| `notes` | string | Optional weather/photo notes or URL |

## Run Evaluation

```bash
python3 benchmarks/eval.py benchmarks/sample_observations.csv
```

Outputs:
- Sample count `n`
- Mean Absolute Error (MAE)
- Root Mean Square Error (RMSE)
- Threshold hit rate (`score >= 0.60` vs `observed >= 0.60`)
- Pearson correlation `r`
- Spearman rank correlation `ρ`
- Optional side-by-side comparison on rows containing `sunsethue_score`

Contributions of real 20–50 day observation CSVs via Pull Request are warmly welcome!
