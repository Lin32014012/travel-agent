"""
实时旅游信息搜索工具 - 使用 Tavily API。

功能：
- 查询景区公告、营业信息、近期活动
- 查询交通调整、旅游政策和攻略
- 返回标题、摘要和来源 URL
"""

from __future__ import annotations

import json
import logging

from langchain_core.tools import tool

from config.settings import settings

logger = logging.getLogger(__name__)


@tool
def search_travel_info(query: str, max_results: int = 5) -> str:
    """
    搜索实时旅游信息。

    可查询景区公告、营业时间、近期活动、交通调整、旅游政策、门票价格和旅游攻略。
    结果包含标题、摘要和来源 URL。

    Args:
        query: 搜索关键词，如"故宫2026年开放时间"、"广州塔门票价格"。
        max_results: 最大返回结果数，默认 5。

    Returns:
        JSON 格式的搜索结果列表，每条包含 title、content 和 url。
    """
    logger.info("旅游信息搜索: query=%s, max_results=%d", query, max_results)

    try:
        from tavily import TavilyClient
    except ImportError:
        return json.dumps(
            {"error": "tavily-python 未安装，请运行: pip install tavily-python"}, ensure_ascii=False
        )

    try:
        client = TavilyClient(api_key=settings.tavily_api_key)
        response = client.search(
            query=query,
            max_results=max_results,
            search_depth="advanced",
            include_answer=True,
        )
    except Exception as e:
        logger.error("Tavily 搜索失败: %s", e)
        return json.dumps({"error": f"搜索失败: {e}"}, ensure_ascii=False)

    results = []
    for item in response.get("results", []):
        results.append(
            {
                "title": item.get("title", ""),
                "content": item.get("content", ""),
                "url": item.get("url", ""),
                "score": item.get("score", 0),
            }
        )

    return json.dumps(
        {
            "type": "travel_search",
            "query": query,
            "answer": response.get("answer", ""),
            "count": len(results),
            "results": results,
        },
        ensure_ascii=False,
        indent=2,
    )
