# RAG-Assistant · 本地知识库问答实施指南

首版是本机运行的纯后端服务。通过命令行和 REST API 导入文档、提问、查看引用；PostgreSQL、对象存储、LiteLLM 和 Nacos 都可运行在本机。原笔记继续在 RAG-Document 中编辑和授权，Assistant 通过用户授权的 HTTPS API 读取，不直连笔记站数据库。

**[从一个问答例子开始 →](docs/00-start/example.md)**　也可以直接进入 [第 0 步](docs/01-setup/00-workspace.md)。

这是开发计划。每篇只讲一个主题，读完可点页末的「下一步」。动手时按各页验收条件检查，通过后再勾选，记录提交号、环境、测试结果和遗留问题。只有明确标为“已有”的笔记接口现在可以对接。

## 阅读路线

保留原步骤编号。首版完成第 0–2 步和本机 Nacos 配置后，再做第 3–8 步，随后做联合验收和第 12 步。Nacos 是基础环境补充，不改变原有步骤编号。第 9–11 步及前端留到后续。

### 入门 · 看懂一次问答

- [一个问答例子](docs/00-start/example.md)
- [架构与组件分工](docs/00-start/architecture.md)

### 基础环境 · 让存储和模型可用

- [0 · 项目与机器配置](docs/01-setup/00-workspace.md)
- [1 · PostgreSQL 与 MinIO](docs/01-setup/01-storage.md)
- [2 · LiteLLM 自建网关](docs/01-setup/02-litellm.md)
- [Nacos · Skills 与运行配置管理](docs/01-setup/nacos-skills.md)

### 核心问答 · 从文件到可核对的答案

- [3 · 身份、权限和数据表](docs/02-rag/03-access.md)
- [4 · 文档切分与向量入库](docs/02-rag/04-ingestion.md)
- [5 · LangGraph 问答与引用](docs/02-rag/05-graph.md)

### 后端服务 · 调用、排查和文件解析

- [6 · REST API 与命令行](docs/03-service/06-api.md)
- [7 · Langfuse 观测](docs/03-service/07-langfuse.md)
- [8 · OpenSandbox 文件解析](docs/03-service/08-sandbox.md)

### 首版验收 · 确认能长期运行

- [五项技术联合验收](docs/04-release/checklist.md)
- [12 · 评测、部署与恢复](docs/04-release/12-operations.md)

### 后续扩展 · 按需接入

- [9 · 飞书机器人](docs/05-extensions/09-feishu.md)
- [10 · 只读连接笔记站](docs/05-extensions/10-notes.md)
- [11 · 文档同步](docs/05-extensions/11-sync.md)
- [网站与独立前端](docs/05-extensions/frontend.md)

## 第一次动手清单

- [ ] 记录本机资源，确认模型是否必须完全离线，确定测试用聊天和向量模型。
- [ ] 建立 Compose 核心服务和数据库迁移，验证 PostgreSQL、Milvus、LiteLLM 与 Nacos 的持久化和本机访问。
- [ ] 用 LiteLLM 发出一条聊天请求和一条向量请求，记下维度。
- [ ] 用本机 Nacos 发布并读取一个版本化 Skill 配置，确认未注册实现不会被执行。
- [ ] 导入《差旅办法》，先看检索排名，再接生成和引用。
- [ ] 用 A、B 两账号验证 7 天改 5 天、无证据拒答和撤权。
- [ ] 保存第一份评测结果，然后按第 6–8 步完成后端并执行第 12 步验收。

**首版交付标准**　完成第 0–8 步、本机 Nacos 配置和第 12 步适用的验收，保留[五项技术的联合验收](docs/04-release/checklist.md)记录。全程可用命令行完成，无需启动业务前端。Nacos 暂用于本机配置管理，不作为公网服务发布。
