"""
旅游 Agent 核心模块。

使用 LangChain 的 tool calling 方式创建 Agent，
模型自主决定调用哪些工具，最终生成完整旅游规划。
"""

from __future__ import annotations

import json
import logging

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from config.settings import settings
from tools import (
    geocode,
    get_weather,
    plan_route,
    search_poi,
    search_travel_info,
)

from .prompts import SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class AgentExecutionError(RuntimeError):
    """模型调用失败，无法生成旅行方案。"""


class IncompletePlanError(AgentExecutionError):
    """模型未能生成符合结构和长度要求的完整方案。"""


FINALIZE_PROMPT = (
    "工具查询已经结束。请严格基于已有工具结果生成完整旅行方案，不要再请求任何工具。"
    "输出不少于300个字符，并至少使用3个 Markdown 二级标题（##），包括行程概览、每日安排、"
    "交通方案、费用估算和提醒。不得只回复准备继续查询之类的过渡语。"
)

# 工具中文名称映射（用于进度提示）
_TOOL_DISPLAY = {
    "get_weather": "天气",
    "search_poi": "景点/餐厅",
    "geocode": "地址",
    "plan_route": "路线",
    "search_travel_info": "实时信息",
}


def _progress(msg: str) -> None:
    """打印简洁的进度提示。"""
    try:
        print(f"  ⏳ {msg}", flush=True)
    except Exception:
        pass


# 所有可用工具列表
TOOLS = [
    get_weather,
    search_poi,
    geocode,
    plan_route,
    search_travel_info,
]


def _create_llm() -> ChatOpenAI:
    """创建 LLM 实例。"""
    return ChatOpenAI(
        model=settings.model_name,
        api_key=SecretStr(settings.tencent_maas_api_key),
        base_url=settings.tencent_maas_base_url,
        temperature=0.7,
        max_completion_tokens=2048,
    )


def _create_agent():
    """
    创建 LangChain Agent。

    使用 ChatOpenAI 的 tool calling 能力，
    模型根据用户请求自主决定调用哪些工具。
    """
    llm = _create_llm()
    # 绑定工具到 LLM
    llm_with_tools = llm.bind_tools(TOOLS)
    return llm_with_tools


def _is_complete_plan(content: object) -> bool:
    """判断模型文本是否满足旅行方案的最低完整性要求。"""
    return isinstance(content, str) and len(content.strip()) >= 300 and content.count("## ") >= 3


def _force_complete_plan(llm, messages: list) -> str:
    """禁止继续调用工具，基于已有信息生成一次最终方案。"""
    try:
        response = llm.invoke([*messages, SystemMessage(content=FINALIZE_PROMPT)])
    except Exception as exc:
        logger.exception("最终方案生成失败")
        raise AgentExecutionError("模型未能生成最终旅行方案") from exc

    content = response.content if isinstance(response.content, str) else ""
    if not _is_complete_plan(content):
        raise IncompletePlanError("模型未能生成完整旅行方案")
    return content


def _invoke_with_filter_retry(llm_with_tools, messages: list):
    """调用工具模型；内容过滤时保留系统提示和原始用户请求重试一次。"""
    try:
        return llm_with_tools.invoke(messages)
    except Exception as exc:
        if "Content Exists Risk" not in str(exc) and "400" not in str(exc):
            raise
        _progress("模型触发内容过滤，正在重试...")
        logger.warning("模型内容过滤，使用原始请求重试", exc_info=True)
        return llm_with_tools.invoke([messages[0], messages[1]])


def run_travel_agent(user_request: str) -> str:
    """
    运行旅游规划 Agent。

    流程：
    1. 将用户请求和系统提示发送给 LLM
    2. LLM 决定是否调用工具
    3. 如果需要工具，执行工具调用并将结果反馈给 LLM
    4. 重复直到 LLM 生成最终回答

    Args:
        user_request: 用户的旅游规划需求。

    Returns:
        完整的旅游规划文本。
    """
    # 清理可能的编码问题（Windows 管道输入时会产生 surrogate 字符）
    clean_request = user_request.encode("utf-8", errors="replace").decode("utf-8")

    llm = _create_llm()
    llm_with_tools = llm.bind_tools(TOOLS)

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=clean_request),
    ]

    # Agent 循环：模型决定是否调用工具
    max_iterations = 8
    total_tool_calls = 0
    max_total_tools = 6  # 整个流程最多调用6次工具
    for _iteration in range(max_iterations):
        try:
            response = _invoke_with_filter_retry(llm_with_tools, messages)
        except Exception as exc:
            logger.exception("模型调用失败")
            raise AgentExecutionError("模型调用失败，请检查 API 配置和网络连接") from exc

        messages.append(response)

        all_tool_calls = response.tool_calls
        if not all_tool_calls:
            if _is_complete_plan(response.content):
                return response.content
            return _force_complete_plan(llm, messages)

        # 每轮最多执行3个工具，总执行数不超过6个；其余调用也必须返回 ToolMessage。
        remaining = max_total_tools - total_tool_calls
        executable_calls = all_tool_calls[: min(3, max(remaining, 0))]
        skipped_calls = all_tool_calls[len(executable_calls) :]

        # 显示简洁的进度提示
        if executable_calls:
            tool_names = [_TOOL_DISPLAY.get(tc["name"], tc["name"]) for tc in executable_calls]
            _progress(f"正在查询{'、'.join(tool_names)}...")

        for tc in executable_calls:
            tool_name = tc["name"]
            tool_args = tc["args"]
            tool_id = tc["id"]

            tool_result = _execute_tool(tool_name, tool_args)

            # 截断过长的工具结果，避免触发内容过滤
            if len(tool_result) > 4000:
                tool_result = tool_result[:4000] + "...(已截断)"

            messages.append(
                ToolMessage(
                    content=tool_result,
                    tool_call_id=tool_id,
                    name=tool_name,
                )
            )

        for tc in skipped_calls:
            messages.append(
                ToolMessage(
                    content=json.dumps(
                        {"error": "已达到工具调用上限，请使用已有信息完成方案"},
                        ensure_ascii=False,
                    ),
                    tool_call_id=tc["id"],
                    name=tc["name"],
                )
            )

        total_tool_calls += len(executable_calls)
        if total_tool_calls >= max_total_tools:
            return _force_complete_plan(llm, messages)

    # 达到最大迭代次数
    return _force_complete_plan(llm, messages)


def _execute_tool(tool_name: str, tool_args: dict) -> str:
    """
    执行指定工具并返回结果。

    Args:
        tool_name: 工具名称。
        tool_args: 工具参数。

    Returns:
        工具执行结果的 JSON 字符串。
    """
    # 工具名称到函数的映射
    tool_map = {
        "get_weather": get_weather,
        "search_poi": search_poi,
        "geocode": geocode,
        "plan_route": plan_route,
        "search_travel_info": search_travel_info,
    }

    tool_func = tool_map.get(tool_name)
    if not tool_func:
        return f'{{"error": "未知工具: {tool_name}"}}'

    try:
        result = tool_func.invoke(tool_args)
        return result
    except Exception as e:
        return f'{{"error": "工具 {tool_name} 执行失败: {e}"}}'
