"""
集中读取和校验环境变量。

所有 API Key 从 .env 或系统环境变量读取，缺失时给出清晰错误。
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field

from dotenv import load_dotenv

from runtime_paths import env_path

# 加载 .env 文件（项目根目录）
_env_path = env_path()
load_dotenv(dotenv_path=_env_path)


def _get_env(key: str, required: bool = True, default: str = "") -> str:
    """读取环境变量，required=True 时缺失则报错退出。"""
    value = os.getenv(key, default).strip()
    if required and not value:
        print(f"[配置错误] 缺少必需的环境变量: {key}")
        print(f"  请在 .env 文件或系统环境中设置 {key}")
        sys.exit(1)
    return value


def _get_csv_env(key: str) -> tuple[str, ...]:
    """读取逗号分隔的环境变量并过滤空值。"""
    return tuple(item.strip() for item in os.getenv(key, "").split(",") if item.strip())


@dataclass(frozen=True)
class Settings:
    """全局配置，从环境变量一次性读取。"""

    # ── LLM ──
    tencent_maas_api_key: str = field(default_factory=lambda: _get_env("TENCENT_MAAS_API_KEY"))
    tencent_maas_base_url: str = field(
        default_factory=lambda: _get_env(
            "TENCENT_MAAS_BASE_URL", default="https://tokenhub.tencentmaas.com/v1"
        )
    )
    model_name: str = field(
        default_factory=lambda: _get_env("MODEL_NAME", default="kimi-k2.7-code")
    )

    # ── 高德地图 ──
    amap_api_key: str = field(default_factory=lambda: _get_env("AMAP_API_KEY"))

    # ── OpenWeather ──
    openweather_api_key: str = field(default_factory=lambda: _get_env("OPENWEATHER_API_KEY"))

    # ── Tavily ──
    tavily_api_key: str = field(default_factory=lambda: _get_env("TAVILY_API_KEY"))

    # ── HTTP ──
    http_timeout: int = field(default_factory=lambda: int(os.getenv("HTTP_TIMEOUT", "30")))
    http_max_retries: int = field(default_factory=lambda: int(os.getenv("HTTP_MAX_RETRIES", "3")))

    # ── Web 跨域 ──
    cors_allowed_origins: tuple[str, ...] = field(
        default_factory=lambda: _get_csv_env("CORS_ALLOWED_ORIGINS")
    )


# 全局单例
settings = Settings()
