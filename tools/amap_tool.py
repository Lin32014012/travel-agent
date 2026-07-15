"""
高德地图工具 - 地理编码、POI 搜索和路线规划。

基于高德地图 Web API：
- 地理编码 / 逆地理编码
- POI 关键词搜索（景点、餐厅、酒店、商场等）
- 步行 / 驾车 / 公交路线规划
"""

from __future__ import annotations

import json
import logging
import math
from typing import Any, Optional

from langchain_core.tools import tool

from config.settings import settings
from services.http_client import HttpClient, HttpError

logger = logging.getLogger(__name__)

_http = HttpClient()

# 高德 API 端点
GEOCODING_URL = "https://restapi.amap.com/v3/geocode/geo"
REGEOCODING_URL = "https://restapi.amap.com/v3/geocode/regeo"
POI_SEARCH_URL = "https://restapi.amap.com/v3/place/text"
WALKING_URL = "https://restapi.amap.com/v3/direction/walking"
DRIVING_URL = "https://restapi.amap.com/v3/direction/driving"
TRANSIT_URL = "https://restapi.amap.com/v3/direction/transit/integrated"

# POI 类型码映射
POI_TYPES = {
    "景点": "110000|110100|110200",
    "餐厅": "050000",
    "美食": "050000",
    "酒店": "100000",
    "住宿": "100000",
    "商场": "060100|060200",
    "购物": "060000",
    "地铁": "150500",
    "公交": "150700",
    "车站": "150000|150100|150200",
    "医院": "090000",
    "银行": "160000",
    "咖啡": "050300",
    "酒吧": "050400",
    "夜景": "110000",
}


def _parse_coordinates(value: str) -> Optional[str]:
    """校验并标准化“经度,纬度”坐标。"""
    parts = [part.strip() for part in value.split(",")]
    if len(parts) != 2:
        return None
    try:
        lng, lat = map(float, parts)
    except ValueError:
        return None
    if (
        not math.isfinite(lng)
        or not math.isfinite(lat)
        or not -180 <= lng <= 180
        or not -90 <= lat <= 90
    ):
        return None
    return f"{lng:g},{lat:g}"


def _common_params() -> dict:
    """返回公共请求参数。"""
    return {"key": settings.amap_api_key}


def _parse_poi_results(resp: dict) -> list[dict[str, Any]]:
    """
    解析高德 POI 搜索结果。

    集中封装字段解析，字段变化时只需修改此处。
    """
    pois = []
    for poi in resp.get("pois", []):
        location = poi.get("location", "")
        lng, lat = (None, None)
        if location:
            parts = location.split(",")
            if len(parts) == 2:
                lng, lat = float(parts[0]), float(parts[1])

        # 评分：高德可能在 deep_info 或自身字段
        rating = poi.get("biz_ext", {}).get("rating", "")
        cost = poi.get("biz_ext", {}).get("cost", "")

        pois.append(
            {
                "name": poi.get("name", ""),
                "address": poi.get("address", ""),
                "type": poi.get("type", ""),
                "typecode": poi.get("typecode", ""),
                "longitude": lng,
                "latitude": lat,
                "rating": rating,
                "cost": cost,
                "tel": poi.get("tel", ""),
                "city": poi.get("cityname", ""),
                "district": poi.get("adname", ""),
                "photos": [p.get("url", "") for p in poi.get("photos", [])[:3]],
            }
        )

    return pois


@tool
def geocode(address: str, city: str = "") -> str:
    """
    将地址转换为经纬度坐标。

    Args:
        address: 地址或地名，如"天安门"、"广州市天河区"。
        city: 可选，限定城市以提高精度。

    Returns:
        JSON 格式的地理编码结果。
    """
    logger.info("地理编码: address=%s, city=%s", address, city)

    params = _common_params()
    params["address"] = address
    if city:
        params["city"] = city

    try:
        resp = _http.get(GEOCODING_URL, params=params)
    except HttpError as e:
        return json.dumps({"error": f"地理编码失败: {e}"}, ensure_ascii=False)

    geocodes = resp.get("geocodes", [])
    if not geocodes:
        return json.dumps({"error": f"未找到地址: {address}"}, ensure_ascii=False)

    results = []
    for g in geocodes:
        location = g.get("location", "")
        lng, lat = (None, None)
        if location:
            parts = location.split(",")
            if len(parts) == 2:
                lng, lat = float(parts[0]), float(parts[1])

        results.append(
            {
                "formatted_address": g.get("formatted_address", ""),
                "province": g.get("province", ""),
                "city": g.get("city", ""),
                "district": g.get("district", ""),
                "longitude": lng,
                "latitude": lat,
            }
        )

    return json.dumps(results, ensure_ascii=False, indent=2)


