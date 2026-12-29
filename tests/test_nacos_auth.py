"""使用内存 HTTP 服务测试 Nacos 认证，不读取真实配置内容。"""

import asyncio
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

import httpx
from httpx import AsyncClient as Client

from rag_assistant.infrastructure.config.nacos import nacos_access_token as tokens
from rag_assistant.infrastructure.config.nacos.nacos_client import get_nacos_client


class NacosAuthTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.logins = 0
        self.sent = []
        self.failure = None
        self.enterContext(patch.object(tokens.nacos_settings, "server_address", "test.local:8848"))
        self.enterContext(patch.object(tokens.nacos_settings, "username", "test"))
        self.enterContext(patch.object(tokens.nacos_settings, "password", "example"))
        self.enterContext(patch.object(httpx, "AsyncClient", self.make_client))
        self.addCleanup(tokens._cache_for.cache_clear)

    def make_client(self, **kwargs):
        return Client(transport=httpx.MockTransport(self.handle), **kwargs)

    async def handle(self, request):
        if request.url.path == "/nacos/v3/auth/user/login":
            self.assertNotIn("accessToken", request.headers)
            self.logins += 1
            await asyncio.sleep(0)
            return httpx.Response(200, json={"accessToken": f"key{self.logins}", "tokenTtl": 10})
        self.sent.append(request.headers["accessToken"])
        if self.failure == "once" and len(self.sent) == 1:
            self.failure = None
            return httpx.Response(401, json={"message": "invalid token"})
        if self.failure:
            return httpx.Response(403, json={"message": self.failure})
        return httpx.Response(200)

    async def test_shared_across_tasks_and_contexts(self):
        async with get_nacos_client() as client:
            await asyncio.gather(*(client.get("/config") for _ in range(10)))
        self.assertTrue(client.is_closed)
        self.assertEqual(await tokens.get_nacos_access_token(), "key1")
        async with get_nacos_client() as client:
            await client.get("/prompt")
        self.assertEqual(self.logins, 1)
        self.assertEqual(self.sent, ["key1"] * 11)

    async def test_expiry_and_late_invalidation(self):
        async with get_nacos_client() as client:
            await client.get("/config")
            tokens.token_cache()._expires_at = 0
            await client.get("/config")
            tokens.token_cache().invalidate("key1")
            await client.get("/config")
        self.assertEqual(self.sent, ["key1", "key2", "key2"])

    async def test_refresh_and_reuse(self):
        self.failure = "once"
        async with get_nacos_client() as client:
            result = await client.get("/config")
            await client.get("/prompt")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(self.sent, ["key1", "key2", "key2"])

    async def test_no_post_retry(self):
        self.failure = "token expired"
        async with get_nacos_client() as client:
            await client.post("/action")
        self.assertEqual(self.sent, ["key1"])

    async def test_retry_limit(self):
        self.failure = "token expired"
        async with get_nacos_client() as client:
            result = await client.get("/config")
        self.assertEqual(result.status_code, 403)
        self.assertEqual(self.sent, ["key1", "key2"])

    async def test_permission_denied(self):
        self.failure = "access denied"
        async with get_nacos_client() as client:
            result = await client.get("/config")
        self.assertEqual(result.status_code, 403)
        self.assertEqual(self.sent, ["key1"])

    async def test_account_isolation(self):
        await tokens.get_nacos_access_token()
        tokens.nacos_settings.username = "other"
        self.assertEqual(await tokens.get_nacos_access_token(), "key2")

    async def test_other_host_rejected_before_login(self):
        async with get_nacos_client() as client:
            with self.assertRaises(ValueError):
                await client.get("https://other.local/config")
        self.assertEqual(self.logins, 0)
