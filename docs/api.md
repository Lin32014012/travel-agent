# API 文档

启动服务后访问：

- Swagger UI：`http://127.0.0.1:8000/docs`
- OpenAPI JSON：`http://127.0.0.1:8000/openapi.json`

默认地址为 `http://127.0.0.1:8000`，所有旅行接口前缀为 `/api/travel`。

## 健康与入口

### `GET /`

响应示例：

```json
{
  "message": "旅游规划助手 API",
  "docs": "/docs"
}
```

## 创建旅行方案

### `POST /api/travel/plan`

请求体：

```json
{
  "device_id": "demo_device_001",
  "destination": "广州",
  "start_date": "2026-08-10",
  "end_date": "2026-08-12",
  "travelers": 2,
  "budget": "每人 2500 元",
  "interests": "岭南文化、粤菜、城市夜景",
  "preferences": "公共交通优先，住宿靠近地铁"
}
```

字段约束：

| 字段 | 必需 | 说明 |
| --- | --- | --- |
| `device_id` | 是 | 8–128 位字母、数字、下划线或连字符；仅作为匿名记录标识 |
| `destination` | 是 | 1–100 字符 |
| `start_date` | 是 | `YYYY-MM-DD`，不得晚于结束日期 |
| `end_date` | 是 | `YYYY-MM-DD` |
| `travelers` | 否 | 1–20，默认 2 |
| `budget` | 否 | 最多 200 字符 |
| `interests` | 否 | 最多 500 字符 |
| `preferences` | 否 | 最多 2000 字符 |

成功响应包含记录 ID、旅行信息、Agent 原始 Markdown、解析后的结构和创建时间。规划通常需要调用外部服务，响应时间可能明显长于普通 API。

主要错误：

| 状态码 | 含义 |
| --- | --- |
| `422` | 请求字段或日期顺序不合法 |
| `500` | LLM、网络或其他 Agent 调用异常 |
| `502` | 模型未能在修复后生成完整方案 |

## 历史记录

### `GET /api/travel/history?device_id=demo_device_001`

返回该 `device_id` 的记录摘要和总数。

### `GET /api/travel/plan/{plan_id}?device_id=demo_device_001`

返回单条完整方案。记录不存在或不属于该 `device_id` 时返回 `404`。

### `DELETE /api/travel/plan/{plan_id}?device_id=demo_device_001`

删除一条记录。记录不存在或不属于该 `device_id` 时返回 `404`。

## 调用示例

```bash
curl -X POST http://127.0.0.1:8000/api/travel/plan \
  -H "Content-Type: application/json" \
  --data @examples/sample-request.json
```

> 目前没有用户认证、授权或速率限制。不要把服务直接暴露到公网；生产环境应在 API 前增加认证网关和反向代理。
