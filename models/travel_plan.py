"""旅游规划数据模型。"""

from datetime import datetime

from sqlalchemy import String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TravelPlan(Base):
    """旅游规划记录。"""

    __tablename__ = "travel_plans"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    device_id: Mapped[str] = mapped_column(String(128), index=True)
    destination: Mapped[str] = mapped_column(String(100))
    start_date: Mapped[str | None] = mapped_column(String(20), nullable=True)
    end_date: Mapped[str | None] = mapped_column(String(20), nullable=True)
    travelers: Mapped[int | None] = mapped_column(default=1, nullable=True)
    budget: Mapped[str | None] = mapped_column(String(50), nullable=True)
    interests: Mapped[str | None] = mapped_column(Text, nullable=True)
    preferences: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_json: Mapped[str | None] = mapped_column(Text, nullable=True)  # 原始请求 JSON
    result_markdown: Mapped[str | None] = mapped_column(Text, nullable=True)  # Agent 返回 Markdown
    result_json: Mapped[str | None] = mapped_column(Text, nullable=True)  # 解析后的结构化 JSON
    created_at: Mapped[datetime] = mapped_column(default=datetime.now)
