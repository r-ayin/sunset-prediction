"""Built-in bilingual city database, photography spots, and Open-Meteo geocoding."""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from typing import Dict, List, Optional, Tuple

_CJK_RE = re.compile(r"[\u4e00-\u9fff]")

# Curated city database takes priority over remote geocoding to prevent
# ambiguous town matches (for example Open-Meteo zh queries for 大理/丽江/东京).
CITY_DATABASE: List[Dict[str, object]] = [
    # ── China (40 cities & photography destinations) ──
    {"zh": "杭州", "en": "Hangzhou", "aliases": ["hz"], "lat": 30.2741, "lng": 120.1551, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "北京", "en": "Beijing", "aliases": ["bj", "peking"], "lat": 39.9042, "lng": 116.4074, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "上海", "en": "Shanghai", "aliases": ["sh"], "lat": 31.2304, "lng": 121.4737, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "深圳", "en": "Shenzhen", "aliases": ["sz"], "lat": 22.5431, "lng": 114.0579, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "广州", "en": "Guangzhou", "aliases": ["gz", "canton"], "lat": 23.1291, "lng": 113.2644, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "成都", "en": "Chengdu", "aliases": ["cd"], "lat": 30.5728, "lng": 104.0668, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "南京", "en": "Nanjing", "aliases": ["nj"], "lat": 32.0603, "lng": 118.7969, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "苏州", "en": "Suzhou", "aliases": [], "lat": 31.2990, "lng": 120.5853, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "武汉", "en": "Wuhan", "aliases": [], "lat": 30.5928, "lng": 114.3055, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "长沙", "en": "Changsha", "aliases": [], "lat": 28.2282, "lng": 112.9388, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "重庆", "en": "Chongqing", "aliases": ["cq"], "lat": 29.4316, "lng": 106.9123, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "西安", "en": "Xi'an", "aliases": ["xian", "xi'an"], "lat": 34.3416, "lng": 108.9398, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "厦门", "en": "Xiamen", "aliases": [], "lat": 24.4798, "lng": 118.0894, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "青岛", "en": "Qingdao", "aliases": [], "lat": 36.0671, "lng": 120.3826, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "大连", "en": "Dalian", "aliases": [], "lat": 38.9140, "lng": 121.6147, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "昆明", "en": "Kunming", "aliases": [], "lat": 25.0389, "lng": 102.7183, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "拉萨", "en": "Lhasa", "aliases": [], "lat": 29.6500, "lng": 91.1000, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "丽江", "en": "Lijiang", "aliases": [], "lat": 26.8721, "lng": 100.2299, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "大理", "en": "Dali", "aliases": ["大理市", "dali city"], "lat": 25.6065, "lng": 100.2676, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "三亚", "en": "Sanya", "aliases": [], "lat": 18.2528, "lng": 109.5120, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "香港", "en": "Hong Kong", "aliases": ["hk", "hongkong"], "lat": 22.3193, "lng": 114.1694, "country": "HK", "tz": "Asia/Hong_Kong"},
    {"zh": "台北", "en": "Taipei", "aliases": ["臺北"], "lat": 25.0330, "lng": 121.5654, "country": "TW", "tz": "Asia/Taipei"},
    {"zh": "澳门", "en": "Macau", "aliases": ["macao", "澳門"], "lat": 22.1987, "lng": 113.5439, "country": "MO", "tz": "Asia/Macau"},
    {"zh": "乌鲁木齐", "en": "Urumqi", "aliases": ["ürümqi"], "lat": 43.8256, "lng": 87.6168, "country": "CN", "tz": "Asia/Urumqi"},
    {"zh": "哈尔滨", "en": "Harbin", "aliases": [], "lat": 45.8038, "lng": 126.5350, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "桂林", "en": "Guilin", "aliases": [], "lat": 25.2740, "lng": 110.2993, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "黄山", "en": "Huangshan", "aliases": ["mount huangshan"], "lat": 30.1319, "lng": 118.1707, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "香格里拉", "en": "Shangri-La", "aliases": ["shangrila"], "lat": 27.8268, "lng": 99.7070, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "稻城", "en": "Daocheng", "aliases": ["稻城亚丁", "yading"], "lat": 29.0375, "lng": 100.2981, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "敦煌", "en": "Dunhuang", "aliases": [], "lat": 40.1421, "lng": 94.6619, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "西宁", "en": "Xining", "aliases": [], "lat": 36.6171, "lng": 101.7782, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "青海湖", "en": "Qinghai Lake", "aliases": [], "lat": 36.8900, "lng": 100.2000, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "沈阳", "en": "Shenyang", "aliases": [], "lat": 41.8057, "lng": 123.4315, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "天津", "en": "Tianjin", "aliases": [], "lat": 39.3434, "lng": 117.3616, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "郑州", "en": "Zhengzhou", "aliases": [], "lat": 34.7466, "lng": 113.6253, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "合肥", "en": "Hefei", "aliases": [], "lat": 31.8206, "lng": 117.2272, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "福州", "en": "Fuzhou", "aliases": [], "lat": 26.0745, "lng": 119.2965, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "海口", "en": "Haikou", "aliases": [], "lat": 20.0440, "lng": 110.1999, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "宁波", "en": "Ningbo", "aliases": [], "lat": 29.8683, "lng": 121.5440, "country": "CN", "tz": "Asia/Shanghai"},
    {"zh": "珠海", "en": "Zhuhai", "aliases": [], "lat": 22.2710, "lng": 113.5767, "country": "CN", "tz": "Asia/Shanghai"},
    # ── Global (25 cities) ──
    {"zh": "东京", "en": "Tokyo", "aliases": ["東京"], "lat": 35.6762, "lng": 139.6503, "country": "JP", "tz": "Asia/Tokyo"},
    {"zh": "京都", "en": "Kyoto", "aliases": [], "lat": 35.0116, "lng": 135.7681, "country": "JP", "tz": "Asia/Tokyo"},
    {"zh": "大阪", "en": "Osaka", "aliases": [], "lat": 34.6937, "lng": 135.5023, "country": "JP", "tz": "Asia/Tokyo"},
    {"zh": "首尔", "en": "Seoul", "aliases": [], "lat": 37.5665, "lng": 126.9780, "country": "KR", "tz": "Asia/Seoul"},
    {"zh": "曼谷", "en": "Bangkok", "aliases": [], "lat": 13.7563, "lng": 100.5018, "country": "TH", "tz": "Asia/Bangkok"},
    {"zh": "清迈", "en": "Chiang Mai", "aliases": [], "lat": 18.7883, "lng": 98.9853, "country": "TH", "tz": "Asia/Bangkok"},
    {"zh": "新加坡", "en": "Singapore", "aliases": ["sg"], "lat": 1.3521, "lng": 103.8198, "country": "SG", "tz": "Asia/Singapore"},
    {"zh": "巴厘岛", "en": "Bali", "aliases": ["denpasar"], "lat": -8.6705, "lng": 115.2126, "country": "ID", "tz": "Asia/Makassar"},
    {"zh": "迪拜", "en": "Dubai", "aliases": [], "lat": 25.2048, "lng": 55.2708, "country": "AE", "tz": "Asia/Dubai"},
    {"zh": "开罗", "en": "Cairo", "aliases": [], "lat": 30.0444, "lng": 31.2357, "country": "EG", "tz": "Africa/Cairo"},
    {"zh": "纽约", "en": "New York", "aliases": ["nyc", "new york city"], "lat": 40.7128, "lng": -74.0060, "country": "US", "tz": "America/New_York"},
    {"zh": "旧金山", "en": "San Francisco", "aliases": ["sf", "san francisco"], "lat": 37.7749, "lng": -122.4194, "country": "US", "tz": "America/Los_Angeles"},
    {"zh": "洛杉矶", "en": "Los Angeles", "aliases": ["la"], "lat": 34.0522, "lng": -118.2437, "country": "US", "tz": "America/Los_Angeles"},
    {"zh": "西雅图", "en": "Seattle", "aliases": [], "lat": 47.6062, "lng": -122.3321, "country": "US", "tz": "America/Los_Angeles"},
    {"zh": "温哥华", "en": "Vancouver", "aliases": [], "lat": 49.2827, "lng": -123.1207, "country": "CA", "tz": "America/Vancouver"},
    {"zh": "多伦多", "en": "Toronto", "aliases": [], "lat": 43.6532, "lng": -79.3832, "country": "CA", "tz": "America/Toronto"},
    {"zh": "伦敦", "en": "London", "aliases": [], "lat": 51.5074, "lng": -0.1278, "country": "GB", "tz": "Europe/London"},
    {"zh": "巴黎", "en": "Paris", "aliases": [], "lat": 48.8566, "lng": 2.3522, "country": "FR", "tz": "Europe/Paris"},
    {"zh": "罗马", "en": "Rome", "aliases": ["roma"], "lat": 41.9028, "lng": 12.4964, "country": "IT", "tz": "Europe/Rome"},
    {"zh": "巴塞罗那", "en": "Barcelona", "aliases": [], "lat": 41.3874, "lng": 2.1686, "country": "ES", "tz": "Europe/Madrid"},
    {"zh": "苏黎世", "en": "Zurich", "aliases": ["zürich"], "lat": 47.3769, "lng": 8.5417, "country": "CH", "tz": "Europe/Zurich"},
    {"zh": "雷克雅未克", "en": "Reykjavik", "aliases": ["reykjavík"], "lat": 64.1466, "lng": -21.9426, "country": "IS", "tz": "Atlantic/Reykjavik"},
    {"zh": "悉尼", "en": "Sydney", "aliases": [], "lat": -33.8688, "lng": 151.2093, "country": "AU", "tz": "Australia/Sydney"},
    {"zh": "墨尔本", "en": "Melbourne", "aliases": [], "lat": -37.8136, "lng": 144.9631, "country": "AU", "tz": "Australia/Melbourne"},
    {"zh": "皇后镇", "en": "Queenstown", "aliases": [], "lat": -45.0312, "lng": 168.6626, "country": "NZ", "tz": "Pacific/Auckland"},
]

