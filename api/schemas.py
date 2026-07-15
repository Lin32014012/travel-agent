"""
Pydantic 请求/响应模型。

定义 API 的数据结构。
"""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field, field_validator, model_validator


class PlanRequest(BaseModel):
    """旅游规划请求。"""

    device_id: str = Field(
        ...,
        min_length=8,
        max_length=128,
        pattern=r"^[A-Za-z0-9_-]+$",
        description="设备标识（匿名）",
    )
    destination: str = Field(
        ..., min_length=1, max_length=100, description="目的地", examples=["广州"]
    )
    start_date: date = Field(..., description="出发日期", examples=["2026-08-10"])
    end_date: date = Field(..., description="结束日期", examples=["2026-08-12"])
    travelers: int = Field(default=2, ge=1, le=20, description="出行人数")
    budget: str = Field(default="", max_length=200, description="预算", examples=["每人2500元"])
    interests: str = Field(
        default="", max_length=500, description="兴趣标签", examples=["美食,文化,夜景"]
    )
    preferences: str = Field(
        default="", max_length=2000, description="其他偏好", examples=["舒适型酒店,靠近地铁"]
    )

    @field_validator("destination", "budget", "interests", "preferences", mode="before")
    @classmethod
    def strip_text(_cls, value: str) -> str:
        return value.strip() if isinstance(value, str) else value

    @model_validator(mode="after")
    def validate_date_order(self):
        if self.end_date < self.start_date:
            raise ValueError("结束日期不能早于开始日期")
        return self


class PlanResponse(BaseModel):
    """旅游规划响应。"""

    id: int
    destination: str
    start_date: str
    end_date: str
    result_markdown: str  # Agent 原始 Markdown
    result_structured: dict  # 解析后的结构化数据
    created_at: str


class PlanSummary(BaseModel):
    """规划摘要（列表用）。"""

    id: int
    destination: str
    start_date: str
    end_date: str
    travelers: int
    created_at: str


class PlanListResponse(BaseModel):
    """历史规划列表响应。"""

    plans: list[PlanSummary]
    total: int
