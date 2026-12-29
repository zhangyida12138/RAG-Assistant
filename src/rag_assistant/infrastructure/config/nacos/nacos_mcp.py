"""可选的 MCP 服务发现。仅在需要从 Nacos 动态发现工具服务时接入。"""

from .nacos_config import NacosReader
from .nacos_schema import ResourceInfo


async def get_mcp_server(
    client: NacosReader, *, name: str, version: str | None = None
) -> ResourceInfo:
    """查询 MCP 服务描述，提取所需的协议、端点和工具元数据。

    此处不连接返回的端点。连接、工具授权与调用由 infrastructure/mcp 处理。
    """
    params = {"mcpName": name}
    if version is not None:
        params["version"] = version
    data = await client.get("/nacos/v3/client/ai/mcp", params=params)
    if data.get("name") != name or (version is not None and data.get("version") != version):
        raise ValueError("MCP 服务名称或版本不匹配")
    metadata = {k: data[k] for k in ("description", "protocol", "frontProtocol") if k in data}
    remote = data.get("remoteServerConfig")
    if isinstance(remote, dict) and "exportPath" in remote:
        metadata["remoteServerConfig"] = {"exportPath": remote["exportPath"]}
    spec = data.get("toolSpec")
    if isinstance(spec, dict) and isinstance(spec.get("tools"), list):
        metadata["tools"] = [
            {k: tool[k] for k in ("name", "description", "inputSchema") if k in tool}
            for tool in spec["tools"] if isinstance(tool, dict)
        ]
    return ResourceInfo.model_validate({
        "name": name, "version": data.get("version"), "metadata": metadata,
    })
