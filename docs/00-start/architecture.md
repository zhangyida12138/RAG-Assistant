# 架构与组件分工

[实施指南](../../README.md) / 入门 · 看懂一次问答

## 三层代码结构

源码位于 `src/rag_assistant/`，三个层级打包在一起。计划将 API、导入 Worker 和 [Aegra 问答服务](../02-rag/05a-aegra.md) 分进程运行。当前已建立包结构，图中业务流程仍待实现。

| 层级 | 职责 | 依赖规则 |
| --- | --- | --- |
| `services` | CLI 调用 HTTP，API 认证并转换请求，Worker 领取任务，Aegra 入口验证内部调用 | 调用业务用例。启动时可装配基础设施客户端 |
| `business` | 问答编排、检索授权、文档导入、技能注册 | 调用基础设施，避免依赖 HTTP 请求或 Worker 上下文 |
| `infrastructure` | 模型网关、配置、存储、连接器、沙箱、中间件、MCP 和观测 | 不导入业务层或服务层 |

例如，调整召回排序时修改 `business/retrieve_agent`，替换向量库时修改 `infrastructure/storage`。根目录的 `infra/` 只放部署配置与初始化脚本。新增业务 Agent 时按用例建包，通用的模型调用和存储访问继续复用。

## 导入与问答路径

~~~mermaid
flowchart TD
  subgraph services[服务层]
    W[CLI] -->|HTTP| A[API]
    I[Worker]
    A -->|内部调用| E[Aegra]
  end
  subgraph business[业务层]
    A -->|提交文档| B[ingestion]
    I -->|执行导入| B
    E -->|运行 rag_qa| Q[qa_agent]
    Q --> R[retrieve_agent]
    Q --> K[skills]
  end
  subgraph infrastructure[基础设施层]
    B --> S[storage]
    B -->|复杂文件| X[sandbox]
    B --> G[gateway]
    R --> S
    R --> G
    Q --> G
    K --> C[config]
    Q -.脱敏追踪.-> L[observability]
  end
  S --> D[(PostgreSQL)]
  S --> V[(Milvus)]
  S --> O[独立原件存储]
  G --> M[LiteLLM]
  C --> N[Nacos]
  L --> F[Langfuse]
~~~

## 组件选择

| 选择 | 它解决什么问题 | 首版边界 |
| --- | --- | --- |
| Python、FastAPI、Pydantic、SQLAlchemy、Alembic | 接口校验、业务逻辑、数据库迁移都能自动测试 | API 和 Worker 共用一个 Python 包，分进程运行 |
| PostgreSQL 与 Milvus | 前者管理权限、文档版本、片段和任务，后者按片段 ID 检索向量 | 索引就绪后发布版本，返回正文前复核权限与版本 |
| 独立 S3 存储 | 保存原文件，便于重新解析和恢复 | 需单独配置，Milvus 内部 MinIO 专供索引使用 |
| LiteLLM 自建代理 | 应用只认统一模型名，方便换模型、限流、计量 | 生成、向量各一个别名，上游另行运行推理服务 |
| Nacos | 集中管理本机运行参数、Skill 清单、提示词版本和功能开关 | 单机本地部署；配置描述能力，Python 实现仍由 Git 管理，只调用白名单实现；不从配置中心下载并执行任意代码 |
| LangGraph + LangChain 组件 | 用显式分支控制查证、拒答和重试，复用切分与模型客户端 | 固定的[先检索再生成流程](https://docs.langchain.com/oss/python/langchain/retrieval)，模型无权自行调工具 |
| 自托管 Aegra | 加载 LangGraph 图并管理运行状态 | 仅业务 API 发起问答，独立保存运行数据，不部署 LangGraph Agent Server |
| Langfuse 自托管 | 看清一次慢回答卡在检索还是推理，比较版本效果 | 只收脱敏指标，故障不阻塞问答 |
| OpenSandbox | 把耗资源、可能异常的文件解析放入短命环境 | 只跑预装解析器，普通问答无需启动沙箱 |

**本地部署有两条边界。** 推理也要留在本机时，为 LiteLLM 配置本地聊天和向量模型，禁用外部回退，提前下载模型和镜像。飞书需要联网，问题、回复及引用信息会经过飞书平台。严格离线环境只开放本地 API；敏感知识库默认禁止从飞书调用。接入云模型前单独确认哪些数据可外发，向量请求也会发送原文。

## 各阶段的前置条件

| 顺序 | 可交付结果 | 前置条件 |
| --- | --- | --- |
| 0–2 + Nacos 配置 | 空仓库到模型、存储和动态配置可用 | 本机 Docker 和推理服务 |
| 3–5A | 一篇文档能导入、问答、引用、更新、删除 | 核心服务与 Skill 配置可用 |
| 6–8 | 可鉴权的 REST API、命令行验收、问答追踪及隔离解析 | Aegra 已加载问答图，问答流程稳定 |
| 9 | 后续接入飞书私聊问答 | 身份映射和问答接口可用 |
| 10–11 | 连接笔记，按需读取，逐步同步 | 笔记站登记 OAuth 客户端 |
| 12 | 本机长期运行、备份恢复与回归验收 | 每次扩大使用范围前执行 |

---

[上一步 · 一个问答例子](../00-start/example.md)　|　[返回目录](../../README.md)　|　[下一步 · 0 · 项目与机器配置](../01-setup/00-workspace.md)
