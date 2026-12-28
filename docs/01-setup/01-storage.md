# 1 · PostgreSQL 与 Milvus

[实施指南](../../README.md) / 基础环境 · 让存储和模型可用

**本节目标**　启动关系数据库和向量数据库，理解它们各自保存的数据及本机端口边界。

1. 用 Compose 项目名 `rag-assistant`。PostgreSQL 数据卷、Milvus 数据卷、Nacos 数据卷分别持久化。宿主机端口只绑定 `127.0.0.1`；Compose 内的进程通过服务名互连。
2. PostgreSQL 只保存 Assistant 关系数据和 LiteLLM 网关数据，分别使用 `rag`、`litellm` 数据库及各自账号。此方案不安装 pgvector。
3. Milvus 以 standalone 模式运行，并带有自己的 etcd 元数据服务和 MinIO 对象存储依赖。Milvus 的 MinIO 只给 Milvus 保存索引数据使用，不作为用户上传原件的桶。
4. 原件存储接口和私有文件桶属于后续应用功能。需要存用户文件时，另行配置隔离的 S3 存储及 `rag-files`、`rag-tmp` 桶；不要复用 Milvus 内部 MinIO 凭证或直接将它暴露给 API 用户。
5. 先规划 LiteLLM、Nacos、PostgreSQL 和 Milvus 的本机端口，确认不与笔记站及其他服务冲突。容器数据目录不可放进 Git。

首次启动前，在本机 `.env` 中填入 `.env.example` 列出的随机凭证；如果已有 `.env`，只补齐缺少项，不要覆盖已有值。LiteLLM 模型稍后在管理页面中添加，不需要写入 `config.yaml`。

~~~sh
docker compose -p rag-assistant config --quiet
docker compose -p rag-assistant up -d postgres litellm nacos milvus
docker compose -p rag-assistant ps
docker compose -p rag-assistant stats --no-stream
~~~

- [ ] 验收：PostgreSQL 中确认 `rag` 与 `litellm` 数据库分别由独立账号访问；Milvus 可连接并创建、查询一条测试向量；重启容器后关系数据、向量和服务配置仍在。确认 PostgreSQL、Milvus、Nacos 和 LiteLLM 端口只监听本机回环。

---

[上一步 · 0 · 项目与机器配置](../01-setup/00-workspace.md)　|　[返回目录](../../README.md)　|　[下一步 · 2 · LiteLLM 自建网关](../01-setup/02-litellm.md)
