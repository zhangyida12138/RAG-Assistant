"""可选的原生 Skill 查询。当前 RAG-SKILLS/answer-with-sources.yaml
由 nacos_config.load_yaml 读取，无需在这里重复解析。
"""

from .nacos_config import NacosReader
from .nacos_schema import ResourceInfo


async def get_skill_info(
    client: NacosReader, *, name: str, version: str | None = None
) -> ResourceInfo:
    """读取原生 Skill 的名称、版本与描述，不下载或执行远程代码。

    业务层负责匹配本地注册的实现、验证入参并检查调用权限。
    """
    if version is not None:
        raise ValueError("Nacos Skill 搜索接口不支持指定版本")
    page = 1
    while True:
        data = await client.get(
            "/nacos/v3/client/ai/skills/search", params={"query": name, "pageNo": str(page)}
        )
        items, pages = data.get("pageItems"), data.get("pagesAvailable")
        if (not isinstance(items, list) or type(pages) is not int or pages < 0
                or data.get("pageNumber") != page):
            raise ValueError("Skill 分页响应无效")
        for item in items:
            if not isinstance(item, dict):
                raise ValueError("Skill 摘要无效")
            if item.get("name") == name:
                return ResourceInfo(
                    name=name,
                    metadata={k: item[k] for k in ("description", "updateTime") if k in item},
                )
        if page >= pages:
            raise FileNotFoundError("未找到同名 Skill")
        page += 1
