"""
统一 HTTP 请求封装。

基于 httpx 同步客户端，支持超时、重试、异常处理和 JSON 解析。
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any, Optional

import httpx

from config.settings import settings

logger = logging.getLogger(__name__)


class HttpError(Exception):
    """HTTP 请求异常基类。"""

    def __init__(self, message: str, status_code: Optional[int] = None, url: Optional[str] = None):
        self.status_code = status_code
        self.url = url
        super().__init__(message)


class HttpClient:
    """
    统一 HTTP 请求客户端。

    - 支持 GET / POST
    - 自动重试（指数退避）
    - 超时控制
    - JSON 响应解析
    """

    def __init__(
        self,
        timeout: int = settings.http_timeout,
        max_retries: int = settings.http_max_retries,
    ):
        self.timeout = timeout
        self.max_retries = max_retries

    def _request(
        self,
        method: str,
        url: str,
        *,
        params: Optional[dict[str, Any]] = None,
        data: Optional[dict[str, Any]] = None,
        json_body: Optional[dict[str, Any]] = None,
        headers: Optional[dict[str, str]] = None,
    ) -> Any:
        """
        发送 HTTP 请求并返回 JSON 响应。

        Args:
            method: HTTP 方法（GET / POST）。
            url: 请求 URL。
            params: URL 查询参数。
            data: 表单数据。
            json_body: JSON 请求体。
            headers: 请求头。

        Returns:
            解析后的 JSON 字典。

        Raises:
            HttpError: 请求失败或响应解析错误。
        """
        last_exc: Optional[Exception] = None

        for attempt in range(1, self.max_retries + 1):
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.request(
                        method,
                        url,
                        params=params,
                        data=data,
                        json=json_body,
                        headers=headers,
                    )

                    if resp.status_code >= 400:
                        raise HttpError(
                            f"HTTP {resp.status_code}: {resp.text[:500]}",
                            status_code=resp.status_code,
                            url=url,
                        )

                    # 尝试解析 JSON
                    try:
                        return resp.json()
                    except (json.JSONDecodeError, ValueError):
                        # 有些接口返回纯文本，包装后返回
                        return {"raw_text": resp.text}

            except httpx.TimeoutException:
                last_exc = HttpError(f"请求超时: {url} (第 {attempt} 次)", url=url)
                logger.warning("请求超时 %s (第 %d 次)", url, attempt)

            except httpx.RequestError as exc:
                last_exc = HttpError(f"网络错误: {exc} (第 {attempt} 次)", url=url)
                logger.warning("网络错误 %s (第 %d 次): %s", url, attempt, exc)

            except HttpError:
                raise  # HTTP 状态码错误不重试

            # 指数退避
            if attempt < self.max_retries:
                wait = min(2**attempt, 10)
                logger.info("等待 %d 秒后重试...", wait)
                time.sleep(wait)

        raise last_exc or HttpError(f"请求失败: {url}")

    def get(
        self,
        url: str,
        *,
        params: Optional[dict[str, Any]] = None,
        headers: Optional[dict[str, str]] = None,
    ) -> Any:
        """发送 GET 请求。"""
        return self._request("GET", url, params=params, headers=headers)

    def post(
        self,
        url: str,
        *,
        data: Optional[dict[str, Any]] = None,
        json_body: Optional[dict[str, Any]] = None,
        headers: Optional[dict[str, str]] = None,
    ) -> Any:
        """发送 POST 请求。"""
        return self._request("POST", url, data=data, json_body=json_body, headers=headers)
