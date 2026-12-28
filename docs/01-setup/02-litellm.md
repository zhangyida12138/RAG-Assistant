# 2 · LiteLLM 自建网关

[实施指南](../../README.md) / 基础环境 · 让存储和模型可用

**本节目标**　通过同一个网关完成中文对话和向量计算。

先让本地推理服务分别完成中文聊天和向量计算。可用 Ollama 这类本地服务，选适合显存、许可和中文效果的模型。先测试短问题与一段中文，再扩大上下文。容器内的 localhost 指向容器本身，同一 Compose 网络用服务名，Docker Desktop 访问宿主机可用 `host.docker.internal`，确认监听范围和防火墙。

建议的 `infra/litellm/config.yaml` 示例，假定两个上游都提供 OpenAI 兼容接口。替换占位模型名，地址含上游所需的版本路径。

~~~yaml
model_list:
  - model_name: rag-chat
    litellm_params:
      model: openai/REPLACE_CHAT_MODEL
      api_base: os.environ/CHAT_BASE_URL
      api_key: os.environ/CHAT_API_KEY
  - model_name: rag-embed-v1
    litellm_params:
      model: openai/REPLACE_EMBED_MODEL
      api_base: os.environ/EMBED_BASE_URL
      api_key: os.environ/EMBED_API_KEY
general_settings:
  master_key: os.environ/LITELLM_MASTER_KEY
  database_url: os.environ/DATABASE_URL
~~~

1. 挂载配置文件并启动代理。管理员单独保管主密钥。用 [LiteLLM Virtual Keys](https://docs.litellm.ai/docs/proxy/virtual_keys) 给问答服务开放两个别名，导入进程只开放向量模型。配置每分钟上限、并发和超时，限制批量入库挤占在线问答。
2. 后端用 `http://litellm:4000/v1`，分别向 `/chat/completions` 传 model 和 messages，向 `/embeddings` 传 model 和 input。检查返回文本、向量长度、批量顺序、耗时。密钥只在服务端加载。
3. 把实测维度 D、模型修订、查询和文档各自的前缀规则、距离度量一起登记。更换向量模型即使维度相同也要建新索引，验证后切换。不同模型生成的坐标通常无法直接比较。

- [ ] 验收：聊天返回中文，向量非空且维度固定，导入密钥不能聊天。停止上游后请求在超时内结束，无静默外发。记录冷启动与热启动耗时。

---

[上一步 · 1 · PostgreSQL 与 MinIO](../01-setup/01-storage.md)　|　[返回目录](../../README.md)　|　[下一步 · 3 · 身份、权限和数据表](../02-rag/03-access.md)
