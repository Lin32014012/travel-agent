"""
API 路由定义。

封装已有 Agent 为 HTTP 接口。
"""

from __future__ import annotations

import json
import logging
from concurrent.futures import ThreadPoolExecutor

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from agent.travel_agent import IncompletePlanError, run_travel_agent
from models.travel_plan import TravelPlan

from .database import get_db
from .parser import parse_travel_markdown
from .schemas import PlanListResponse, PlanRequest, PlanResponse, PlanSummary

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/travel", tags=["travel"])

# 线程池：Agent 调用是同步阻塞的，用线程池避免阻塞事件循环
_executor = ThreadPoolExecutor(max_workers=4)


def _build_user_request(req: PlanRequest) -> str:
    """将结构化请求组装为 Agent 的自然语言输入。"""
    parts = [f"请规划{req.destination}旅游。"]
    parts.append(f"出发日期：{req.start_date.isoformat()}，结束日期：{req.end_date.isoformat()}。")
    parts.append(f"出行人数：{req.travelers}人。")
    if req.budget:
        parts.append(f"预算：{req.budget}。")
    if req.interests:
        parts.append(f"兴趣偏好：{req.interests}。")
    if req.preferences:
        parts.append(f"其他要求：{req.preferences}。")
    return "\n".join(parts)


@router.post("/plan", response_model=PlanResponse)
def create_plan(req: PlanRequest, db: Session = Depends(get_db)):
    """
    提交旅游规划请求。

    调用已有 Agent 生成方案，解析为结构化数据后返回并保存。
    """
    user_request = _build_user_request(req)
    logger.info("收到规划请求: %s -> %s", req.destination, req.device_id[:8])

    # 调用 Agent（同步阻塞，放线程池）
    future = _executor.submit(run_travel_agent, user_request)
    try:
        result_markdown = future.result(timeout=300)  # 最多等 5 分钟
    except IncompletePlanError as exc:
        logger.warning("Agent 返回不完整方案: %s", exc)
        raise HTTPException(status_code=502, detail="AI 未能生成完整旅行方案，请重试") from exc
    except Exception as exc:
        logger.exception("Agent 调用失败")
        raise HTTPException(status_code=500, detail="AI 服务调用失败，请稍后重试") from exc

    # 解析 Markdown 为结构化数据
    result_structured = parse_travel_markdown(result_markdown)

    # 保存到数据库
    plan = TravelPlan(
        device_id=req.device_id,
        destination=req.destination,
        start_date=req.start_date.isoformat(),
        end_date=req.end_date.isoformat(),
        travelers=req.travelers,
        budget=req.budget,
        interests=req.interests,
        preferences=req.preferences,
        request_json=json.dumps(req.model_dump(mode="json"), ensure_ascii=False),
        result_markdown=result_markdown,
        result_json=json.dumps(result_structured, ensure_ascii=False),
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)

    return PlanResponse(
        id=plan.id,
        destination=plan.destination,
        start_date=plan.start_date or "",
        end_date=plan.end_date or "",
        result_markdown=plan.result_markdown or "",
        result_structured=result_structured,
        created_at=plan.created_at.strftime("%Y-%m-%d %H:%M:%S"),
    )


@router.get("/history", response_model=PlanListResponse)
def get_history(device_id: str, db: Session = Depends(get_db)):
    """获取设备的历史规划列表。"""
    plans = (
        db.query(TravelPlan)
        .filter(TravelPlan.device_id == device_id)
        .order_by(TravelPlan.created_at.desc())
        .all()
    )

    summaries = [
        PlanSummary(
            id=p.id,
            destination=p.destination,
            start_date=p.start_date or "",
            end_date=p.end_date or "",
            travelers=p.travelers or 1,
            created_at=p.created_at.strftime("%Y-%m-%d %H:%M:%S") if p.created_at else "",
        )
        for p in plans
    ]

    return PlanListResponse(plans=summaries, total=len(summaries))


@router.get("/plan/{plan_id}", response_model=PlanResponse)
def get_plan(plan_id: int, device_id: str, db: Session = Depends(get_db)):
    """获取单个规划详情。"""
    plan = (
        db.query(TravelPlan)
        .filter(
            TravelPlan.id == plan_id,
            TravelPlan.device_id == device_id,
        )
        .first()
    )
    if not plan:
        raise HTTPException(status_code=404, detail="规划不存在")

    result_structured = {}
    if plan.result_json:
        try:
            result_structured = json.loads(plan.result_json)
        except json.JSONDecodeError:
            pass

    return PlanResponse(
        id=plan.id,
        destination=plan.destination,
        start_date=plan.start_date or "",
        end_date=plan.end_date or "",
        result_markdown=plan.result_markdown or "",
        result_structured=result_structured,
        created_at=plan.created_at.strftime("%Y-%m-%d %H:%M:%S") if plan.created_at else "",
    )


@router.delete("/plan/{plan_id}")
def delete_plan(plan_id: int, device_id: str, db: Session = Depends(get_db)):
    """删除规划。"""
    plan = (
        db.query(TravelPlan)
        .filter(
            TravelPlan.id == plan_id,
            TravelPlan.device_id == device_id,
        )
        .first()
    )
    if not plan:
        raise HTTPException(status_code=404, detail="规划不存在")

    db.delete(plan)
    db.commit()
    return {"message": "已删除", "id": plan_id}
