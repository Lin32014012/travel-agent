<p align="center">
  <img src="docs/assets/logo.svg" alt="全域旅游规划助手" width="720">
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white">
  <img alt="LangChain" src="https://img.shields.io/badge/LangChain-Agent-1C3C3C">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-green.svg">
</p>

# 全域旅游规划助手

一个基于 LLM Agent 的全域旅游规划助手。项目使用 LangChain 编排 Kimi OpenAI Compatible API，通过 Tool Calling 查询天气、地图 POI、路线和旅游信息，并自动生成结构完整的旅行方案。

项目同时提供命令行、FastAPI 和 PySide6 桌面客户端。当前仓库保留已有 Agent、Tools、Prompt 与 API 接入方式，并补齐测试、Docker、开发文档和 GitHub 协作配置，方便其他开发者 clone 后快速运行和扩展。

> 本项目用于旅行信息整理与行程建议，不提供支付、自动预订或价格担保。涉及开放时间、票价、酒店库存和天气的信息，出行前必须通过官方渠道再次确认。

## 功能

- AI 自动生成按天拆分的完整旅行方案
- 景点、餐厅和酒店类 POI 推荐
- OpenWeather 实时天气查询
- 高德地图地理编码、步行/驾车/公交路线规划
- Tavily 旅游资讯、酒店与当地活动信息搜索
- 预算、人数、日期、兴趣和个性化偏好输入
- 方案完整性检测与一次自动修复，避免只返回“继续查询”等中间话术
- SQLite 本地历史记录、查看与删除
- 命令行、FastAPI、Windows 桌面客户端和 Docker API 部署

酒店推荐目前来自高德 POI 与通用旅游搜索，不是实时酒店库存或报价接口；活动查询同样以搜索信息为主。

## 项目架构

```text
User
  ↓
CLI / PySide6 Desktop / HTTP Client
  ↓
FastAPI（桌面端与 HTTP 客户端）
  ↓
LangChain Travel Agent + Prompt
  ↓
Tools
  ├─ Amap：POI / Geocode / Route
  ├─ OpenWeather：Weather
  └─ Tavily：Travel / Hotel / Activity Search
  ↓
External APIs + SQLite History
```

详细数据流、安全边界和部署形态见 [系统架构文档](docs/architecture.md)。

## 技术栈

| 类别 | 技术 |
| --- | --- |
| 语言 | Python 3.10+ |
| Agent | LangChain、Tool Calling |
| LLM | Kimi（OpenAI Compatible API） |
| API | FastAPI、Uvicorn、Pydantic |
| 桌面端 | PySide6 |
| 数据库 | SQLite（PostgreSQL 为后续可选方向） |
| 地图 | 高德地图 Web API |
| 天气 | OpenWeather API |
| 搜索 | Tavily API |
| 工程化 | pytest、Black、Ruff、mypy、Docker、GitHub Actions |

Amadeus 酒店库存/报价接入尚未实现，列在后续规划中，不是当前运行所需依赖。

## 项目结构

```text
travel-agent/
├── agent/                  # Agent 循环、Prompt、完整方案校验
├── api/                    # FastAPI、请求模型、解析与数据库会话
├── config/                 # 环境变量配置
├── desktop_app/            # PySide6 桌面客户端
├── models/                 # SQLAlchemy 模型
├── services/               # HTTP 超时、重试与异常封装
├── tools/                  # 天气、地图、路线与搜索 Tools
├── tests/                  # mock 第三方 API 的自动化测试
├── docs/                   # 架构、API、开发文档
├── examples/               # 请求与输出示例
├── .github/                # CI、Issue 与 PR 模板
├── app.py                  # 命令行入口
├── start.py                # API + 桌面端一键启动
├── Dockerfile
├── docker-compose.yml
└── requirements*.txt       # 分层依赖
```

## 快速开始

### 1. 获取项目

```bash
git clone https://github.com/<your-name>/travel-agent.git
cd travel-agent
```

发布到自己的 GitHub 仓库后，请把示例地址中的 `<your-name>` 换成实际用户名或组织名。

### 2. 创建虚拟环境并安装依赖

Windows PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Linux/macOS：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

仅部署无界面 API 时，可安装更小的依赖集：

```bash
python -m pip install -r requirements-api.txt
```

### 3. 配置环境变量

Windows PowerShell：

```powershell
Copy-Item .env.example .env
```

Linux/macOS：

```bash
cp .env.example .env
```

编辑 `.env`：

