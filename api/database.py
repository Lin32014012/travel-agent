"""
数据库连接与会话管理。

使用 SQLite，MVP 阶段轻量无依赖。
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models.travel_plan import Base
from runtime_paths import database_path

# 数据库文件路径
DB_PATH = database_path()
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(f"sqlite:///{DB_PATH}", echo=False)
SessionLocal = sessionmaker(bind=engine)


def init_db():
    """初始化数据库，创建所有表。"""
    Base.metadata.create_all(engine)


def get_db():
    """获取数据库会话（用于 FastAPI 依赖注入）。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
