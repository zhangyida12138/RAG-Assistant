# 2 · LiteLLM 自建网关

[实施指南](../../README.md) / 基础环境 · 让存储和模型可用

**本节目标**　通过 LiteLLM 管理页面登记聊天和向量模型，为 Assistant 创建权限受限的虚拟密钥。

先让本地推理服务分别完成中文聊天和向量计算。可用 Ollama 等 OpenAI 兼容服务。Docker Desktop 容器访问宿主机推理服务时使用 `host.docker.internal`；同一 Compose 网络内则使用服务名。

## 三类凭证各自的用途

| 凭证 | 用途 | 保存位置 |
| --- | --- | --- |
| `LITELLM_MASTER_KEY` | 网关启动和最高权限管理 API | 本机 `.env`，只给管理员 |
| 上游模型凭证 | LiteLLM 调用聊天/向量推理服务 | 在 `/ui` 登记后加密保存在 LiteLLM PostgreSQL 数据库 |
| Agent 虚拟密钥 | Assistant 调用 LiteLLM 上的指定模型 | 在 `/ui` 创建后写入 Assistant 进程的环境变量 |

主密钥必须在网关第一次启动前准备好，因此不能由尚未启动的 LiteLLM UI 生成。它是最高权限管理 API 凭证；管理页面使用管理员身份，页面要求网关已配置主密钥。启动后，在 UI 创建 Agent 虚拟密钥。Agent 不使用主密钥。`LITELLM_SALT_KEY` 是数据库中上游凭证的加密盐，首次添加模型后必须稳定保留；更换会导致已保存凭证无法解密。

## 启动并配置模型

1. 确保本机 `.env` 已设置 `LITELLM_MASTER_KEY` 和 `LITELLM_SALT_KEY`。两者都使用独立随机值；主密钥以 `sk-` 开头。
2. 启动 PostgreSQL 和 LiteLLM 后，打开 `http://127.0.0.1:4000/ui`，使用管理员身份登录。
3. 在 Models 页面添加聊天模型，填写模型提供方、实际模型名、上游 API Base 和上游凭证；设置 Assistant 使用的稳定别名 `rag-chat`。
4. 添加向量模型，填写对应上游信息，设置别名 `rag-embed-v1`。模型管理由 LiteLLM UI 保存至独立的 `litellm` 数据库，Compose 已设置 `STORE_MODEL_IN_DB=true`，重启后会重新加载。
5. 创建供 Assistant 使用的虚拟密钥，只授权 `rag-chat` 和 `rag-embed-v1`。把返回的 `sk-...` 记为本机环境变量 `LITELLM_AGENT_API_KEY`；应用请求用这个虚拟密钥，不要用主密钥。

用 LiteLLM OpenAI 兼容接口验证：

```text
Base URL: http://127.0.0.1:4000/v1
聊天:     POST /chat/completions，model=rag-chat
向量:     POST /embeddings，model=rag-embed-v1
```

请求头使用 `Authorization: Bearer $LITELLM_AGENT_API_KEY`。检查聊天返回中文、向量非空且维度固定、虚拟密钥不能调用未授权模型，以及 LiteLLM 重启后模型和 Agent 密钥仍有效。记录模型修订、向量维度、查询/文档前缀规则、距离度量和冷/热启动耗时。

LiteLLM 通过 `STORE_MODEL_IN_DB=true` 将 UI 模型和受支持的设置保存在数据库；主密钥负责网关管理访问，Agent 用独立的虚拟密钥。[LiteLLM UI 配置文档](https://docs.litellm.ai/docs/proxy/configuration/ui) · [模型数据库存储说明](https://docs.litellm.ai/docs/proxy/ui_credentials) · [Virtual Keys](https://docs.litellm.ai/docs/proxy/virtual_keys)。

- [ ] 验收：聊天返回中文；向量非空、维度固定；Agent 虚拟密钥只能访问授权别名；重启 LiteLLM 后模型与凭证仍在；停止上游后请求在超时内结束，无静默外发。

---

[上一步 · 1 · PostgreSQL 与 Milvus](../01-setup/01-storage.md)　|　[补充 · Nacos 与 Skills 配置管理](../01-setup/nacos-skills.md)　|　[下一步 · 3 · 身份、权限和数据表](../02-rag/03-access.md)
