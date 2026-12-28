# 1 · PostgreSQL 与 MinIO

[实施指南](../../README.md) / 基础环境 · 让存储和模型可用

**本节目标**　保存一份私有文件，重启后仍能完整读回。

1. 用 Compose 项目名 `rag-assistant`。给数据库、对象存储、应用各建持久卷或配置目录。数据库仅在后端网络可达。开发期端口绑定回环地址，先检查是否与笔记站冲突。
2. 业务库 `rag` 运行迁移，执行 `CREATE EXTENSION IF NOT EXISTS vector;`。迁移账号和运行账号分开。另给 LiteLLM 建独立库和角色，避免组件升级改到业务表。
3. [MinIO 上游仓库](https://github.com/minio/minio)已归档。按需求保留 MinIO，但把来源、构建提交、镜像摘要、漏洞检查和后续维护责任写进部署记录。只用可核验的构建，禁止公网暴露。没有可接受的维护方案时先用测试资料验证，真实资料上线前解决维护问题。把读写封装为 S3 存储接口，方便迁移。
4. 初始化私有桶 `rag-files` 和临时桶 `rag-tmp`。对象键使用 `tenant/kb/document/revision/original`，避免文件名碰撞。API 按权限代理下载，Worker 只操作任务关联对象，临时文件设过期规则。管理凭证只用于初始化。
5. 规划后续服务名。以下命令在编写对应 Compose 配置后使用，各可选组件可以单独停掉。

~~~sh
docker compose -p rag-assistant config --quiet
docker compose -p rag-assistant up -d db minio
docker compose -p rag-assistant ps
docker compose -p rag-assistant stats --no-stream
~~~

- [ ] 验收：写入一个带中文的测试文件，读回比对摘要。匿名下载失败。重建容器后文件和数据库记录仍在。删除临时对象不会影响原件。

---

[上一步 · 0 · 项目与机器配置](../01-setup/00-workspace.md)　|　[返回目录](../../README.md)　|　[下一步 · 2 · LiteLLM 自建网关](../01-setup/02-litellm.md)
