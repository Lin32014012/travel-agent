"""
Markdown → 结构化 JSON 解析器。

将 Agent 返回的 Markdown 旅游方案解析为前端可用的结构化数据。
不修改 Agent 逻辑，只做后处理。
"""

from __future__ import annotations

import re
from typing import Any


def parse_travel_markdown(md: str) -> dict[str, Any]:
    """
    解析 Agent 返回的 Markdown 旅游方案。

    Args:
        md: Agent 返回的 Markdown 文本。

    Returns:
        结构化字典，包含各分区内容。
    """
    result: dict[str, Any] = {
        "overview": "",  # 行程概览
        "daily_plans": [],  # 每日安排
        "spots": [],  # 景点
        "food": [],  # 餐饮
        "transport": "",  # 交通方案
        "cost_table": [],  # 费用估算表格
        "tips": "",  # 提醒事项
        "assumptions": "",  # 需求确认
        "accommodation": "",  # 住宿建议
        "raw_sections": {},  # 原始分区文本
    }

    # 按 ## 分割章节
    sections = _split_sections(md)

    for title, content in sections:
        previous_raw = result["raw_sections"].get(title, "")
        result["raw_sections"][title] = _merge_text(previous_raw, content)

        if "需求" in title or "假设" in title:
            result["assumptions"] = _merge_text(result["assumptions"], content)
        elif "行程概览" in title or "概览" in title:
            result["overview"] = _merge_text(result["overview"], content)
            result["daily_plans"].extend(_parse_daily_plans(content))
        elif "每日" in title or "详细安排" in title:
            result["daily_plans"].extend(_parse_daily_plans(content))
        elif "景点" in title or "活动" in title:
            result["spots"].extend(_parse_spots(content))
        elif "住宿" in title:
            result["accommodation"] = _merge_text(result["accommodation"], content)
        elif "餐饮" in title or "美食" in title:
            result["food"].extend(_parse_food(content))
        elif "交通" in title:
            result["transport"] = _merge_text(result["transport"], content)
        elif "费用" in title:
            result["cost_table"].extend(_parse_cost_table(content))
        elif "提醒" in title or "预约" in title:
            result["tips"] = _merge_text(result["tips"], content)

    return result


def _merge_text(existing: str, new: str) -> str:
    """按出现顺序合并重复章节内容。"""
    parts = [part.strip() for part in (existing, new) if part and part.strip()]
    return "\n".join(parts)


def _split_sections(md: str) -> list[tuple[str, str]]:
    """按 ## 标题分割 Markdown。"""
    sections: list[tuple[str, str]] = []
    current_title = "intro"
    current_content: list[str] = []

    for line in md.split("\n"):
        if line.startswith("## "):
            if current_content:
                sections.append((current_title, "\n".join(current_content)))
            current_title = line.lstrip("#").strip()
            current_content = []
        elif line.startswith("# ") and not line.startswith("## "):
            # 一级标题也作为分割点
            if current_content:
                sections.append((current_title, "\n".join(current_content)))
            current_title = line.lstrip("#").strip()
            current_content = []
        else:
            current_content.append(line)

    if current_content:
        sections.append((current_title, "\n".join(current_content)))

    return sections


def _parse_daily_plans(content: str) -> list[dict[str, str]]:
    """解析每日安排。"""
    days: list[dict[str, str]] = []
    current_day: dict[str, str] = {}

    for line in content.split("\n"):
        line = line.strip()
        if not line:
            continue

        # 匹配 "Day 1" 或 "第一天" 或 "### 第X天" 等模式
        day_match = re.search(
            r"(?:Day\s*\d+|第[一二三四五六七八九十\d]+天|###\s*\d+)", line, re.IGNORECASE
        )
        if day_match or line.startswith("### "):
            if current_day:
                days.append(current_day)
            current_day = {"title": line.lstrip("#").strip(), "content": ""}
        elif current_day:
            current_day["content"] += line + "\n"

    if current_day:
        days.append(current_day)

    return days


def _parse_spots(content: str) -> list[dict[str, str]]:
    """解析景点列表。"""
    spots: list[dict[str, str]] = []
    current_spot: dict[str, str] = {}

    for line in content.split("\n"):
        line = line.strip()
        if not line:
            continue

        # 匹配景点标题（### 开头或 **名称** 格式）
        if line.startswith("### ") or (line.startswith("**") and line.endswith("**")):
            if current_spot:
                spots.append(current_spot)
            current_spot = {"name": line.lstrip("#").strip("*").strip(), "detail": ""}
        elif current_spot:
            current_spot["detail"] += line + "\n"

    if current_spot:
        spots.append(current_spot)

    return spots


def _parse_food(content: str) -> list[dict[str, str]]:
    """解析餐饮推荐。"""
    foods: list[dict[str, str]] = []
    current_food: dict[str, str] = {}

    for line in content.split("\n"):
        line = line.strip()
        if not line:
            continue

        if line.startswith("### ") or (line.startswith("**") and "**" in line[2:]):
            if current_food:
                foods.append(current_food)
            name = line.lstrip("#").strip("*").strip()
            current_food = {"name": name, "detail": ""}
        elif current_food:
            current_food["detail"] += line + "\n"

    if current_food:
        foods.append(current_food)

    return foods


def _parse_cost_table(content: str) -> list[dict[str, str]]:
    """解析费用估算表格。"""
    rows: list[dict[str, str]] = []
    lines = content.split("\n")
    headers: list[str] = []

    for line in lines:
        line = line.strip()
        if not line or line.startswith("---") or line.startswith("==="):
            continue

        # 解析 Markdown 表格行
        if "|" in line:
            cells = [c.strip() for c in line.split("|") if c.strip()]
            if cells and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
                continue
            if not headers:
                headers = cells
            elif len(cells) >= 2:
                row: dict[str, str] = {}
                for i, cell in enumerate(cells):
                    key = headers[i] if i < len(headers) else f"col_{i}"
                    row[key] = cell
                rows.append(row)

    return rows
