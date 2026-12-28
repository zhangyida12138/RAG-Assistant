# 10 · 只读连接笔记站

[实施指南](../../README.md) / 后续扩展 · 按需接入

**本节目标**　通过用户授权在线读取笔记，检查撤权能否及时生效。

优先核对同级仓库的 `docs/agent-integration.md`、`docs/openapi.json`、`scripts/agent-reader.mjs` 和实际站点的 `/api/open/v1/openapi.json`。以下按当前实现设计。原站负责会话、协作和最终读权限。新项目不读原站 MySQL、Yjs 或浏览器 Cookie，也不要求原站调用模型。

**10.1 登记只读应用。** 在笔记站现有 `OAUTH_CLIENTS` 数组追加以下对象，保留已有客户端。替换真实 HTTPS 回调地址，按原站配置重启。首版不需要 MCP 或写入权限。

~~~json
{
  "id":"rag-assistant",
  "name":"本地知识库问答",
  "redirect":"https://rag.example.test/oauth/notes/callback",
  "services":["api"],
  "scopes":["spaces:read","documents:search","documents:read"]
}
~~~

**10.2 由每位用户授权。**

1. 用户通过已鉴权 CLI 发起连接。后端生成一次性 state 和 PKCE verifier，绑定请求主体及本次连接，使用 S256。CLI 引导用户用浏览器打开笔记站已有的 `GET /oauth/authorize`，携带 response_type=code、client_id、redirect_uri、scope、state、code_challenge、code_challenge_method 和 resource。resource 为原站绝对地址加 `/api/open/v1`。
2. 回调核验一次性 state 和绑定的连接，原 CLI 经鉴权确认后才启用授权，处理拒绝授权。后端在两分钟内向原站 `POST /api/oauth/token` 以表单提交 grant_type=authorization_code、code、client_id、redirect_uri、code_verifier 和原 resource。加密保存凭证，密钥独立保管。
3. 当前访问令牌最长 15 分钟，首次换证起 30 天后需重新授权。按连接加锁串行刷新并原子替换整对凭证。刷新响应丢失时要求重新授权，重放旧刷新令牌会导致整组失效。解绑先在本地禁用，再调用 `POST /api/oauth/revoke` 并清理副本。撤销失败要提示用户到原站“已授权应用”处理。

**10.3 走已有接口。** 以下均相对于 resource，使用当前用户的 Bearer 令牌。

| 操作 | 已有接口 | 注意事项 |
| --- | --- | --- |
| 选择范围 | `GET /spaces` | 只展示授权返回范围，个人空间标识为 personal |
| 查找候选 | `GET /search?q=...&spaceId=...&limit=10` | 提取关键词，允许用户换词，不能假设支持语义搜索 |
| 看当前元数据 | `GET /documents/{id}` | 使用源站返回的版本、可见路径和链接 |
| 读取正文 | `GET /documents/{id}/content?version=...&offset=0&maxChars=12000` | 按 nextOffset 续读，直到 null，409 丢弃已读部分重新获取 |
| 后期枚举 | `GET /documents?limit=100` | 固定筛选条件并跟随 cursor，空 items 仍可能有下一页 |

只读已落盘文本。version 是不透明值，只比较是否相同。遇到 invalid_content 停止使用该版本并提示重试，不能用空正文覆盖旧副本。Markdown 和 export 有额外导出权限，遵守源站数据用途限制。媒体、画板二进制不在本步范围。

首版把搜索命中的正文临时分段，选出相关片段，与本地候选一起送入第 5 步，不持久化笔记正文。源站超时就排除笔记并标明范围缺失。401 仅尝试一次有效刷新，403/404 排除来源，不向用户暴露隐藏标题。生成前和发送前都检查来源。若要求撤权后完全不能传出正文，保持模型在受控内网，并明确跨服务校验与发送之间仍存在时间窗口。

- [ ] 验收：两账号分别授权，覆盖单篇分享不可读取父子、撤权、停用、分段间编辑、源站离线。停掉 RAG 再测原站编辑。原站仅在实际修改其配置、功能或验收进度时按仓库规则记录对应工作。

---

[上一步 · 9 · 飞书机器人](../05-extensions/09-feishu.md)　|　[返回目录](../../README.md)　|　[下一步 · 11 · 文档同步](../05-extensions/11-sync.md)
