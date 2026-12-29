# 5A · 用 Aegra 部署 LangGraph Agent

[实施指南](../../README.md) / 核心问答 / Agent 部署

**部署决定**　RAG-Assistant 的 Agent 统一由自托管 Aegra 加载和运行，不部署 LangGraph Agent Server。LangGraph 继续定义节点、状态和分支。业务客户端只访问 RAG-Assistant API。

**当前状态**　以下为实施方案。仓库尚未接入 Aegra，示例中的图入口、认证模块、专用数据库和 Compose 服务均待实现。

## 一次提问如何运行

1. CLI 向业务 API 提交 `POST /api/v1/ask`。API 验证用户和渠道，核对知识库范围，生成 `request_id`。
2. API 通过内部客户端调用 Aegra 上的 `rag_qa` 图。首版每次提问独立运行，等待完整结果。API 记录业务请求号与 Aegra 运行标识的关联，便于排查超时。客户端不能指定图、线程或其他用户的身份。
3. Aegra 验证调用方。图从可信身份上下文获取调用者，按[权限规则](03-access.md)查询当前可读范围。首版将 `retrieve_agent` 作为图内节点，复用检索与引用校验逻辑。即使后续增加补查，也在同一次运行中限制次数，每次检索都重新检查权限。
4. 图返回候选答案、证据编号和对应的片段版本。业务 API 在返回前复核权限与版本，按[问答协议](05-graph.md)生成引用链接。若已撤权，丢弃失效结果，禁止原样返回历史运行输出。
5. 文档上传和导入任务沿用业务 API 与 Worker。Aegra 不消费导入队列，问答请求也不进入导入队列。

## 需要新增的部署文件

| 位置 | 计划内容 |
| --- | --- |
| `src/rag_assistant/business/qa_agent/graph.py` | 构建并导出编译后的 LangGraph 图，供单元测试和 Aegra 共用 |
| `src/rag_assistant/services/aegra/auth.py` | 验证内部调用凭证及受信任的用户上下文，导出认证对象 |
| `src/rag_assistant/infrastructure/aegra/` | 封装 API 到 Aegra 的调用、超时及错误映射 |
| `aegra.json` | 在仓库根目录登记图和认证入口，随镜像版本发布 |
| `compose.yaml` | 新增内部服务 `aegra`，加入现有 `backend` 网络，不映射宿主机端口 |

按 [Aegra 配置参考](https://docs.aegra.dev/reference/configuration)拟定的最小配置如下。文件路径相对配置所在目录，镜像中需安装本项目及图依赖。

```json
{
  "graphs": {
    "rag_qa": "./src/rag_assistant/business/qa_agent/graph.py:graph"
  },
  "auth": {
    "path": "./src/rag_assistant/services/aegra/auth.py:auth"
  }
}
```

Aegra 省略认证配置时默认允许请求。认证入口未实现或凭证缺失时应阻止上线。服务端签发短期、限定用途的身份凭证，禁止从用户提交的图输入中采信用户 ID、角色或授权范围。凭证不进入图状态、日志或检查点。详见 [Aegra 认证指南](https://docs.aegra.dev/guides/authentication)。

## 部署顺序与数据边界

1. 先在 Python 3.14 环境验证 Aegra、LangGraph 和项目依赖的兼容性，固定通过测试的版本。若存在冲突，单独构建运行镜像并验证图代码兼容性。
2. 在现有 PostgreSQL 实例中另建 `aegra` 库和专用角色。现有初始化脚本只创建 `rag` 和 `litellm`，已有卷应通过显式迁移补库，保留原数据。仅向 Aegra 进程注入指向专用库的 `DATABASE_URL`。图访问业务库时另用受限连接，禁止用运行库账号管理业务权限。
3. 按 [Aegra 部署指南](https://docs.aegra.dev/guides/deployment)配置单实例启动和迁移。Aegra 默认在启动时执行自身迁移，业务库迁移单独执行。通过内部网络检查 `GET /ready`，再用测试身份发起一次真实问答，验证图加载、检索及模型调用。
4. 只给业务 API 配置 Aegra 内部地址和调用凭证。图使用项目的 Nacos 客户端读取配置与提示词，通过 LiteLLM 调用模型。图的部署入口由版本库管理，调整提示词无需重新登记图。
5. 运行记录和检查点可能保留问题与文档内容。上线前检查实际落库字段，尽量只保留证据 ID 与版本，明确清理周期及删除流程。恢复历史运行时重新授权并检查当前版本。禁止将运行记录作为可直接返回的答案缓存。

## 验收

- [ ] 在不启动 LangGraph Agent Server 的环境中，Aegra 加载 `rag_qa`，CLI 通过业务 API 得到带可访问引用的答案。
- [ ] 未认证的内部请求被拒绝。用户 B 无法读取 A 的运行记录、证据或引用。A 在提问过程中被撤权后，结果不含已撤权内容。
- [ ] 停止 Aegra 后，提问返回服务暂不可用，文档浏览和导入仍可用。超时后先核对原运行状态，避免重复提交和计费。
- [ ] 重启和恢复后复测旧版本、删除与撤权场景，记录镜像版本、图版本、请求号、运行标识和实测结果。

---

[上一步 · 5 · LangGraph 问答与引用](05-graph.md)　|　[返回目录](../../README.md)　|　[下一步 · 6 · REST API 与命令行](../03-service/06-api.md)
