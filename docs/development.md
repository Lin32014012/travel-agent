# 开发指南

## 环境要求

- Python 3.10–3.12（CI 覆盖 3.10 和 3.12）
- Git
- 可选：Docker Desktop 或兼容的 Docker Engine

建议始终使用独立虚拟环境，避免系统 Python 中的包冲突。

## 安装

```bash
python -m venv .venv
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

复制 `.env.example` 为 `.env`，填写自己的服务密钥。测试套件会注入假密钥并 mock 第三方 API，不会消耗真实额度。

## 依赖分层

- `requirements-core.txt`：Agent、Tools 与外部 API 客户端。
- `requirements-api.txt`：在核心依赖上增加 FastAPI、Uvicorn、SQLAlchemy。
- `requirements.txt`：在 API 依赖上增加 PySide6 桌面客户端。
- `requirements-dev.txt`：在完整应用上增加测试、格式、类型和安全审计工具。

新增包时请放入最小适用层级，避免 Docker API 镜像安装桌面依赖。

## 常用命令

```bash
# 自动格式化
black .
ruff check --fix .

# 提交前检查
black --check .
ruff check .
mypy
pytest -q

# 依赖漏洞检查
pip-audit -r requirements-api.txt

# 辅助死代码扫描（结果需人工确认）
vulture agent api config models services tools --min-confidence 80
```

`vulture` 的结果可能包含框架回调、LangChain 工具或导出符号等误报，不应未经确认自动删除。

## 测试约定

- Tool 测试 mock HTTP 客户端或第三方 SDK。
- Agent 测试使用假 LLM 响应，覆盖工具预算、重试和完整性校验。
- API 测试覆盖 Pydantic 校验、500/502 异常和 SQLite 内存数据库读写。
- 配置测试在隔离子进程中运行，确保不读取开发者的真实密钥。
- 任何新增外部 API 都必须提供无需真实 Key 的测试。

## 添加 Tool

1. 在 `tools/` 中实现边界清晰、参数可校验的 LangChain Tool。
2. 复用 `services/http_client.py` 的超时、重试和异常处理。
3. 输出稳定、可序列化的 JSON；不要把原始密钥、请求头或完整第三方错误响应返回给模型。
4. 在 `agent/travel_agent.py` 注册 Tool，并仅在必要时调整已有 Prompt。
5. 添加正常、异常和畸形第三方响应测试，再更新架构与 README。

## 数据库与迁移

开发环境默认使用 `data/travel.db`，该文件被 Git 忽略。当前项目没有迁移框架；若修改表结构，请提供兼容策略，正式引入 Alembic 前不要依赖手工修改他人的数据库。

## 发布检查

1. 更新 `CHANGELOG.md` 和版本号。
2. 在干净 Python 环境中安装依赖并执行全部质量命令。
3. 构建 Docker 镜像并验证 `/` 与 `/docs`。
4. 使用 `git status --ignored` 和密钥扫描确认 `.env`、数据库、日志、构建目录未进入提交。
5. 检查 README 中的限制、示例和仓库 URL，再创建版本标签。