# Build fast lowercase alias index
_CITY_INDEX: Dict[str, Dict[str, object]] = {}
for _city in CITY_DATABASE:
    _CITY_INDEX[str(_city["zh"]).strip().lower()] = _city
    _CITY_INDEX[str(_city["en"]).strip().lower()] = _city
    for _alias in _city.get("aliases", []):
        _CITY_INDEX[str(_alias).strip().lower()] = _city

# Backward-compatible spot lists organized by canonical zh/en city names
HANGZHOU_SPOTS: List[Tuple[str, str]] = [
    ("西湖断桥", "经典机位，日落方向正对宝石山"),
    ("宝石山蛤蟆峰", "俯拍西湖全景+保俶塔，需提前 1h 爬山"),
    ("龙井茶园", "茶山+晚霞，层次感强，春秋季最佳"),
    ("钱塘江边", "开阔江面倒影"),
    ("小河直街", "运河+老街+晚霞，蓝调时刻最佳"),
    ("馒头山", "老杭州生活气息"),
    ("良渚古城", "广阔田野天际线低"),
    ("白塔公园", "铁轨+樱花（春）+晚霞"),
]

HANGZHOU_SPOTS_EN: List[Tuple[str, str]] = [
    ("Broken Bridge, West Lake", "Classic angle facing Baoshi Hill toward sunset"),
    ("Hama Peak, Baoshi Hill", "Panorama of West Lake & Baochu Pagoda (hike up 1h early)"),
    ("Longjing Tea Terraces", "Layered tea hills with afterglow, best in spring/autumn"),
    ("Qiantang Riverfront", "Wide horizon and water reflections"),
    ("Xiaohe Historic Street", "Canal and heritage lane, ideal for blue hour"),
    ("Mantou Mountain", "Old Hangzhou rooftops and neighborhood vibe"),
    ("Liangzhu Ruins Park", "Open fields with very low western horizon"),
    ("Baita Park", "Vintage railway, spring cherry blossoms, and warm sky"),
]

