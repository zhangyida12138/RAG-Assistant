"""供调用方使用的最小数据结构。由各读取函数从 Nacos 响应中提取字段。

这些字段是项目内部约定，不能直接当作服务端响应格式。
连接参数沿用上级模块 NacosSettings，业务配置的具体类型由调用方提供。
"""

from pydantic import BaseModel, ConfigDict, Field, JsonValue


class _Resource(BaseModel):
    model_config = ConfigDict(frozen=True, hide_input_in_errors=True)


class ConfigEntry(_Resource):
    """一份普通配置。保留原文，便于按文件类型解析并核对版本。"""

    group: str
    data_id: str
    content: str = Field(repr=False)
    md5: str | None = None


class PromptTemplate(_Resource):
    """已解析到具体版本的模板。即使按标签查询，也要保留实际版本号。"""

    key: str
    version: str = Field(min_length=1)
    template: str = Field(repr=False)
    variables: tuple[str, ...]  # 变量名，例如 question、context


class ResourceInfo(_Resource):
    """可选 AI 资源的只读描述。仅保留所需元数据，不含凭证或可执行文件。"""

    name: str
    version: str | None = None
    metadata: dict[str, JsonValue] = Field(repr=False)
