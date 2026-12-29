# RAG-Assistant · 本地知识库问答

RAG-Assistant 计划提供命令行和 REST API，支持导入文档、提问和核对引用。笔记仍在 RAG-Document 中编辑和授权，后续通过用户授权的 HTTPS API 读取。

**当前进度**　仓库已有 Docker Compose 配置、数据库初始化脚本、LiteLLM 配置和 Python 包骨架。文档导入、检索、问答和 API 仍待实现。可先读[问答示例](docs/00-start/example.md)了解预期效果。

## 代码结构

[Python 源码](src/rag_assistant/)按服务层、业务层、基础设施层组织。计划由 API 接收请求，Worker 执行导入，自托管 Aegra 运行 LangGraph Agent，不部署 LangGraph Agent Server。业务层负责问答、检索和导入，基础设施层封装模型和存储客户端。详见[架构与调用路径](docs/00-start/architecture.md)和[目录说明](docs/01-setup/00-workspace.md)。

在仓库根目录用 Python 3.14 运行 `python -m unittest discover -s tests` 检查分层依赖，无需启动容器。

## 检查本地环境

在仓库根目录使用 Docker Compose 检查配置并列出服务。以下命令不会启动容器。

```sh
docker compose --env-file .env.example config --quiet
docker compose --env-file .env.example config --services
```

首次启动前，若本机还没有 `.env`，请复制 `.env.example` 为 `.env`，按注释替换示例口令和密钥。已有配置请保留。按[存储指南](docs/01-setup/01-storage.md)启动 PostgreSQL、Milvus、LiteLLM 和 Nacos。Milvus 内部使用的 MinIO 仅保存索引相关数据。

## 阅读路线

首版按第 0–2 步、本机 Nacos 配置、第 3–8 步、联合验收和第 12 步推进。验收通过后再勾选，记录提交号、环境、测试结果和遗留问题。第 13 步和扩展章节按需实施。

### 入门 · 看懂一次问答

- [一个问答例子](docs/00-start/example.md)
- [架构与组件分工](docs/00-start/architecture.md)

### 基础环境 · 让存储和模型可用

- [0 · 项目与机器配置](docs/01-setup/00-workspace.md)
- [1 · PostgreSQL 与 Milvus](docs/01-setup/01-storage.md)
- [2 · LiteLLM 自建网关](docs/01-setup/02-litellm.md)
- [Nacos · Skills 与运行配置管理](docs/01-setup/nacos-skills.md)
- [动手实现 · Nacos 强类型配置与字段迁移](docs/01-setup/nacos-schema-guide.md)

### 核心问答 · 从文件到可核对的答案

- [3 · 身份、权限和数据表](docs/02-rag/03-access.md)
- [4 · 文档切分与向量入库](docs/02-rag/04-ingestion.md)
- [5 · LangGraph 问答与引用](docs/02-rag/05-graph.md)
- [5A · 用 Aegra 部署 LangGraph Agent](docs/02-rag/05a-aegra.md)

### 后端服务 · 调用、排查和文件解析

- [6 · REST API 与命令行](docs/03-service/06-api.md)
- [7 · Langfuse 观测](docs/03-service/07-langfuse.md)
- [8 · OpenSandbox 文件解析](docs/03-service/08-sandbox.md)

### 首版验收 · 确认能长期运行

- [五项技术联合验收](docs/04-release/checklist.md)
- [12 · 评测、部署与恢复](docs/04-release/12-operations.md)

### 首版验收后 · 按实测数据优化

- [13 · 运行时成本与延迟优化](docs/04-release/13-runtime-optimizations.md)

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
- [ ] 用 Aegra 加载问答图，通过业务 API 验证带引用问答、撤权与运行服务故障。
- [ ] 用 A、B 两账号验证 7 天改 5 天、无证据拒答和撤权。
- [ ] 保存第一份评测结果，然后按第 6–8 步完成后端并执行第 12 步验收。

**首版交付标准**　完成第 0–8 步、本机 Nacos 配置和第 12 步适用的验收，保留[五项技术的联合验收](docs/04-release/checklist.md)记录。全程可用命令行完成，无需启动业务前端。Nacos 暂用于本机配置管理，不作为公网服务发布。