CITY_SPOTS: Dict[str, Dict[str, List[Tuple[str, str]]]] = {
    "杭州": {"zh": HANGZHOU_SPOTS, "en": HANGZHOU_SPOTS_EN},
    "Hangzhou": {"zh": HANGZHOU_SPOTS, "en": HANGZHOU_SPOTS_EN},
}


def get_spots(location_name: str, lang: str = "zh") -> List[Tuple[str, str]]:
    """Return curated photography spots for a city if available."""
    entry = CITY_SPOTS.get(location_name)
    if not entry:
        return []
    return entry.get(lang) or entry.get("zh", [])


def _geocode_openmeteo(query: str, lang: str = "zh") -> Optional[Tuple[float, float, str]]:
    """Resolve an arbitrary city via Open-Meteo Geocoding API, favoring highest population."""
    api_lang = "zh" if _CJK_RE.search(query) else "en"
    params = urllib.parse.urlencode({
        "name": query,
        "count": 5,
        "language": api_lang,
        "format": "json",
    })
    url = f"https://geocoding-api.open-meteo.com/v1/search?{params}"
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "sunset-prediction/3.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None

    results = payload.get("results") or []
    if not results:
        return None

    # Prefer populated cities / capitals over tiny homonymous villages
    best = max(
        results,
        key=lambda r: (
            1 if str(r.get("feature_code", "")).startswith("PPL") else 0,
            int(r.get("population") or 0),
        ),
    )
    lat = float(best["latitude"])
    lng = float(best["longitude"])
    name = best.get("name") or query
    admin = best.get("country_code") or ""
    display = f"{name} ({admin})" if admin else name
    return lat, lng, display


