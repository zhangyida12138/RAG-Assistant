from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock

import httpx

from rag_assistant.infrastructure.config.nacos.nacos_client import NacosHttpReader
from rag_assistant.infrastructure.config.nacos.nacos_skill import get_skill_info

PATH = "/nacos/v3/client/cs/config"


class ReaderTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.handler = AsyncMock()
        client = await self.enterAsyncContext(httpx.AsyncClient(
            base_url="http://test.local", transport=httpx.MockTransport(self.handler)
        ))
        self.reader = NacosHttpReader(client, "local")

    async def test_namespace_and_envelope(self):
        self.handler.return_value = httpx.Response(200, json={"code": 0, "data": {"key": 1}})
        self.assertEqual(await self.reader.get(PATH, params={"dataId": "demo"}), {"key": 1})
        request = self.handler.await_args.args[0]
        self.assertEqual(dict(request.url.params), {"dataId": "demo", "namespaceId": "local"})

    async def test_reject_untrusted_paths_and_namespace(self):
        for path, params in (("https://other.local", {}), (PATH, {"namespaceId": "other"})):
            with self.assertRaises(ValueError):
                await self.reader.get(path, params=params)
        self.handler.assert_not_awaited()

    async def test_errors(self):
        for status, body, error in (
            (401, {}, PermissionError),
            (403, {}, PermissionError),
            (404, {}, FileNotFoundError),
            (503, {}, ConnectionError),
            (200, {"code": 20004}, FileNotFoundError),
            (200, {"code": 403}, PermissionError),
            (200, {"code": 500}, RuntimeError),
            (200, {"code": False, "data": {}}, ValueError),
            (200, {"code": 0, "data": []}, ValueError),
        ):
            with self.subTest(status=status, body=body):
                self.handler.return_value = httpx.Response(status, json=body)
                with self.assertRaises(error):
                    await self.reader.get(PATH, params={})
        self.handler.side_effect = httpx.ReadTimeout("timeout")
        with self.assertRaises(TimeoutError):
            await self.reader.get(PATH, params={})

    async def test_skill_pagination_and_metadata(self):
        self.handler.side_effect = [
            httpx.Response(200, json={"code": 0, "data": {
                "pageNumber": i, "pagesAvailable": 2,
                "pageItems": [{"name": name, "description": "demo", "token": "private"}],
            }})
            for i, name in enumerate(("qa-extra", "qa"), 1)
        ]
        result = await get_skill_info(self.reader, name="qa")
        self.assertEqual(result.metadata, {"description": "demo"})
        self.assertEqual(self.handler.await_args.args[0].url.params["pageNo"], "2")
        with self.assertRaises(ValueError):
            await get_skill_info(self.reader, name="qa", version="1")
