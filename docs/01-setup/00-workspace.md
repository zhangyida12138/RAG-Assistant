# 0 · 项目与机器配置

[实施指南](../../README.md) / 基础环境 · 让存储和模型可用

**本节目标**　确认本机能运行哪些服务，决定模型放在哪里，并为本地 Nacos 配置中心留出资源和目录。

- [ ] 用同级仓库 `RAG-Assistant`，与 `RAG-Document` 分开版本、配置、数据卷和发布。GitHub 建议用同名私有空仓库。确认归属后关联远程，首次提交前检查密钥和样本。
- [ ] Windows 开发机可用 WSL2 + Docker Desktop 的 Linux 容器，常驻主机可用 Linux + Docker Compose。执行以下只读检查，记录可分配内存、磁盘、GPU 显存及已有端口。

```powershell
docker version
docker compose version
docker system df
Get-CimInstance Win32_ComputerSystem | Select-Object TotalPhysicalMemory
Get-Volume | Select-Object DriveLetter,SizeRemaining
# NVIDIA 机器再查
nvidia-smi
```

先估算再实测。可先按 16 GB 内存尝试小模型和核心服务，全套同机优先预留 32 GB 以上，模型权重、上下文和并发另计。这是规划起点，未在你的机器压测。若只有 4 GB，优先将推理和观测拆到其他内网主机，避免拖慢笔记。10 万个 1024 维 float32 向量本体约 391 MiB，另算原件、文本、索引、模型、日志和备份。

源码按[三层架构](../00-start/architecture.md)组织。下方列出当前目录及后续按需添加的迁移和评测目录。

```text
RAG-Assistant/
  aegra.json                图与认证入口（规划）
  compose.yaml              本地基础服务
  .env.example              本地配置模板
  infra/                    容器挂载配置与初始化脚本
  pyproject.toml            Python 包和命令行入口
  src/rag_assistant/
    services/
      aegra/                Aegra 内部认证入口（规划）
      api/                  HTTP 请求与身份认证
      cli/                  REST 客户端
      worker/               后台任务入口
    business/
      qa_agent/             LangGraph 问答编排与引用
      retrieve_agent/       权限过滤、召回和排序
      ingestion/            文档切分与版本发布
      skills/               技能实现与注册
    infrastructure/
      aegra/                API 调用 Aegra 的客户端（规划）
      gateway/              LiteLLM
      config/               环境变量与 Nacos
      sandbox/              OpenSandbox
      middlewares/          通用请求中间件
      mcp/                  MCP 协议适配
      observability/        追踪与评测
      storage/              PostgreSQL、Milvus、对象存储
      connectors/           外部系统客户端
  tests/                    架构检查和业务测试
  migrations/               数据库变更（规划）
  eval/                     评测资料（规划）
  docs/                     实施指南与验收记录
```

Nacos 保存可调整的 Skill 清单、提示词版本、启停开关和非敏感运行参数；Skill 的 Python 代码及依赖仍在仓库中评审、测试和发布。数据库口令、模型密钥、OAuth 凭证不放进明文配置。服务只按配置选择代码内已注册的实现，不执行 Nacos 下发的任意脚本。

- [ ] 配置忽略规则覆盖真实环境文件、密钥、上传目录、模型、数据库卷、追踪导出及备份。提交锁文件、迁移和无敏感信息的示例。提交前用 `git status --short` 和 `git diff --cached` 检查。
- [ ] 验收时确认两个目录的 `git rev-parse --show-toplevel` 不同。记录 Docker 可用资源，用同一段中文测一次推理速度作为基线。

---

[上一步 · 架构与组件分工](../00-start/architecture.md)　|　[返回目录](../../README.md)　|　[下一步 · 1 · PostgreSQL 与 Milvus](../01-setup/01-storage.md)
