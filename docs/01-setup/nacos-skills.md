# 补充 · Nacos 与 Skills 配置管理

[实施指南](../../README.md) / 基础环境 · 让存储和模型可用

**本节目标**　让本机 API 和 Worker 能读取经过版本管理的 Skill 配置，并在 Nacos 不可用时安全处理请求。

Nacos 在这里作为本地配置中心。首版管理 Skill 清单、非敏感运行参数、提示词版本和功能开关；不依赖服务发现，也不要求把 Nacos 发布到服务器。

## 管理边界

- Nacos 保存 Skill 的标识、版本、说明、启用状态、输入参数 schema、固定实现名称、提示词版本和适用范围。
- Skill 的 Python 实现、依赖和测试保存在仓库 `src/rag_assistant/business/skills/`，通过代码评审和正常发布变更。配置只能选择启动时已注册的实现；未知实现、非法参数或不支持的版本要拒绝加载，绝不执行配置下发的任意代码。
- Nacos 可保存普通业务开关和提示词正文。数据库密码、LiteLLM 主密钥、OAuth 凭证及其他秘密使用本机环境变量或受保护的凭证存储，不放进普通配置。
- 配置变更需记录版本、操作者和发布时间，先在本机测试再发布；保留上一个可用版本并验证回滚。配置缺失、格式错误或 Nacos 暂时离线时，服务使用最后一次校验成功的本地快照；首次启动拿不到必需配置则明确报错，不加载未知默认值。

建议先建立独立 namespace `local`，再按用途分组，例如 `RAG-SKILLS`、`RAG-RUNTIME`。不同环境使用不同 namespace，避免开发配置误用于其他环境。API 和 Worker 使用只读客户端身份，只有本机管理员能发布配置。

## 本机启动与访问

使用固定版本的 Nacos 镜像，以单机模式运行并持久化 Nacos 自身数据。个人开发可先用内置 Derby；需要长期保留或迁移配置时，再按 Nacos 官方说明配置独立的 MySQL 数据库。不要让 Nacos 改写 RAG 业务库。

Nacos 2.x/3.x 默认主端口为 `8848`，客户端 gRPC 端口为 `9848`。若应用在宿主机运行，只将端口绑定到 `127.0.0.1`；若在同一 Compose 网络，应用使用服务名访问，通常无需把端口发布到宿主机。不要将控制台或 gRPC 端口暴露到公网。

```text
宿主机上的 API/Worker  -> http://127.0.0.1:8848
Compose 内的 API/Worker -> http://nacos:8848
```

启用 Nacos 身份认证，分别配置管理员和应用只读凭证，并确保 Nacos 数据目录持久化。首次启动后，在控制台创建 namespace、分组和一个最小 Skill 配置，再让 API 和 Worker 通过 Nacos SDK 读取；不要把管理凭证写入镜像或提交到 Git。

端口和单机 Docker 部署细节按 [Nacos 官方单机部署文档](https://www.nacos.io/en/docs/latest/manual/admin/deployment/deployment-standalone/)与[端口说明](https://www.nacos.io/en/docs/latest/manual/admin/deployment/deployment-overview/)核对。

## 本机应用账号验证

在仓库根目录的 .env 中设置 NACOS_SERVER_ADDR、NACOS_NAMESPACE_ID、NACOS_USERNAME 和 NACOS_PASSWORD。命名空间填写控制台显示的 ID，名称 local 可能与 ID 不同。应用账号与服务端 NACOS_AUTH_* 配置分开管理。

在仓库根目录执行以下命令。uv 将变量加载到当前检查进程，客户端登录后只读请求 RAG-RUNTIME 分组中的 models.yaml，不输出配置正文或令牌。

~~~sh
uv run --no-project --env-file .env python src/rag_assistant/infrastructure/config/nacos.py
~~~

若提示配置不存在，检查命名空间 ID、分组和文件名，并确认配置已发布。此检查不负责创建配置、监听变更或加载快照。

## 建议的 Skill 配置字段

```yaml
id: answer-with-sources
version: 1
enabled: true
implementation: grounded_answer
prompt_version: grounded-answer-v1
input_schema:
  type: object
  properties:
    question:
      type: string
  required: [question]
scope:
  requires_authenticated_user: true
```

`implementation` 必须对应代码内显式注册的名字。启用状态和参数要在每次调用前经过 schema 与权限校验。模型不能通过配置自动获得数据库、文件系统或任意网络访问；工具能力由服务端策略逐项授予。

## 验收

- [ ] Nacos 单机重启后 namespace 和配置仍在，控制台只从本机访问。
- [ ] API 和 Worker 能读取已发布配置；配置更新带新版本，服务按约定刷新，回滚后恢复上一版。
- [ ] 未知实现、错误 schema、停用 Skill 和越权调用均被拒绝，并留下不含秘密和正文的诊断记录。
- [ ] Nacos 暂时不可用时，已运行服务继续使用最后一份已验证配置；首次启动无法加载必需配置时明确失败。
- [ ] 检查 Git 状态和日志，确认没有提交 Nacos 管理凭证、数据库密码或模型密钥。

---

[上一步 · 2 · LiteLLM 自建网关](../01-setup/02-litellm.md)　|　[返回目录](../../README.md)　|　[下一步 · 3 · 身份、权限和数据表](../02-rag/03-access.md)
