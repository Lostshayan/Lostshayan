"""Live weather data fetcher for Guwahati, Assam, India with caching and fallback."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

DEFAULT_LAT = 26.1445
DEFAULT_LON = 91.7362
DEFAULT_TZ = "Asia/Kolkata"
DEFAULT_CITY = "Guwahati"
DEFAULT_TTL_SECONDS = 1800  # 30 minutes


@dataclass
class WeatherData:
    city: str
    temperature_c: float
    apparent_c: float
    humidity: int
    wind_kmh: float
    cloud_cover: int
    precipitation_mm: float
    weather_code: int
    condition: str  # Short display label, e.g. "CLEAR SKY", "LIGHT RAIN"
    category: str   # "clear" | "partly_cloudy" | "cloudy" | "rain" | "thunderstorm" | "fog" | "snow"
    is_day: bool
    local_time: str  # "HH:MM"
    local_date: str  # "YYYY-MM-DD"
    fetched_at: float
    source: str     # "open-meteo" | "openweathermap" | "cache" | "fallback"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any], source_override: str | None = None) -> "WeatherData":
        d = dict(data)
        if source_override:
            d["source"] = source_override
        return cls(**d)


def _wmo_to_category_and_label(code: int, is_day: bool) -> tuple[str, str]:
    """Map WMO weather code to visual scene category and concise pixel label."""
    if code == 0:
        return "clear", ("SUNNY" if is_day else "CLEAR SKY")
    if code == 1:
        return "clear", ("MOSTLY SUN" if is_day else "CLEAR SKY")
    if code == 2:
        return "partly_cloudy", "PT CLOUDY"
    if code == 3:
        return "cloudy", "OVERCAST"
    if code in (45, 48):
        return "fog", "MISTY FOG"
    if code in (51, 53, 55, 56, 57):
        return "rain", "DRIZZLE"
    if code in (61, 66):
        return "rain", "LIGHT RAIN"
    if code in (63, 80, 81):
        return "rain", "RAINY"
    if code in (65, 67, 82):
        return "rain", "HEAVY RAIN"
    if code in (71, 73, 75, 77, 85, 86):
        return "snow", "SNOWFALL"
    if code in (95, 96, 99):
        return "thunderstorm", "STORM"
    return "partly_cloudy", "CLOUDY"


def _owm_id_to_category_and_label(owm_id: int, is_day: bool) -> tuple[str, str]:
    if 200 <= owm_id < 300:
        return "thunderstorm", "STORM"
    if 300 <= owm_id < 400:
        return "rain", "DRIZZLE"
    if 500 <= owm_id < 600:
        if owm_id >= 502:
            return "rain", "HEAVY RAIN"
        return "rain", "RAINY"
    if 600 <= owm_id < 700:
        return "snow", "SNOWFALL"
    if 700 <= owm_id < 800:
        return "fog", "MISTY FOG"
    if owm_id == 800:
        return "clear", ("SUNNY" if is_day else "CLEAR SKY")
    if owm_id in (801, 802):
        return "partly_cloudy", "PT CLOUDY"
    return "cloudy", "OVERCAST"


def _local_now(tz_name: str) -> datetime:
    try:
        return datetime.now(ZoneInfo(tz_name))
    except Exception:
        return datetime.now()


def _http_get_json(url: str, timeout: int = 10) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "developer-room-svg/1.0 (+https://github.com/Lostshayan)"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _fetch_open_meteo(city: str, lat: float, lon: float, tz_name: str) -> WeatherData:
    params = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "current": (
                "temperature_2m,relative_humidity_2m,apparent_temperature,"
                "is_day,precipitation,rain,weather_code,cloud_cover,wind_speed_10m"
            ),
            "timezone": tz_name,
        }
    )
    url = f"https://api.open-meteo.com/v1/forecast?{params}"
    payload = _http_get_json(url)
    cur = payload["current"]

    code = int(cur.get("weather_code", 0))
    is_day = bool(cur.get("is_day", 0))
    category, condition = _wmo_to_category_and_label(code, is_day)
    raw_time = str(cur.get("time", ""))
    if "T" in raw_time:
        date_part, time_part = raw_time.split("T", 1)
        local_time = time_part[:5]
        local_date = date_part
    else:
        now = _local_now(tz_name)
        local_time = now.strftime("%H:%M")
        local_date = now.strftime("%Y-%m-%d")

    return WeatherData(
        city=city,
        temperature_c=round(float(cur.get("temperature_2m", 24.0)), 1),
        apparent_c=round(float(cur.get("apparent_temperature", 24.0)), 1),
        humidity=int(round(float(cur.get("relative_humidity_2m", 65)))),
        wind_kmh=round(float(cur.get("wind_speed_10m", 5.0)), 1),
        cloud_cover=int(round(float(cur.get("cloud_cover", 20)))),
        precipitation_mm=round(float(cur.get("precipitation", 0.0)), 2),
        weather_code=code,
        condition=condition,
        category=category,
        is_day=is_day,
        local_time=local_time,
        local_date=local_date,
        fetched_at=time.time(),
        source="open-meteo",
    )


def _fetch_openweathermap(city: str, lat: float, lon: float, tz_name: str, api_key: str) -> WeatherData:
    params = urllib.parse.urlencode(
        {"lat": lat, "lon": lon, "appid": api_key, "units": "metric"}
    )
    url = f"https://api.openweathermap.org/data/2.5/weather?{params}"
    payload = _http_get_json(url)
    now = _local_now(tz_name)
    weather_entry = payload["weather"][0]
    owm_id = int(weather_entry.get("id", 800))
    icon = str(weather_entry.get("icon", "01n"))
    is_day = icon.endswith("d")
    category, condition = _owm_id_to_category_and_label(owm_id, is_day)
    main = payload.get("main", {})
    wind = payload.get("wind", {})
    clouds = payload.get("clouds", {})
    rain = payload.get("rain", {})
    return WeatherData(
        city=city,
        temperature_c=round(float(main.get("temp", 24.0)), 1),
        apparent_c=round(float(main.get("feels_like", 24.0)), 1),
        humidity=int(main.get("humidity", 65)),
        wind_kmh=round(float(wind.get("speed", 1.5)) * 3.6, 1),
        cloud_cover=int(clouds.get("all", 20)),
        precipitation_mm=round(float(rain.get("1h", 0.0)), 2),
        weather_code=owm_id,
        condition=condition,
        category=category,
        is_day=is_day,
        local_time=now.strftime("%H:%M"),
        local_date=now.strftime("%Y-%m-%d"),
        fetched_at=time.time(),
        source="openweathermap",
    )


def _fallback_weather(city: str, tz_name: str) -> WeatherData:
    now = _local_now(tz_name)
    is_day = 6 <= now.hour < 18
    return WeatherData(
        city=city,
        temperature_c=23.0,
        apparent_c=23.5,
        humidity=70,
        wind_kmh=6.0,
        cloud_cover=25,
        precipitation_mm=0.0,
        weather_code=0,
        condition="CLEAR SKY" if not is_day else "SUNNY",
        category="clear",
        is_day=is_day,
        local_time=now.strftime("%H:%M"),
        local_date=now.strftime("%Y-%m-%d"),
        fetched_at=time.time(),
        source="fallback",
    )


def load_weather(
    cache_path: Path,
    city: str = DEFAULT_CITY,
    lat: float = DEFAULT_LAT,
    lon: float = DEFAULT_LON,
    tz_name: str = DEFAULT_TZ,
    ttl_seconds: int = DEFAULT_TTL_SECONDS,
    force_refresh: bool = False,
    offline: bool = False,
) -> WeatherData:
    """Return live weather using cache TTL and graceful fallback."""
    cached: WeatherData | None = None
    if cache_path.exists():
        try:
            raw = json.loads(cache_path.read_text(encoding="utf-8"))
            cached = WeatherData.from_dict(raw)
        except Exception:
            cached = None

    now_ts = time.time()
    if cached and not force_refresh and (offline or (now_ts - cached.fetched_at < ttl_seconds)):
        return WeatherData.from_dict(cached.to_dict(), source_override="cache")

    if offline:
        return cached or _fallback_weather(city, tz_name)

    data: WeatherData | None = None
    owm_key = os.environ.get("OPENWEATHER_API_KEY", "").strip()
    if owm_key:
        try:
            data = _fetch_openweathermap(city, lat, lon, tz_name, owm_key)
        except Exception:
            data = None

    if data is None:
        try:
            data = _fetch_open_meteo(city, lat, lon, tz_name)
        except (urllib.error.URLError, TimeoutError, KeyError, ValueError):
            data = None

    if data is not None:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(data.to_dict(), indent=2), encoding="utf-8")
        return data

    if cached is not None:
        return WeatherData.from_dict(cached.to_dict(), source_override="cache")

    return _fallback_weather(city, tz_name)
