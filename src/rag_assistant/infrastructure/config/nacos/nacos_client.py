"""为 Nacos HTTP 请求自动附加并刷新应用令牌。"""

from collections.abc import AsyncGenerator, Mapping
from contextlib import asynccontextmanager

import httpx

from ..nacos_settings import nacos_settings
from .nacos_access_token import server_url, token_cache


class _NacosAuth(httpx.Auth):
    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client
        self._cache = token_cache()

    async def async_auth_flow(
        self, request: httpx.Request
    ) -> AsyncGenerator[httpx.Request, httpx.Response]:
        url, base = request.url, self._client.base_url
        if (url.scheme, url.host, url.port) != (base.scheme, base.host, base.port):
            raise ValueError("禁止向其他地址发送 Nacos 令牌")

        for attempt in range(2):
            token = await self._cache.get(self._client)
            request.headers["accessToken"] = token
            response = yield request
            if response.status_code not in (401, 403):
                return

            await response.aread()
            message = response.text.lower()
            if not any(reason in message for reason in (
                "token expired", "expired token", "token has expired",
                "invalid token", "token invalid", "token is invalid",
            )):
                return

            self._cache.invalidate(token)
            if attempt or request.method not in ("GET", "HEAD"):
                return


@asynccontextmanager
async def get_nacos_client() -> AsyncGenerator[httpx.AsyncClient]:
    """首次请求时登录。上下文内复用连接，退出后仍可复用有效令牌。"""
    async with httpx.AsyncClient(base_url=server_url(), timeout=10.0) as client:
        client.auth = _NacosAuth(client)
        yield client


class NacosHttpReader:
    """按固定命名空间访问 Nacos Client API，统一解包响应。"""

    _paths = frozenset({
        "/nacos/v3/client/cs/config",
        "/nacos/v3/client/ai/prompt",
        "/nacos/v3/client/ai/mcp",
        "/nacos/v3/client/ai/agentspecs",
        "/nacos/v3/client/ai/skills/search",
    })

    def __init__(self, client: httpx.AsyncClient, namespace_id: str) -> None:
        if not namespace_id.strip():
            raise ValueError("缺少 NACOS_NAMESPACE_ID")
        self._client = client
        self._namespace_id = namespace_id

    async def get(self, path: str, *, params: Mapping[str, str]) -> Mapping[str, object]:
        if path not in self._paths or "namespaceId" in params:
            raise ValueError("不允许的 Nacos 路径或命名空间覆盖")
        try:
            response = await self._client.get(
                path, params={**params, "namespaceId": self._namespace_id},
                follow_redirects=False,
            )
            response.raise_for_status()
        except httpx.TimeoutException:
            raise TimeoutError("Nacos 请求超时") from None
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status in (401, 403):
                raise PermissionError("Nacos 认证或授权失败") from None
            if status == 404 and exc.request.method == "GET":
                raise FileNotFoundError("Nacos 资源不存在") from None
            raise ConnectionError(f"Nacos HTTP {status}") from None
        except httpx.RequestError:
            raise ConnectionError("无法访问 Nacos") from None

        body = response.json()
        if not isinstance(body, dict) or type(body.get("code")) is not int:
            raise ValueError("Nacos 响应缺少有效状态码")
        code = body["code"]
        if code == 20004:
            raise FileNotFoundError("Nacos 配置不存在")
        if code in (401, 403):
            raise PermissionError("Nacos 拒绝访问")
        if code != 0:
            raise RuntimeError(f"Nacos 请求失败，错误码 {code}")
        if not isinstance(body.get("data"), dict):
            raise ValueError("Nacos 响应 data 必须为对象")
        return body["data"]


@asynccontextmanager
async def get_nacos_reader() -> AsyncGenerator[NacosHttpReader]:
    async with get_nacos_client() as client:
        yield NacosHttpReader(client, nacos_settings.namespace_id)
