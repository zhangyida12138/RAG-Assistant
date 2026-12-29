# 3 · 身份、权限和数据表

[实施指南](../../README.md) / 核心问答 · 从文件到可核对的答案

**本节目标**　确定谁能读取哪些资料，再开始建索引。

首版由本机管理员通过 CLI 创建访问主体并签发独立、可撤销、有期限的 API 令牌。服务端仅存令牌摘要及关联主体、权限和有效期，客户端从受保护的凭证存储读取。每次请求通过 Authorization 请求头验证令牌并检查主体状态。该令牌仅用于 RAG-Assistant，与笔记站 OAuth 凭证分开。无需自建注册登录页面。准备 A、B 两个测试身份，后续将飞书身份映射到对应主体。

| 表 | 关键字段或约束 | 用途 |
| --- | --- | --- |
| users、identities | user_id、tenant_id、provider、外部身份唯一键、状态 | 本地用户与飞书身份绑定 |
| knowledge_bases、members | kb_id、user_id、role、渠道开关 | 所有者管理，编辑者上传修改，阅读者查询 |
| documents | id、kb_id、source、connection_id、external_id、active_revision、status | 稳定文档 ID，外部文档按连接和来源 ID 去重 |
| revisions | doc_id、revision_id、source_version、hash、object_key、parser_version | 每次修改独立记录，可定位原件 |
| chunks | chunk_id、revision_id、ordinal、heading、page、text、index_profile | PostgreSQL 保留出处，Milvus 按 chunk_id 关联向量 |
| jobs | type、dedup_key、attempts、lease_until、next_run、status | 防止重复执行，进程崩溃后接管 |
| connections、sync_runs | user_id、授权范围、凭证引用、cursor、last_success | 管理笔记授权、同步和失效 |
| requests、citations、feedback | request_id、user_id、channel、revision_id、chunk_id、评分 | 追查回答和引用，默认不长期保存原始问答 |

- [ ] 用迁移创建外键、唯一约束及成员、任务和版本索引。所有业务查询从认证结果推导用户与租户。客户端提交的知识库 ID 只是筛选条件。先限定有效成员、可用渠道、未删除文档和当前版本，再排序取前 K。外部资料还要验证连接归属与源站权限。
- [ ] 列表、预览、原件、引用、历史和后台任务共用授权逻辑。禁止按裸对象键下载。停用账号先使令牌和绑定失效。首版关掉跨用户答案缓存和长期对话记忆，以免撤权后旧上下文泄露。
- [ ] 验收：A 上传，B 猜中 ID 或替换 kb_id 也无法查到标题、片段或文件。给 B 阅读权后可问不可改，移除后再次请求旧引用失败。

---

[上一步 · 2 · LiteLLM 自建网关](../01-setup/02-litellm.md)　|　[返回目录](../../README.md)　|　[下一步 · 4 · 文档切分与向量入库](../02-rag/04-ingestion.md)
