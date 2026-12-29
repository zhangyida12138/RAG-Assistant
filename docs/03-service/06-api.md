# 6 · REST API 与命令行

[实施指南](../../README.md) / 后端服务 · 调用、排查和文件解析

**本节目标**　只用命令行走完一次上传、提问和读取引用。

CLI 调用与未来客户端相同的 REST API，避免维护两套业务逻辑。开发时可在回环地址使用 FastAPI 自带的接口文档调试。首版无需构建或部署业务前端。

`POST /api/v1/ask` 由业务 API 鉴权后调用 [Aegra 上的问答图](../02-rag/05a-aegra.md)。只返回校验后的答案和引用，禁止透传内部图状态。Aegra 不可用时返回 503，等待超时返回 504，均与资料不足的正常拒答区分。

| 操作 | 拟建接口 | 预期结果 |
| --- | --- | --- |
| 查看可用知识库 | `GET /api/v1/kbs` | 只返回当前身份可读范围 |
| 上传文档 | `POST /api/v1/kbs/{id}/documents` | multipart 文件上传，202 返回任务号和文档 ID |
| 查进度、重试 | `GET /api/v1/jobs/{id}`、`POST /api/v1/jobs/{id}/retry` | 轮询到终态，失败时返回原因和是否可重试 |
| 替换、删除 | `PUT /api/v1/documents/{id}`、`DELETE /api/v1/documents/{id}` | 新建版本或停用，后续任务可追踪 |
| 提问、查出处 | `POST /api/v1/ask`、`GET /sources/{id}` | 返回第 5 步的 JSON，带凭证读取引用对应的文本和位置 |
| 提交反馈 | `POST /api/v1/feedback` | 只允许给自己的请求评分 |

- [ ] 用 A 的令牌依次上传、查询任务、提问、读取引用、替换和删除。用 B 的令牌访问同一资源，确认越权请求不会返回内容。撤销 A 的令牌后重试应返回 401。命令行输出和日志不能打印令牌。

---

[上一步 · 5A · 用 Aegra 部署 Agent](../02-rag/05a-aegra.md)　|　[返回目录](../../README.md)　|　[下一步 · 7 · Langfuse 观测](../03-service/07-langfuse.md)
