"""Nacos AI 资源只读契约，使用客户端 API 的 data 样例，不连接外部服务。"""

from unittest import IsolatedAsyncioTestCase
from unittest.mock import create_autospec

from rag_assistant.infrastructure.config.nacos.nacos_agent_spec import get_agent_spec
from rag_assistant.infrastructure.config.nacos.nacos_config import NacosReader
from rag_assistant.infrastructure.config.nacos.nacos_mcp import get_mcp_server
from rag_assistant.infrastructure.config.nacos.nacos_schema import ResourceInfo
from rag_assistant.infrastructure.config.nacos.nacos_skill import get_skill_info


class ResourceTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.reader = create_autospec(NacosReader, instance=True, spec_set=True)

    async def test_mcp_request_uses_mcp_name(self):
        self.reader.get.return_value = {
            "name": "notes", "version": "1.0.0", "protocol": "sse",
            "remoteServerConfig": {"exportPath": "/notes"},
        }
        result = await get_mcp_server(self.reader, name="notes", version="1.0.0")
        self.reader.get.assert_awaited_once_with(
            "/nacos/v3/client/ai/mcp", params={"mcpName": "notes", "version": "1.0.0"}
        )
        self.assertIsInstance(result, ResourceInfo)
        self.assertEqual((result.name, result.version), ("notes", "1.0.0"))
        self.assertEqual(result.metadata["protocol"], "sse")

    async def test_mcp_latest_returns_server_version(self):
        self.reader.get.return_value = {"name": "notes", "version": "2.0.0", "protocol": "sse"}
        result = await get_mcp_server(self.reader, name="notes")
        self.reader.get.assert_awaited_once_with(
            "/nacos/v3/client/ai/mcp", params={"mcpName": "notes"}
        )
        self.assertEqual(result.version, "2.0.0")

    async def test_agent_spec_by_version(self):
        self.reader.get.return_value = {
            "name": "qa", "description": "检索问答", "content": "name: qa", "resource": {}
        }
        result = await get_agent_spec(self.reader, name="qa", version="1.1.0")
        self.reader.get.assert_awaited_once_with(
            "/nacos/v3/client/ai/agentspecs", params={"name": "qa", "version": "1.1.0"}
        )
        self.assertIsInstance(result, ResourceInfo)
        self.assertEqual(result.name, "qa")
        self.assertEqual(result.metadata["content"], "name: qa")

    async def test_agent_spec_timeout(self):
        self.reader.get.side_effect = TimeoutError("timeout")
        with self.assertRaises(TimeoutError):
            await get_agent_spec(self.reader, name="qa")

    async def test_skill_exact_match_without_downloading_zip(self):
        # /skills 返回 ZIP。只读描述用 /skills/search，不能直接取首条模糊结果。
        self.reader.get.return_value = {
            "pageNumber": 1, "pagesAvailable": 1, "totalCount": 2,
            "pageItems": [
                {"name": "qa-extra", "description": "其他技能"},
                {"name": "qa", "description": "检索问答"},
            ],
        }
        result = await get_skill_info(self.reader, name="qa")
        self.reader.get.assert_awaited_once()
        args, kwargs = self.reader.get.await_args
        self.assertEqual(args, ("/nacos/v3/client/ai/skills/search",))
        self.assertEqual(kwargs["params"]["query"], "qa")
        self.assertIsInstance(result, ResourceInfo)
        self.assertEqual(result.name, "qa")
        self.assertEqual(result.metadata["description"], "检索问答")

    async def test_skill_no_exact_match(self):
        self.reader.get.return_value = {
            "pageNumber": 1, "pagesAvailable": 1, "totalCount": 1,
            "pageItems": [{"name": "qa-extra", "description": "其他技能"}],
        }
        with self.assertRaises(FileNotFoundError):
            await get_skill_info(self.reader, name="qa")