@tool
def search_poi(keyword: str, city: str = "", poi_type: str = "") -> str:
    """
    搜索兴趣点（POI）。

    Args:
        keyword: 搜索关键词，如"故宫"、"北京烤鸭"、"天河城"。
        city: 限定城市，如"北京"、"广州"。
        poi_type: 可选类型筛选，可选值: 景点、餐厅、美食、酒店、住宿、商场、购物、地铁、公交、车站、咖啡、酒吧。

    Returns:
        JSON 格式的 POI 列表，包含名称、地址、坐标、评分、消费参考等。
    """
    logger.info("POI 搜索: keyword=%s, city=%s, poi_type=%s", keyword, city, poi_type)

    params = _common_params()
    params["keywords"] = keyword
    params["offset"] = 20  # 返回数量
    params["extensions"] = "all"  # 详细信息

    if city:
        params["city"] = city

    if poi_type and poi_type in POI_TYPES:
        params["types"] = POI_TYPES[poi_type]

    try:
        resp = _http.get(POI_SEARCH_URL, params=params)
    except HttpError as e:
        return json.dumps({"error": f"POI 搜索失败: {e}"}, ensure_ascii=False)

    if resp.get("status") != "1":
        return json.dumps(
            {"error": f"POI 搜索失败: {resp.get('info', '未知错误')}"}, ensure_ascii=False
        )

    pois = _parse_poi_results(resp)
    return json.dumps(
        {
            "type": "poi_search",
            "keyword": keyword,
            "city": city,
            "count": len(pois),
            "results": pois,
        },
        ensure_ascii=False,
        indent=2,
    )


@tool
def plan_route(
    origin: str,
    destination: str,
    city: str = "",
    mode: str = "driving",
) -> str:
    """
    规划两个地点之间的路线。

    Args:
        origin: 起点，可以是地名或"经度,纬度"格式。
        destination: 终点，可以是地名或"经度,纬度"格式。
        city: 城市名称（公交路线必填）。
        mode: 出行方式，可选 walking（步行）、driving（驾车）、transit（公交）。

    Returns:
        JSON 格式的路线信息，包含距离、耗时和步骤。
    """
    logger.info(
        "路线规划: origin=%s, destination=%s, city=%s, mode=%s", origin, destination, city, mode
    )

    if mode not in {"walking", "driving", "transit"}:
        return json.dumps({"error": f"不支持的出行方式: {mode}"}, ensure_ascii=False)

    # 如果输入不是坐标格式，先尝试地理编码
    def _ensure_coords(addr: str) -> str:
        parsed = _parse_coordinates(addr)
        if parsed:
            return parsed
        if "," in addr:
            raise ValueError("坐标格式无效，应为经度,纬度")

        try:
            params = {**_common_params(), "address": addr}
            if city:
                params["city"] = city
            resp = _http.get(GEOCODING_URL, params=params)
            geocodes = resp.get("geocodes", [])
            if geocodes:
                location = geocodes[0].get("location", "")
                parsed_location = _parse_coordinates(location)
                if parsed_location:
                    return parsed_location
        except HttpError as exc:
            raise ValueError(f"地址解析失败: {addr}") from exc
        raise ValueError(f"未找到地址: {addr}")

    try:
        origin_coords = _ensure_coords(origin)
        dest_coords = _ensure_coords(destination)
    except ValueError as exc:
        return json.dumps({"error": str(exc)}, ensure_ascii=False)

    if mode == "walking":
        return _plan_walking(origin_coords, dest_coords)
    elif mode == "transit":
        return _plan_transit(origin_coords, dest_coords, city)
    return _plan_driving(origin_coords, dest_coords)


