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

建议逐步创建以下目录，避免第一天写大量空模块。

```text
RAG-Assistant/
  README.md                 阅读导航
  compose.yaml              核心服务及可选 profiles
  .env.example              仅示例，真实值保留在本机
  infra/                    LiteLLM、Nacos、反向代理、Langfuse、沙箱配置
  pyproject.toml          用 uv 锁定 Python 依赖
  migrations/             数据库变更
  src/rag_assistant/
    api/                  鉴权、文档、问答、回调
    ingestion/            校验、解析、切分、建索引
    retrieval/            权限过滤、检索、排序
    graph/                问答节点、提示词版本
    skills/               受版本控制的 Skill 实现与注册表
    connectors/           feishu、rag_document
    worker/               任务领取、重试、清理
  cli/                      调用后端接口的命令行工具
  tests/                    单元、接口、端到端、故障注入
  eval/                     虚构资料和标准问题
  docs/                     部署手册、数据流、验收记录
```

Nacos 保存可调整的 Skill 清单、提示词版本、启停开关和非敏感运行参数；Skill 的 Python 代码及依赖仍在仓库中评审、测试和发布。数据库口令、模型密钥、OAuth 凭证不放进明文配置。服务只按配置选择代码内已注册的实现，不执行 Nacos 下发的任意脚本。

- [ ] 配置忽略规则覆盖真实环境文件、密钥、上传目录、模型、数据库卷、追踪导出及备份。提交锁文件、迁移和无敏感信息的示例。提交前用 `git status --short` 和 `git diff --cached` 检查。
- [ ] 验收时确认两个目录的 `git rev-parse --show-toplevel` 不同。记录 Docker 可用资源，用同一段中文测一次推理速度作为基线。

---

[上一步 · 架构与组件分工](../00-start/architecture.md)　|　[返回目录](../../README.md)　|　[下一步 · 1 · PostgreSQL 与 Milvus](../01-setup/01-storage.md)
