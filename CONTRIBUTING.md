# 参与贡献

感谢你愿意改进全域旅游规划助手。提交代码前，请先阅读本说明。

## 提交 Issue

- 缺陷请使用 Bug Report 模板，并提供操作系统、Python 版本、复现步骤和脱敏日志。
- 功能建议请说明使用场景、预期行为以及可能影响的模块。
- 不要在 Issue、截图或日志中提交 API Key、访问令牌、数据库文件或个人行程数据。
- 安全问题请按 [SECURITY.md](SECURITY.md) 私下报告。

## 本地开发

```bash
git clone https://github.com/<your-name>/travel-agent.git
cd travel-agent
python -m venv .venv
```

Windows PowerShell：

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Linux/macOS：

```bash
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env.example .env
```

第三方 API 必须在测试中使用 mock，不得依赖维护者或贡献者的真实密钥。

## 代码质量

提交 Pull Request 前请运行：

```bash
black --check .
ruff check .
mypy
pytest -q
```

需要自动格式化时运行 `black .` 和 `ruff check --fix .`。

## Pull Request

1. 从最新主分支创建小而聚焦的功能分支。
2. 保留现有 Agent、Tools、Prompt 和外部 API 的兼容性，重大行为变更应先创建 Issue 讨论。
3. 为新增行为补充测试和文档，并在 `CHANGELOG.md` 的 `Unreleased` 中记录用户可见变化。
4. 填写 PR 模板中的测试结果、安全检查和兼容性说明。
5. 确保 CI 通过后再请求评审。

提交信息建议使用简洁的祈使句，例如 `fix: handle incomplete agent response`。