def _plan_walking(origin: str, destination: str) -> str:
    """步行路线规划。"""
    params = {
        **_common_params(),
        "origin": origin,
        "destination": destination,
    }
    try:
        resp = _http.get(WALKING_URL, params=params)
    except HttpError as e:
        return json.dumps({"error": f"步行路线规划失败: {e}"}, ensure_ascii=False)

    route = resp.get("route", {})
    paths = route.get("paths", [])
    if not paths:
        return json.dumps({"error": "未找到步行路线"}, ensure_ascii=False)

    path = paths[0]
    steps = []
    for step in path.get("steps", []):
        steps.append(
            {
                "instruction": step.get("instruction", ""),
                "road": step.get("road", ""),
                "distance": step.get("distance", ""),
                "duration": step.get("duration", ""),
            }
        )

    return json.dumps(
        {
            "type": "walking_route",
            "distance": f"{int(path.get('distance', 0))}米",
            "duration": f"{int(int(path.get('duration', 0)) / 60)}分钟",
            "steps": steps,
        },
        ensure_ascii=False,
        indent=2,
    )


def _plan_driving(origin: str, destination: str) -> str:
    """驾车路线规划。"""
    params = {
        **_common_params(),
        "origin": origin,
        "destination": destination,
        "strategy": 0,  # 速度优先
    }
    try:
        resp = _http.get(DRIVING_URL, params=params)
    except HttpError as e:
        return json.dumps({"error": f"驾车路线规划失败: {e}"}, ensure_ascii=False)

    route = resp.get("route", {})
    paths = route.get("paths", [])
    if not paths:
        return json.dumps({"error": "未找到驾车路线"}, ensure_ascii=False)

    path = paths[0]
    steps = []
    for step in path.get("steps", [])[:10]:  # 限制步骤数
        steps.append(
            {
                "instruction": step.get("instruction", ""),
                "road": step.get("road", ""),
                "distance": step.get("distance", ""),
                "duration": step.get("duration", ""),
            }
        )

    tolls = path.get("tolls", "0")
    return json.dumps(
        {
            "type": "driving_route",
            "distance": f"{int(path.get('distance', 0))}米",
            "duration": f"{int(int(path.get('duration', 0)) / 60)}分钟",
            "tolls": f"{tolls}元" if tolls else "无",
            "traffic_lights": path.get("traffic_lights", 0),
            "steps": steps,
        },
        ensure_ascii=False,
        indent=2,
    )


def _plan_transit(origin: str, destination: str, city: str) -> str:
    """公交路线规划。"""
    if not city:
        return json.dumps({"error": "公交路线规划需要指定城市"}, ensure_ascii=False)

    # 高德公交规划需要城市 adcode，这里用城市名称尝试
    params = {
        **_common_params(),
        "origin": origin,
        "destination": destination,
        "city": city,
        "strategy": 0,  # 推荐方案
        "nightflag": 0,  # 不含夜班车
    }
    try:
        resp = _http.get(TRANSIT_URL, params=params)
    except HttpError as e:
        return json.dumps({"error": f"公交路线规划失败: {e}"}, ensure_ascii=False)

    route = resp.get("route", {})
    transits = route.get("transits", [])
    if not transits:
        return json.dumps({"error": "未找到公交路线"}, ensure_ascii=False)

    results = []
    for transit in transits[:3]:  # 最多 3 个方案
        segments = []
        for seg in transit.get("segments", []):
            bus = seg.get("bus", {})
            if bus and bus.get("buslines"):
                line = bus["buslines"][0]
                segments.append(
                    {
                        "type": "公交",
                        "line_name": line.get("name", ""),
                        "departure": line.get("departure_stop", {}).get("name", ""),
                        "arrival": line.get("arrival_stop", {}).get("name", ""),
                        "stops": line.get("via_num", 0),
                    }
                )
            railway = seg.get("railway", {})
            if railway and railway.get("name"):
                segments.append(
                    {
                        "type": "地铁/火车",
                        "line_name": railway.get("name", ""),
                        "departure": railway.get("departure_stop", {}).get("name", ""),
                        "arrival": railway.get("arrival_stop", {}).get("name", ""),
                    }
                )

        results.append(
            {
                "duration": f"{int(int(transit.get('duration', 0)) / 60)}分钟",
                "price": f"{transit.get('cost', '未知')}元",
                "segments": segments,
            }
        )

    return json.dumps(
        {
            "type": "transit_route",
            "city": city,
            "plans": results,
        },
        ensure_ascii=False,
        indent=2,
    )
