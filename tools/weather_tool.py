"""
天气查询工具 - 使用 OpenWeather API。

功能：
1. 根据城市名称查询经纬度（地理编码）
2. 查询当前天气和未来天气预报
3. 返回温度、体感温度、天气状况、降雨概率、湿度和风速
"""

from __future__ import annotations

import json
import logging
from typing import Any

from langchain_core.tools import tool

from config.settings import settings
from services.http_client import HttpClient, HttpError

logger = logging.getLogger(__name__)

_http = HttpClient()

# OpenWeather API 端点
GEOCODING_URL = "https://api.openweathermap.org/geo/1.0/direct"
CURRENT_WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"


def _geocode_city(city: str) -> dict[str, float]:
    """
    将城市名称转换为经纬度。

    Args:
        city: 城市名称（支持中文和英文）。

    Returns:
        {"lat": float, "lon": float}

    Raises:
        ValueError: 找不到该城市。
    """
    params = {
        "q": city,
        "limit": 1,
        "appid": settings.openweather_api_key,
    }
    try:
        resp = _http.get(GEOCODING_URL, params=params)
    except HttpError as e:
        raise ValueError(f"地理编码请求失败: {e}") from e

    if not resp or not isinstance(resp, list) or len(resp) == 0:
        raise ValueError(f"未找到城市: {city}，请检查名称是否正确。")

    return {"lat": resp[0]["lat"], "lon": resp[0]["lon"]}


def _format_current(data: dict) -> dict[str, Any]:
    """解析当前天气数据。"""
    main = data.get("main", {})
    weather_list = data.get("weather", [{}])
    wind = data.get("wind", {})
    rain = data.get("rain", {})

    return {
        "type": "current_weather",
        "city": data.get("name", "未知"),
        "temperature": main.get("temp"),  # 摄氏度（API 返回开尔文需转换）
        "feels_like": main.get("feels_like"),
        "temp_min": main.get("temp_min"),
        "temp_max": main.get("temp_max"),
        "humidity": main.get("humidity"),  # 百分比
        "pressure": main.get("pressure"),  # hPa
        "weather": weather_list[0].get("description", "") if weather_list else "",
        "weather_main": weather_list[0].get("main", "") if weather_list else "",
        "wind_speed": wind.get("speed"),  # m/s
        "wind_deg": wind.get("deg"),
        "rain_1h": rain.get("1h", 0),  # 过去 1 小时降雨量 mm
        "clouds": data.get("clouds", {}).get("all", 0),  # 云量 %
        "visibility": data.get("visibility", 0),  # 米
    }


def _format_forecast(data: dict) -> dict[str, Any]:
    """解析 5 天 / 3 小时预报数据。"""
    city_info = data.get("city", {})
    forecasts = []

    for item in data.get("list", []):
        main = item.get("main", {})
        weather_list = item.get("weather", [{}])
        wind = item.get("wind", {})
        pop = item.get("pop", 0)  # 降水概率

        forecasts.append(
            {
                "datetime": item.get("dt_txt", ""),
                "temperature": main.get("temp"),
                "feels_like": main.get("feels_like"),
                "temp_min": main.get("temp_min"),
                "temp_max": main.get("temp_max"),
                "humidity": main.get("humidity"),
                "weather": weather_list[0].get("description", "") if weather_list else "",
                "weather_main": weather_list[0].get("main", "") if weather_list else "",
                "wind_speed": wind.get("speed"),
                "pop": round(pop * 100, 1),  # 转为百分比
                "rain_3h": item.get("rain", {}).get("3h", 0),
            }
        )

    return {
        "type": "forecast",
        "city": city_info.get("name", "未知"),
        "country": city_info.get("country", ""),
        "forecast_count": len(forecasts),
        "forecasts": forecasts,  # 每 3 小时一条，最多 40 条（5 天）
    }


@tool
def get_weather(city: str, forecast: bool = False) -> str:
    """
    查询城市天气信息。

    Args:
        city: 城市名称，如"北京"、"Guangzhou"。
        forecast: 是否查询未来 5 天预报（默认只查当前天气）。

    Returns:
        JSON 格式的天气信息，包含温度、体感温度、天气状况、降雨概率、湿度和风速。
    """
    # 直接用城市名查询，省掉一次地理编码请求
    params = {
        "q": city,
        "appid": settings.openweather_api_key,
        "units": "metric",
        "lang": "zh_cn",
    }

    try:
        if forecast:
            resp = _http.get(FORECAST_URL, params=params)
            if not isinstance(resp, dict):
                raise ValueError("天气服务返回了无效数据")
            result = _format_forecast(resp)
        else:
            resp = _http.get(CURRENT_WEATHER_URL, params=params)
            if not isinstance(resp, dict):
                raise ValueError("天气服务返回了无效数据")
            result = _format_current(resp)
        return json.dumps(result, ensure_ascii=False, indent=2)
    except HttpError as e:
        return json.dumps({"error": f"天气查询失败: {e}"}, ensure_ascii=False)
    except (ValueError, TypeError, KeyError) as e:
        logger.warning("天气数据解析失败: %s", e)
        return json.dumps({"error": str(e)}, ensure_ascii=False)
