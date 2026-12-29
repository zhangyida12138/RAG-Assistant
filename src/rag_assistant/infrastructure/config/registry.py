"""绑定 Group、Data ID 和具体类型，提供泛型读取入口"""

from asyncio import Lock
from collections import defaultdict
from dataclasses import dataclass
from typing import Any, cast

from pydantic import BaseModel

from .nacos.nacos_config import NacosReader, load_yaml
from .schemas.ingestion import IngestionConfig
from .schemas.models import ModelsConfig
from .schemas.retrieval import RetrievalConfig
from .schemas.skill import SkillConfig


@dataclass(frozen=True)
class ConfigDefinition[T: BaseModel]:
    group: str
    data_id: str
    schema: type[T]


MODELS = ConfigDefinition[ModelsConfig]("RAG-RUNTIME", "models.yaml", ModelsConfig)
INGESTION = ConfigDefinition[IngestionConfig]("RAG-RUNTIME", "ingestion.yaml", IngestionConfig)
ANSWER_WITH_SOURCES = ConfigDefinition[SkillConfig](
    "RAG-SKILLS", "answer-with-sources.yaml", SkillConfig
)
RETRIEVAL = ConfigDefinition[RetrievalConfig](
    group="RAG-RUNTIME",
    data_id="retrieval.yaml",
    schema=RetrievalConfig,
)


async def load_config[T: BaseModel](
    client: NacosReader, definition: ConfigDefinition[T]
) -> T:
    return await load_yaml(
        client,
        group=definition.group,
        data_id=definition.data_id,
        schema=definition.schema,
    )


class ConfigStore:
    """每个读取器使用独立缓存。每次业务请求开始时获取一份快照。"""

    def __init__(self, client: NacosReader) -> None:
        self._client = client
        self._values: dict[ConfigDefinition[Any], BaseModel] = {}
        self._locks: defaultdict[ConfigDefinition[Any], Lock] = defaultdict(Lock)

    async def get[T: BaseModel](self, definition: ConfigDefinition[T]) -> T:
        async with self._locks[definition]:
            if definition not in self._values:
                return await self._reload(definition)
            return cast(T, self._values[definition]).model_copy(deep=True)

    async def refresh[T: BaseModel](self, definition: ConfigDefinition[T]) -> T:
        """刷新失败时上抛错误。明确撤销或拒绝访问时清除旧值。"""
        async with self._locks[definition]:
            return await self._reload(definition)

    async def _reload[T: BaseModel](self, definition: ConfigDefinition[T]) -> T:
        try:
            value = await load_config(self._client, definition)
        except (FileNotFoundError, PermissionError):
            self._values.pop(definition, None)
            raise
        self._values[definition] = value
        return value.model_copy(deep=True)
