"""读取 AI 注册中心中的 Prompt。普通 YAML 的 Group 和 Data ID 不适用于此处。"""

from .nacos_config import NacosReader
from .nacos_schema import PromptTemplate


async def get_prompt(
    client: NacosReader,
    *,
    key: str,
    version: str | None = None,
    label: str | None = None,
) -> PromptTemplate:
    """通过 /nacos/v3/client/ai/prompt 读取模板，例如 key="grounded-answer"。

    key 对应 promptKey。项目约定 version 和 label 互斥，同时指定时抛出
    ValueError，均省略时读取 latest。返回实际版本和变量名，供后续校验。
    本函数只读取模板，不拼接用户问题或调用模型。
    """
    if version is not None and label is not None:
        raise ValueError("version 和 label 不能同时指定")
    params = {"promptKey": key}
    if version is not None:
        params["version"] = version
    if label is not None:
        params["label"] = label
    data = await client.get("/nacos/v3/client/ai/prompt", params=params)
    if data.get("promptKey") != key or (version is not None and data.get("version") != version):
        raise ValueError("Prompt 标识或版本与请求不符")
    variables = data.get("variables", [])
    if not isinstance(variables, list) or not all(isinstance(v, dict) for v in variables):
        raise ValueError("Prompt 变量格式无效")
    return PromptTemplate.model_validate({
        "key": key,
        "version": data.get("version"),
        "template": data.get("template"),
        "variables": [v.get("name") for v in variables],
    })