def resolve_location(
    location: Optional[str] = None,
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    lang: str = "zh",
    allow_geocoding: bool = True,
) -> Tuple[float, float, str]:
    """Resolve coordinates and display name.

    Precedence:
      1. Explicit ``(lat, lng)`` pair
      2. Explicit ``location`` (built-in table, then Open-Meteo Geocoding API)
      3. ``SUNSET_LOCATION`` environment variable
      4. Default Hangzhou when no location argument or env var is supplied

    Raises:
      ValueError: When a caller explicitly passes an unknown city name that
        cannot be resolved via the built-in table or geocoding API.
    """
    import os

    if lat is not None or lng is not None:
        if lat is None or lng is None:
            raise ValueError("Both --lat and --lng must be provided together.")
        lat_f, lng_f = float(lat), float(lng)
        if not (-90.0 <= lat_f <= 90.0 and -180.0 <= lng_f <= 180.0):
            raise ValueError(f"Coordinates out of range: lat={lat_f}, lng={lng_f}")
        return lat_f, lng_f, f"({lat_f:.4f}, {lng_f:.4f})"

    query = location.strip() if location else os.environ.get("SUNSET_LOCATION", "").strip()
    if not query:
        return 30.2741, 120.1551, ("杭州" if lang == "zh" else "Hangzhou")

    hit = _CITY_INDEX.get(query.lower())
    if hit:
        display = str(hit["zh"] if lang == "zh" else hit["en"])
        return float(hit["lat"]), float(hit["lng"]), display

    if allow_geocoding:
        geo = _geocode_openmeteo(query, lang=lang)
        if geo:
            return geo

    raise ValueError(
        f"Unknown location '{query}'. Use a built-in city name, enable geocoding, or pass --lat/--lng."
    )
