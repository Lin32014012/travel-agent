# 系统架构

## 总览

全域旅游规划助手采用“入口层—API/Agent—工具—外部服务”的分层结构。命令行可直接调用 Agent，桌面客户端通过本地 FastAPI 调用同一套业务能力，Docker 镜像仅运行 API 服务。

```mermaid
flowchart TD
    U["用户"] --> CLI["命令行 app.py"]
    U --> GUI["PySide6 桌面客户端"]
    U --> HTTP["HTTP 客户端"]
    GUI --> API["FastAPI"]
    HTTP --> API
    CLI --> AGENT["LangChain Travel Agent"]
    API --> AGENT
    AGENT --> PROMPT["系统 Prompt 与完整性约束"]
    AGENT --> TOOLS["Tool Calling"]
    TOOLS --> AMAP["高德地图：POI / 地理编码 / 路线"]
    TOOLS --> WEATHER["OpenWeather：天气"]
    TOOLS --> SEARCH["Tavily：旅游 / 酒店 / 活动信息搜索"]
    AGENT --> KIMI["Kimi OpenAI Compatible API"]
    API --> DB[("SQLite 历史记录")]
```

## 目录职责

| 路径 | 职责 |
| --- | --- |
| `agent/` | Agent 循环、工具调度、完整方案检查与 Prompt |
| `tools/` | 高德、OpenWeather、Tavily 的 LangChain 工具封装 |
| `services/` | 带超时、重试和统一异常的 HTTP 客户端 |
| `api/` | FastAPI 路由、请求模型、Markdown 解析和数据库会话 |
| `models/` | SQLAlchemy 数据模型 |
| `config/` | 从环境变量加载配置并校验必需密钥 |
| `desktop_app/` | PySide6 桌面界面和 API 调用线程 |
| `tests/` | 无真实 API Key 的单元与接口测试 |

## 一次规划请求的数据流

1. 客户端提交目的地、日期、人数、预算和兴趣。
2. API 使用 Pydantic 校验输入，并将结构化数据转换为自然语言需求。
3. Agent 将用户需求与已有 Prompt 发送给 Kimi；模型按需要调用天气、地图、路线或搜索工具。
4. 工具通过统一 HTTP 客户端访问第三方 API，并把 JSON 结果返回 Agent。
5. Agent 在工具调用预算内生成最终 Markdown；过短或仍要求继续查询的响应会触发一次修复，仍不完整则返回明确异常。
6. API 解析 Markdown、保存 SQLite 记录并返回原文与结构化结果。

## 安全边界

- 密钥只从环境变量或本地 `.env` 读取，不进入镜像和 Git 跟踪范围。
- CORS 默认关闭，只有 `CORS_ALLOWED_ORIGINS` 中显式列出的来源可跨域访问。
- `device_id` 仅用于区分匿名本地历史记录，不是身份认证机制。
- 外部搜索内容是不可信输入；生产部署应进一步加入提示注入防护、输出审查、限流和访问控制。
- 默认 Docker Compose 仅绑定 `127.0.0.1`。若公开到互联网，必须在反向代理层增加 HTTPS、认证、限流和审计。

## 部署形态

- 本地命令行：适合调试 Agent 和 Prompt。
- 本地桌面端：`start.py` 同时启动 API 与 PySide6 客户端。
- Docker API：适合无界面部署和其他前端集成；SQLite 数据保存在命名卷中。

当前实现使用 SQLite。多实例或高并发场景可在不改变 Agent/Tools 的前提下，将数据库层替换为 PostgreSQL，并增加任务队列处理耗时规划请求。
