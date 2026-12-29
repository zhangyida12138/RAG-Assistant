"""按事件循环、Nacos 地址及应用凭证复用令牌，不记录登录响应或凭证。"""

import asyncio
import time
from functools import lru_cache

import httpx

from ..nacos_settings import nacos_settings


def server_url() -> str:
    """兼容 .env 中的 host:port 和完整 URL。"""
    address = nacos_settings.server_address.strip().rstrip("/")
    if not address:
        raise ValueError("缺少 NACOS_SERVER_ADDRESS")
    return address if "://" in address else f"http://{address}"


class TokenCache:
    """同一身份的并发请求共用一次登录，HTTP 连接由调用方管理。"""

    def __init__(self, username: str, password: str) -> None:
        self._username = username
        self._password = password
        self._lock = asyncio.Lock()
        self._token = ""
        self._expires_at = 0.0

    @property
    def valid_token(self) -> str | None:
        if self._token and self._expires_at > time.monotonic():
            return self._token
        return None

    def invalidate(self, token: str) -> None:
        """较晚返回的旧请求不能清除其他协程刚刷新的令牌。"""
        if self._token == token:
            self._token = ""

    async def get(self, client: httpx.AsyncClient) -> str:
        if token := self.valid_token:
            return token

        async with self._lock:
            if token := self.valid_token:
                return token

            # 登录复用同一连接池，显式跳过业务请求的认证流程。
            response = await client.post(
                "nacos/v3/auth/user/login",
                data={"username": self._username, "password": self._password},
                auth=None,
            )
            response.raise_for_status()
            data = response.json()
            if isinstance(data, dict) and data.get("code") in (401, 403):
                raise PermissionError("Nacos 登录被拒绝")
            if not isinstance(data, dict):
                raise ValueError("Nacos 登录响应必须是对象")
            token = data.get("accessToken")
            ttl = data.get("tokenTtl")
            if not isinstance(token, str) or not token.strip() or type(ttl) is not int or ttl <= 0:
                raise ValueError("Nacos 登录响应的 accessToken 或 tokenTtl 无效")

            # 提前 10% 刷新，最多提前 30 秒，短 TTL 也可以复用。
            self._expires_at = time.monotonic() + ttl - min(30, ttl * 0.1)
            self._token = token
            return token


@lru_cache(maxsize=8)
def _cache_for(
    loop: asyncio.AbstractEventLoop, address: str, username: str, password: str
) -> TokenCache:
    # 锁不能跨事件循环共用。缓存中不保留已经关闭的 HTTP 客户端。
    return TokenCache(username, password)


def token_cache() -> TokenCache:
    return _cache_for(
        asyncio.get_running_loop(), server_url(), nacos_settings.username, nacos_settings.password
    )


async def get_nacos_access_token() -> str:
    """保留直接取令牌的入口，与自动认证的客户端共享缓存。"""
    cache = token_cache()
    if token := cache.valid_token:
        return token
    async with httpx.AsyncClient(base_url=server_url(), timeout=10.0) as client:
        return await cache.get(client)
