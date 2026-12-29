"""可选的 AgentSpec 资源查询。Aegra 仍按 aegra.json 加载本地 LangGraph 图。

只有需要从 Nacos 获取版本化 Agent 定义时才需要此模块。
"""

from .nacos_config import NacosReader
from .nacos_schema import ResourceInfo


async def get_agent_spec(
    client: NacosReader, *, name: str, version: str | None = None
) -> ResourceInfo:
    """读取指定 AgentSpec 的声明式定义，不部署图或启动 Agent。

    如需使用定义中的模型、Prompt 或工具引用，由调用方检查版本与允许范围。
    """
    params = {"name": name}
    if version is not None:
        params["version"] = version
    data = await client.get("/nacos/v3/client/ai/agentspecs", params=params)
    resolved = data.get("version", version)
    if data.get("name") != name or (version is not None and resolved != version):
        raise ValueError("AgentSpec 名称或版本不匹配")
    return ResourceInfo.model_validate({
        "name": name,
        "version": resolved,
        "metadata": {k: data[k] for k in ("description", "content") if k in data},
    })
