# 7 · Langfuse 观测

[实施指南](../../README.md) / 后端服务 · 调用、排查和文件解析

**本节目标**　按请求号定位一次慢查询，并检查追踪是否泄露正文。

从第 3 步就传递 request_id，在本步接入[官方自托管 Compose](https://langfuse.com/self-hosting/deployment/docker-compose)。固定发布版本，按该版本清单部署 Web、Worker、PostgreSQL、ClickHouse、Redis、对象存储及所需网关。与业务栈分项目、网络和卷，核对端口和内存。业务模型统一走 LiteLLM。观测栈内部依赖按官方配置保留。

1. 在本地 Langfuse 创建项目，后端配置其地址和项目密钥。先手动记录各节点耗时、匿名用户标识、请求号、模型别名、版本、候选数量、token 用量、拒答原因和错误类别。
2. 一次问题对应一条 trace，每个节点对应一个 span。参考 [LangChain 回调](https://langfuse.com/integrations/frameworks/langchain) 接入，先用假数据确认 SDK 不会上传完整输入输出。无法保证脱敏时仅发白名单字段。避免同时启用网关和应用重复记录同一次生成。
3. 将接口反馈关联到 trace。查错按顺序看：任务成功了吗？目标段落进候选了吗？排序后还在吗？生成时引用正确吗？分别修复解析、检索、排序或提示词，每次只换一个变量。
4. 设置采样和保留期，限制观测后台访问。异步发送，队列满时丢弃追踪并计数。禁止记录密钥、OAuth code、原始文档、飞书身份、完整问题和回答。

- [ ] 验收：按请求号定位一次故意制造的超时。用唯一测试字符串检查追踪、代理日志和错误堆栈没有原文。停掉 Langfuse 后仍可提问。

---

[上一步 · 6 · REST API 与命令行](../03-service/06-api.md)　|　[返回目录](../../README.md)　|　[下一步 · 8 · OpenSandbox 文件解析](../03-service/08-sandbox.md)
