#!/usr/bin/env python3
"""Backward-compatible entrypoint wrapper for ``sunset-prediction`` v3.0.0.

Allows running ``python3 scripts/predict-sunset.py ...`` with zero installation.
"""

from __future__ import annotations

import pathlib
import sys

_SRC_DIR = str(pathlib.Path(__file__).resolve().parent.parent / "src")
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from sunset_prediction import (  # noqa: E402,F401
    MODEL_WEIGHTS,
    compute_sunset_quality,
    format_discord_message,
    format_feishu_card,
    format_report,
    resolve_location,
    run_prediction,
)
from sunset_prediction.cli import main  # noqa: E402


if __name__ == "__main__":
    main()
