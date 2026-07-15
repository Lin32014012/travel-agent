## 变更说明

请简要说明问题、方案和用户可见影响。

## 测试

- [ ] `black --check .`
- [ ] `ruff check .`
- [ ] `mypy`
- [ ] `pytest -q`
- [ ] 如涉及部署，已验证 Docker 构建与健康检查

## 安全与兼容性

- [ ] 未提交 `.env`、API Key、数据库、日志或构建产物
- [ ] 第三方 API 测试使用 mock
- [ ] 保持 Agent、Tools、Prompt 和现有 API 兼容，或已说明不兼容项
- [ ] 已更新相关文档和 `CHANGELOG.md`
