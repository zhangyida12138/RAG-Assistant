"""普通配置与 YAML 加载契约。NacosReader.get 返回已解包的 data。"""

from pathlib import Path
from unittest import IsolatedAsyncioTestCase
from unittest.mock import create_autospec

import yaml
from pydantic import BaseModel, ValidationError

from rag_assistant.infrastructure.config.nacos.nacos_config import (
    NacosReader,
    get_config,
    load_yaml,
)
from rag_assistant.infrastructure.config.nacos.nacos_schema import ConfigEntry
from rag_assistant.infrastructure.config.registry import RETRIEVAL, load_config
from rag_assistant.infrastructure.config.schemas.retrieval import RetrievalConfig


TEXT = (Path(__file__).parent / "fixtures/retrieval.yaml").read_text(encoding="utf-8")
KEY = {"group": "RAG-RUNTIME", "data_id": "retrieval.yaml"}


class ExampleConfig(BaseModel):
    title: str


class ConfigTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.reader = create_autospec(NacosReader, instance=True, spec_set=True)

    async def test_original_content_and_md5(self):
        digest = "0123456789abcdef0123456789abcdef"
        self.reader.get.return_value = {"content": TEXT, "md5": digest, "contentType": "yaml"}
        entry = await get_config(self.reader, **KEY)
        self.reader.get.assert_awaited_once_with(
            "/nacos/v3/client/cs/config",
            params={"groupName": "RAG-RUNTIME", "dataId": "retrieval.yaml"},
        )
        self.assertEqual(entry, ConfigEntry(**KEY, content=TEXT, md5=digest))

    async def test_empty_content_is_not_missing(self):
        self.reader.get.return_value = {"content": ""}
        entry = await get_config(self.reader, group="other", data_id="empty.txt")
        self.assertEqual(entry, ConfigEntry(group="other", data_id="empty.txt", content=""))

    async def test_missing_config(self):
        self.reader.get.side_effect = FileNotFoundError("missing")
        with self.assertRaises(FileNotFoundError):
            await get_config(self.reader, **KEY)

    async def test_permission_error_is_not_missing(self):
        self.reader.get.side_effect = PermissionError("denied")
        with self.assertRaises(PermissionError):
            await get_config(self.reader, **KEY)

    async def test_registry_loads_retrieval_fixture(self):
        self.reader.get.return_value = {"content": TEXT}
        cfg = await load_config(self.reader, RETRIEVAL)
        self.assertIsInstance(cfg, RetrievalConfig)
        self.assertEqual(cfg.retrieval.vector.top_k, 15)
        self.assertEqual(cfg.retrieval.context.top_k, 5)
        self.assertFalse(cfg.retrieval.rerank.enabled)

    async def test_caller_selects_schema(self):
        self.reader.get.return_value = {"content": "title: 知识库"}
        cfg = await load_yaml(
            self.reader, group="examples", data_id="sample.yaml", schema=ExampleConfig
        )
        self.assertEqual(cfg, ExampleConfig(title="知识库"))

    async def test_invalid_yaml_syntax(self):
        self.reader.get.return_value = {"content": "title: [unfinished"}
        with self.assertRaises((ValueError, yaml.YAMLError)):
            await load_yaml(self.reader, **KEY, schema=RetrievalConfig)

    async def test_empty_yaml(self):
        self.reader.get.return_value = {"content": "# empty"}
        with self.assertRaises(ValueError):
            await load_yaml(self.reader, **KEY, schema=RetrievalConfig)

    async def test_reject_non_mapping(self):
        self.reader.get.return_value = {"content": "- first\n- second"}
        with self.assertRaises(ValueError):
            await load_yaml(self.reader, **KEY, schema=RetrievalConfig)

    async def test_invalid_field(self):
        raw = yaml.safe_load(TEXT)
        raw["retrieval"]["vector"]["top_k"] = 0
        self.reader.get.return_value = {"content": yaml.safe_dump(raw)}
        with self.assertRaises(ValidationError) as caught:
            await load_yaml(self.reader, **KEY, schema=RetrievalConfig)
        self.assertIn(
            ("retrieval", "vector", "top_k"),
            [error["loc"] for error in caught.exception.errors()],
        )

    async def test_unsafe_yaml_tags(self):
        # 用没有副作用的 Python 特有标签确认没有启用任意对象反序列化。
        self.reader.get.return_value = {"content": "title: !!python/str hello"}
        with self.assertRaises((ValueError, yaml.YAMLError)):
            await load_yaml(self.reader, **KEY, schema=ExampleConfig)
