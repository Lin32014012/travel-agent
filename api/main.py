"""
FastAPI 应用入口。

启动命令：uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.settings import settings

from .database import init_db
from .routes import router

# 日志配置
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)],
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """应用生命周期：启动时初始化数据库。"""
    init_db()
    yield


app = FastAPI(
    title="旅游规划助手 API",
    description="基于 AI Agent 的全域旅游规划服务",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS：默认关闭，按环境变量显式开放可信来源
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_allowed_origins),
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)

# 注册路由
app.include_router(router)


@app.get("/")
def root():
    return {"message": "旅游规划助手 API", "docs": "/docs"}
