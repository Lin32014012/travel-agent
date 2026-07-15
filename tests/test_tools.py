"""
工具单元测试。

使用 mock 避免真实 API 调用，覆盖：
1. 环境变量缺失测试
2. HTTP 请求异常测试
3. 天气工具结果解析测试
4. 高德 POI 结果解析测试
5. 工具接口返回格式测试
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from unittest.mock import MagicMock, patch

import pytest

# ─────────────────────────────────────────────
# 1. 环境变量缺失测试
# ─────────────────────────────────────────────


class TestSettings:
    """配置模块测试。"""

    def test_missing_api_key_exits(self):
        """在隔离进程中导入真实配置模块，缺少密钥时应明确失败。"""
        env = os.environ.copy()
        for key in (
            "TENCENT_MAAS_API_KEY",
            "AMAP_API_KEY",
            "OPENWEATHER_API_KEY",
            "TAVILY_API_KEY",
        ):
            # python-dotenv 默认不覆盖已存在的空环境变量，因此不会读取本机 .env 密钥。
            env[key] = ""

        result = subprocess.run(
            [sys.executable, "-c", "import config.settings"],
            cwd=os.path.dirname(os.path.dirname(__file__)),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )

        assert result.returncode == 1
        assert "TENCENT_MAAS_API_KEY" in result.stdout

    def test_settings_loads_with_env(self, monkeypatch):
        """环境变量齐全时配置正常加载。"""
        env_vars = {
            "TENCENT_MAAS_API_KEY": "test-key",
            "TENCENT_MAAS_BASE_URL": "https://test.example.com/v1",
            "MODEL_NAME": "test-model",
            "AMAP_API_KEY": "test-amap",
            "OPENWEATHER_API_KEY": "test-weather",
            "TAVILY_API_KEY": "test-tavily",
        }
        for k, v in env_vars.items():
            monkeypatch.setenv(k, v)

        import importlib

        settings_mod = importlib.import_module("config.settings")
        importlib.reload(settings_mod)

        assert settings_mod.settings.tencent_maas_api_key == "test-key"
        assert settings_mod.settings.amap_api_key == "test-amap"


# ─────────────────────────────────────────────
# 2. HTTP 请求异常测试
# ─────────────────────────────────────────────


class TestHttpClient:
    """HTTP 客户端测试。"""

    @patch("services.http_client.httpx.Client")
    def test_timeout_error(self, mock_client_cls):
        """请求超时时应抛出 HttpError。"""
        import httpx

        from services.http_client import HttpClient, HttpError

        mock_client = MagicMock()
        mock_client.request.side_effect = httpx.TimeoutException("timeout")
        mock_client.__enter__ = MagicMock(return_value=mock_client)
        mock_client.__exit__ = MagicMock(return_value=False)
        mock_client_cls.return_value = mock_client

        http = HttpClient(max_retries=1)
        with pytest.raises(HttpError, match="超时"):
            http.get("https://example.com")

    @patch("services.http_client.httpx.Client")
    def test_http_status_error(self, mock_client_cls):
        """HTTP 4xx/5xx 应抛出 HttpError。"""

        from services.http_client import HttpClient, HttpError

        mock_resp = MagicMock()
        mock_resp.status_code = 403
        mock_resp.text = "Forbidden"

        mock_client = MagicMock()
        mock_client.request.return_value = mock_resp
        mock_client.__enter__ = MagicMock(return_value=mock_client)
        mock_client.__exit__ = MagicMock(return_value=False)
        mock_client_cls.return_value = mock_client

        http = HttpClient(max_retries=1)
        with pytest.raises(HttpError, match="HTTP 403"):
            http.get("https://example.com")

    @patch("services.http_client.httpx.Client")
    def test_json_parse_error_returns_raw(self, mock_client_cls):
        """非 JSON 响应应返回 raw_text。"""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.side_effect = ValueError("not json")
        mock_resp.text = "plain text response"

        mock_client = MagicMock()
        mock_client.request.return_value = mock_resp
        mock_client.__enter__ = MagicMock(return_value=mock_client)
        mock_client.__exit__ = MagicMock(return_value=False)
        mock_client_cls.return_value = mock_client

        from services.http_client import HttpClient

        http = HttpClient(max_retries=1)
        result = http.get("https://example.com")
        assert result == {"raw_text": "plain text response"}


# ─────────────────────────────────────────────
# 3. 天气工具结果解析测试
# ─────────────────────────────────────────────


class TestWeatherTool:
    """天气工具测试。"""

    @patch("tools.weather_tool._http")
    @patch("tools.weather_tool.settings")
    def test_format_current_weather(self, mock_settings, mock_http):
        """测试当前天气数据解析。"""
        mock_settings.openweather_api_key = "test-key"

        # 当前实现直接按城市名查询天气，只发起一次请求
        weather_resp = {
            "name": "Guangzhou",
            "main": {
                "temp": 32.5,
                "feels_like": 36.0,
                "temp_min": 30.0,
                "temp_max": 34.0,
                "humidity": 75,
                "pressure": 1008,
            },
            "weather": [{"description": "多云", "main": "Clouds"}],
            "wind": {"speed": 3.5, "deg": 180},
            "rain": {"1h": 0},
            "clouds": {"all": 40},
            "visibility": 10000,
        }

        mock_http.get.return_value = weather_resp

        from tools.weather_tool import get_weather

        result = json.loads(get_weather.invoke({"city": "广州"}))

        assert result["city"] == "Guangzhou"
        assert result["temperature"] == 32.5
        assert result["humidity"] == 75
        assert result["weather"] == "多云"
        assert mock_http.get.call_count == 1

    @patch("tools.weather_tool._http")
    @patch("tools.weather_tool.settings")
    def test_city_not_found(self, mock_settings, mock_http):
        """查询不存在的城市应返回错误。"""
        mock_settings.openweather_api_key = "test-key"
        from services.http_client import HttpError

        mock_http.get.side_effect = HttpError("HTTP 404")

        from tools.weather_tool import get_weather

        result = json.loads(get_weather.invoke({"city": "不存在的城市xyz"}))

        assert "error" in result

    @patch("tools.weather_tool._http")
    @patch("tools.weather_tool.settings")
    def test_malformed_weather_response_returns_error(self, mock_settings, mock_http):
        """天气服务返回非对象 JSON 时应返回错误 JSON。"""
        mock_settings.openweather_api_key = "test-key"
        mock_http.get.return_value = []

        from tools.weather_tool import get_weather

        result = json.loads(get_weather.invoke({"city": "广州"}))

        assert "error" in result


# ─────────────────────────────────────────────
# 4. 高德 POI 结果解析测试
# ─────────────────────────────────────────────


class TestAmapTool:
    """高德地图工具测试。"""

    @patch("tools.amap_tool._http")
    @patch("tools.amap_tool.settings")
    def test_poi_search_parsing(self, mock_settings, mock_http):
        """测试 POI 搜索结果解析。"""
        mock_settings.amap_api_key = "test-key"
        mock_http.get.return_value = {
            "status": "1",
            "pois": [
                {
                    "name": "广州塔",
                    "address": "广州市海珠区阅江西路222号",
                    "type": "风景名胜",
                    "typecode": "110200",
                    "location": "113.3245,23.1064",
                    "biz_ext": {"rating": "4.6", "cost": "150"},
                    "tel": "020-89338222",
                    "cityname": "广州市",
                    "adname": "海珠区",
                    "photos": [{"url": "https://example.com/photo.jpg"}],
                }
            ],
        }

        from tools.amap_tool import search_poi

        result = json.loads(search_poi.invoke({"keyword": "广州塔", "city": "广州"}))

        assert result["count"] == 1
        assert result["results"][0]["name"] == "广州塔"
        assert result["results"][0]["longitude"] == 113.3245
        assert result["results"][0]["rating"] == "4.6"

    @patch("tools.amap_tool._http")
    @patch("tools.amap_tool.settings")
    def test_geocode_parsing(self, mock_settings, mock_http):
        """测试地理编码结果解析。"""
        mock_settings.amap_api_key = "test-key"
        mock_http.get.return_value = {
            "geocodes": [
                {
                    "formatted_address": "天安门广场",
                    "province": "北京市",
                    "city": "北京市",
                    "district": "东城区",
                    "location": "116.3974,39.9087",
                }
            ],
        }

        from tools.amap_tool import geocode

        result = json.loads(geocode.invoke({"address": "天安门"}))

        assert len(result) == 1
        assert result[0]["longitude"] == 116.3974
        assert result[0]["latitude"] == 39.9087

    @patch("tools.amap_tool._http")
    @patch("tools.amap_tool.settings")
    def test_walking_route_parsing(self, mock_settings, mock_http):
        """测试步行路线结果解析。"""
        mock_settings.amap_api_key = "test-key"
        mock_http.get.return_value = {
            "route": {
                "paths": [
                    {
                        "distance": "1200",
                        "duration": "900",
                        "steps": [
                            {
                                "instruction": "向东步行200米",
                                "road": "长安街",
                                "distance": "200",
                                "duration": "150",
                            }
                        ],
                    }
                ]
            }
        }

        from tools.amap_tool import plan_route

        result = json.loads(
            plan_route.invoke(
                {
                    "origin": "116.3974,39.9087",
                    "destination": "116.4035,39.9100",
                    "mode": "walking",
                }
            )
        )

        assert result["type"] == "walking_route"
        assert "1200" in result["distance"]

    @patch("tools.amap_tool._http")
    @patch("tools.amap_tool.settings")
    def test_unknown_route_mode_returns_error(self, mock_settings, mock_http):
        """未知出行方式不能静默退化为驾车。"""
        mock_settings.amap_api_key = "test-key"

        from tools.amap_tool import plan_route

        result = json.loads(
            plan_route.invoke(
                {
                    "origin": "116.3974,39.9087",
                    "destination": "116.4035,39.9100",
                    "mode": "flying",
                }
            )
        )

        assert "error" in result
        mock_http.get.assert_not_called()

    @patch("tools.amap_tool._http")
    @patch("tools.amap_tool.settings")
    def test_malformed_coordinates_return_error(self, mock_settings, mock_http):
        """包含逗号但不是一对有效经纬度时应立即报错。"""
        mock_settings.amap_api_key = "test-key"

        from tools.amap_tool import plan_route

        result = json.loads(
            plan_route.invoke(
                {
                    "origin": "1,2,3",
                    "destination": "116.4035,39.9100",
                    "mode": "walking",
                }
            )
        )

        assert "坐标格式无效" in result["error"]
        mock_http.get.assert_not_called()


# ─────────────────────────────────────────────
# 5. 工具接口返回格式测试
# ─────────────────────────────────────────────


class TestToolReturnFormat:
    """工具返回格式测试 - 确保所有工具返回合法 JSON。"""

    def test_search_returns_json(self):
        """Tavily 搜索工具应返回合法 JSON。"""
        try:
            import tavily  # noqa: F401
        except ImportError:
            pytest.skip("tavily-python 未安装，跳过 Tavily 测试")

        mock_client = MagicMock()
        mock_client.search.return_value = {
            "answer": "故宫每天开放",
            "results": [
                {
                    "title": "故宫博物院",
                    "content": "开放时间 8:30-17:00",
                    "url": "https://www.dpm.org.cn",
                    "score": 0.95,
                }
            ],
        }

        with patch("tavily.TavilyClient", return_value=mock_client):
            from tools.search_tool import search_travel_info

            result_str = search_travel_info.invoke({"query": "故宫开放时间"})
            result = json.loads(result_str)

        assert result["type"] == "travel_search"
        assert result["count"] == 1
        assert "url" in result["results"][0]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
