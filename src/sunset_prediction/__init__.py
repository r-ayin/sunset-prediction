"""sunset-prediction: zero-dependency sunset & sunrise quality prediction engine."""

from .model import MODEL_WEIGHTS, compute_sunset_quality, run_prediction
from .locations import CITY_DATABASE, CITY_SPOTS, HANGZHOU_SPOTS, resolve_location
from .astronomy import (
    azimuth_to_compass,
    compute_magic_hours,
    destination_point,
    solar_position_at_event,
)
from .formatters import (
    format_discord_message,
    format_feishu_card,
    format_report,
    send_webhook,
)

__version__ = "3.0.0"

__all__ = [
    "__version__",
    "MODEL_WEIGHTS",
    "CITY_DATABASE",
    "CITY_SPOTS",
    "HANGZHOU_SPOTS",
    "resolve_location",
    "solar_position_at_event",
    "destination_point",
    "azimuth_to_compass",
    "compute_magic_hours",
    "compute_sunset_quality",
    "run_prediction",
    "format_report",
    "format_discord_message",
    "format_feishu_card",
    "send_webhook",
]
