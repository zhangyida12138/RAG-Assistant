"""读取配置中心的普通配置，例如 RAG-RUNTIME 下的模型、检索与入库参数。"""

from collections.abc import Mapping
from typing import Protocol

import yaml
from pydantic import BaseModel

from .nacos_schema import ConfigEntry


class NacosReader(Protocol):
    """各资源共用的异步读取接口，由 nacos_client 提供实现。

    实现类从 NacosSettings 获取服务地址及命名空间 ID，负责认证、令牌复用、
    超时与响应码检查。区分资源不存在、无权限和服务不可用，日志中不记录凭证。
    """

    async def get(
        self, path: str, *, params: Mapping[str, str]
    ) -> Mapping[str, object]:
        """读取固定的 Nacos 相对路径，补入命名空间，返回成功响应的 data 对象。"""
        ...


class _ConfigLoader(yaml.SafeLoader):
    """保留 SafeLoader 的类型限制，拒绝会覆盖已有值的重复键。"""

    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            if key_node.tag == "tag:yaml.org,2002:merge":
                raise ValueError("配置不支持 YAML 合并键")
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str) or key in seen:
                raise ValueError(f"配置第 {key_node.start_mark.line + 1} 行键名无效或重复")
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


async def get_config(client: NacosReader, *, group: str, data_id: str) -> ConfigEntry:
    """按 Group 和 Data ID 读取原文，例如 RAG-RUNTIME 下的 retrieval.yaml。

    通过 /nacos/v3/client/cs/config 查询。资源不存在时抛出 FileNotFoundError，
    不用空字符串代替缺失的配置。
    """
    data = await client.get(
        "/nacos/v3/client/cs/config", params={"groupName": group, "dataId": data_id}
    )
    content, md5 = data.get("content"), data.get("md5")
    if not isinstance(content, str) or (md5 is not None and not isinstance(md5, str)):
        raise ValueError("Nacos 配置的 content 或 md5 类型无效")
    return ConfigEntry(group=group, data_id=data_id, content=content, md5=md5)


async def load_yaml[T: BaseModel](
    client: NacosReader, *, group: str, data_id: str, schema: type[T]
) -> T:
    """复用 get_config，安全解析 YAML 后用调用方提供的 Pydantic 模型校验。

    只有通过校验的结果才能替换已有快照。不要在这里写死某个业务配置类型。
    """
    entry = await get_config(client, group=group, data_id=data_id)
    try:
        raw = yaml.load(entry.content, Loader=_ConfigLoader)
    except yaml.YAMLError:
        raise ValueError(f"{group}/{data_id} 的 YAML 格式无效") from None
    if not isinstance(raw, dict):
        raise ValueError(f"{group}/{data_id} 的根节点必须是映射")
    return schema.model_validate(raw)