```dotenv
TENCENT_MAAS_API_KEY=your_tencent_maas_api_key_here
TENCENT_MAAS_BASE_URL=https://tokenhub.tencentmaas.com/v1
MODEL_NAME=kimi-k2.7-code

AMAP_API_KEY=your_amap_api_key_here
OPENWEATHER_API_KEY=your_openweather_api_key_here
TAVILY_API_KEY=your_tavily_api_key_here
```

密钥用途：

- `TENCENT_MAAS_API_KEY`：Kimi OpenAI Compatible API
- `AMAP_API_KEY`：高德地图 Web 服务
- `OPENWEATHER_API_KEY`：天气服务
- `TAVILY_API_KEY`：旅游信息搜索

`.env` 已被 `.gitignore` 和 `.dockerignore` 排除。不要把真实密钥写入源码、Issue、日志或截图。

## 启动方式

### 命令行

```bash
python app.py
```

输入目的地、日期、人数、预算和兴趣，例如：

```text
请规划广州三日游，2026-08-10 出发，2 人，每人预算 2500 元，
喜欢岭南文化、粤菜和城市夜景，公共交通优先，行程不要太赶。
```

### FastAPI

```bash
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

启动后打开：

- API 文档：`http://127.0.0.1:8000/docs`
- 服务入口：`http://127.0.0.1:8000/`

完整接口说明见 [API 文档](docs/api.md)。

### Windows 桌面客户端

```powershell
python start.py
```

也可以双击 `启动.bat`。`start.py` 会在本机启动 API，等待健康检查通过后再打开桌面窗口。

### Docker Compose

先准备 `.env`，然后运行：

```bash
docker compose up --build
```

服务地址为 `http://127.0.0.1:8000`。默认只监听本机，SQLite 数据保存在 Docker 命名卷中。Docker 镜像只包含 API，不包含 PySide6 桌面端。

停止服务：

```bash
docker compose down
```

## 使用示例

请求文件位于 [examples/sample-request.json](examples/sample-request.json)：

```bash
curl -X POST http://127.0.0.1:8000/api/travel/plan \
  -H "Content-Type: application/json" \
  --data @examples/sample-request.json
```

典型输出会包含：

- 行程概览与住宿区域建议
- 每日早/中/晚安排
- 景点之间的交通方式
- 费用估算与预约提醒
- 天气、营业时间和第三方数据核实提示

完整格式示例见 [examples/sample-output.md](examples/sample-output.md)。

## API 概览

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| `GET` | `/` | 服务健康与文档入口 |
| `POST` | `/api/travel/plan` | 生成并保存旅行方案 |
| `GET` | `/api/travel/history` | 按 `device_id` 获取历史记录 |
| `GET` | `/api/travel/plan/{id}` | 获取单条方案 |
| `DELETE` | `/api/travel/plan/{id}` | 删除单条方案 |

`device_id` 只是匿名记录标识，不是身份认证。公开部署前必须增加认证、限流、HTTPS 和访问日志策略。

## 开发与测试

```bash
python -m pip install -r requirements-dev.txt
black --check .
ruff check .
mypy
pytest -q
```

测试不会调用真实第三方 API，也不需要真实 API Key。开发规范、依赖分层和发布检查见 [开发指南](docs/development.md)。

## 项目限制

- 第三方 API 的可用性、额度、内容和响应格式可能变化。
- 酒店信息主要来自地图 POI 和搜索，不提供实时库存、可订状态或价格保证。
- 活动、门票、开放时间和交通信息需要在官方渠道实时确认。
- LLM 可能产生遗漏或不准确内容；完整性检测只能降低短响应风险，不能保证事实绝对正确。
- SQLite 适合本地和单实例使用，不适合直接承载多实例高并发。
- 当前 API 没有账户体系、身份认证、速率限制和支付/自动预订能力。

## 后续规划

- 用户系统、认证、限流与配额管理
- 地图路线可视化与行程拖拽调整
- PostgreSQL 与异步任务队列
- Amadeus 等酒店实时库存/报价接口
- 移动端 App 与响应式 Web 前端
- 多语言与多币种支持
- 更强的来源引用、提示注入防护和结果评估

## 参与贡献

欢迎提交 Issue 和 Pull Request。请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md) 和 [SECURITY.md](SECURITY.md)，不要公开真实密钥或个人行程数据。

## License

本项目使用 [MIT License](LICENSE)。

## 推荐 GitHub Topics

`ai-agent` · `langchain` · `travel` · `llm` · `python` · `fastapi` · `tourism`
