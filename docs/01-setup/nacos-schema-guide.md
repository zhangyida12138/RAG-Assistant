# 从 retrieval.yaml 开始实现强类型配置

[返回目录](../../README.md) · [Nacos 与 Skills](nacos-skills.md)

目标是写出下面两行。把鼠标悬停在 `cfg` 上应看到 `RetrievalConfig`，输入 `cfg.retrieval.vector.` 时能补全 `top_k`。配置中把 `top_k` 错写成 `topk` 时，应用应在加载阶段报错。

```python
cfg = await load_config(client, RETRIEVAL)
top_k = cfg.retrieval.vector.top_k
```

## 当前用法

下面的示例在异步函数中运行。API 或 Worker 启动时进入读取器上下文，服务退出时关闭。每个进程在上下文内复用一个 `ConfigStore`，一次问答使用同一份快照。

```python
from rag_assistant.infrastructure.config.nacos.nacos_client import get_nacos_reader
from rag_assistant.infrastructure.config.registry import ConfigStore, RETRIEVAL

async with get_nacos_reader() as reader:
    store = ConfigStore(reader)
    cfg = await store.get(RETRIEVAL)
    top_k = cfg.retrieval.vector.top_k
    # 收到刷新指令时调用
    updated = await store.refresh(RETRIEVAL)
```

`load_config(reader, RETRIEVAL)` 每次直接读取。使用 `store.get` 时，首次加载后复用内存缓存，返回独立副本。`refresh` 失败会抛出异常。格式错误或服务暂时离线时，下一次 `get` 仍可取得上次有效值。明确拒绝访问或资源不存在时清除旧值。进程重启后需要重新加载。

| 定义 | Group / Data ID | 校验约定 |
| --- | --- | --- |
| `RETRIEVAL` | RAG-RUNTIME / retrieval.yaml | 至少开启一路召回 |
| `MODELS` | RAG-RUNTIME / models.yaml | 必须有 chat 和 embedding，可增加其他用途 |
| `INGESTION` | RAG-RUNTIME / ingestion.yaml | 重叠长度小于切分长度 |
| `ANSWER_WITH_SOURCES` | RAG-SKILLS / answer-with-sources.yaml | 按 [Skill 示例](nacos-skills.md) 填写，仅接受 prompt_version |

本机只读联调通过三份运行时配置和 grounded-answer Prompt，检索结构版本为 1，向量召回数为 15。普通 Skill 样例缺少 `prompt_version`，并包含额外字段 `name`、`description`、`model`、`prompt`，校验未通过。原生 Skill 搜索未匹配同名资源。MCP notes 和 AgentSpec qa 查询返回 404，成功响应由离线测试覆盖。

以下步骤说明实现过程。所有 PowerShell 命令都在 RAG-Assistant 根目录运行。

## 1. 划清数据结构的边界

先打开现有的 [nacos_schema.py](../../src/rag_assistant/infrastructure/config/nacos/nacos_schema.py) 和 [nacos_config.py](../../src/rag_assistant/infrastructure/config/nacos/nacos_config.py)。保留 `ConfigEntry`、`PromptTemplate`、`ResourceInfo`，它们表示读取资源后供项目使用的通用结构。即使 `retrieval.yaml` 新增参数，`ConfigEntry.content` 仍然是字符串。

在 `src/rag_assistant/infrastructure/config/` 下按以下分工组织文件。

| 文件 | 动手内容 |
| --- | --- |
| `nacos/nacos_schema.py` | 保留通用资源结构。避免添加每个 Data ID 对应的字段 |
| `nacos/nacos_config.py` | 实现已有的 `get_config` 和 `load_yaml`，只负责获取与解析 |
| `schemas/__init__.py` | 先留空，避免导入时登录或加载配置 |
| `schemas/base.py` | 给所有业务配置统一设置校验规则 |
| `schemas/retrieval.py` | 定义整份检索配置，包括最外层的 `version` 与 `retrieval` |
| `registry.py` | 绑定 Group、Data ID 和具体类型，提供泛型读取入口 |
| `schemas/models.py`、`schemas/ingestion.py` | 等第一份配置通过测试后再加 |

依赖顺序为 `registry → nacos_config → nacos_schema`，同时 `registry → schemas`。让 `nacos_config` 保持通用，避免反向导入 `registry`。问答结果、证据和 LangGraph 状态留在业务层。

准备环境。项目目标为 Python 3.14，沿用 Pydantic 2。若 `pyproject.toml` 尚未直接声明 PyYAML 和 HTTPX，执行下列命令。此步骤会更新依赖清单与锁文件。

```powershell
uv add pyyaml httpx
uv run python -c "import sys, pydantic, yaml, httpx; print(sys.version, pydantic.__version__)"
```

## 2. 先写一份可脱机测试的样例

创建 `tests/fixtures/retrieval.yaml`。这份虚构样例用于测试，字段与项目此前的检索配置一致。先和控制台中的 `RAG-RUNTIME / retrieval.yaml` 核对，保留线上已调整的参数值。

```yaml
version: 1
retrieval:
  vector:
    enabled: true
    top_k: 15
    metric: COSINE
  keyword:
    enabled: true
    top_k: 15
  fusion:
    method: rrf
    k: 60
  rerank:
    enabled: false
  context:
    top_k: 5
    max_tokens: 4000
```

先把 `version` 约定为结构版本。只修改召回数量时保持 `1`，破坏兼容性的结构变化才升级版本。用 Nacos 的内容摘要识别同一结构下的内容变化，Prompt 的发布版本单独管理。

## 3. 从内到外建立 Pydantic 类型

在 `schemas/base.py` 中写公共基类。所有嵌套模型都继承它，否则子模型可能悄悄忽略拼错的字段。

```python
from pydantic import BaseModel, ConfigDict


class ConfigBase(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
```

在 `schemas/retrieval.py` 中按 YAML 层级建模。下面只开放目前计划支持的 COSINE 和 RRF。确认索引和算法实现支持其他选项后再扩展。必填参数不提供默认值，漏填时立即报错。

```python
from typing import Literal, Self

from pydantic import PositiveInt, model_validator

from .base import ConfigBase


class Recall(ConfigBase):
    enabled: bool
    top_k: PositiveInt


class VectorRecall(Recall):
    metric: Literal["COSINE"]


class Fusion(ConfigBase):
    method: Literal["rrf"]
    k: PositiveInt


class Rerank(ConfigBase):
    enabled: bool


class Context(ConfigBase):
    top_k: PositiveInt
    max_tokens: PositiveInt


class Retrieval(ConfigBase):
    vector: VectorRecall
    keyword: Recall
    fusion: Fusion
    rerank: Rerank
    context: Context

    @model_validator(mode="after")
    def check_recall(self) -> Self:
        if not (self.vector.enabled or self.keyword.enabled):
            raise ValueError("至少启用一路召回")
        return self


class RetrievalConfig(ConfigBase):
    version: Literal[1]
    retrieval: Retrieval
```

在根目录验证。输出应为 `15`。如果报 `extra_forbidden`，先看报错的字段路径，不要急着放宽校验。

```powershell
uv run python -c "from pathlib import Path; import yaml; from rag_assistant.infrastructure.config.schemas.retrieval import RetrievalConfig; raw = yaml.safe_load(Path('tests/fixtures/retrieval.yaml').read_text(encoding='utf-8')); print(RetrievalConfig.model_validate(raw).retrieval.vector.top_k)"
```

## 4. 用泛型绑定配置名称与类型

在 `registry.py` 中编写下列代码。已有的 `load_yaml[T]` 是泛型函数，可以继续利用它。把接口参数保存在有明确类型的常量里，调用方无需记住字符串或重复指定类型。

```python
from dataclasses import dataclass

from pydantic import BaseModel

from .nacos.nacos_config import NacosReader, load_yaml
from .schemas.retrieval import RetrievalConfig


@dataclass(frozen=True)
class ConfigDefinition[T: BaseModel]:
    group: str
    data_id: str
    schema: type[T]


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
```

在 IDE 中选择项目的 `.venv` 解释器。在异步函数中输入本文开头的两行，检查类型补全。实际读取请用上方的 `get_nacos_reader()`。若使用字符串索引从混合类型字典取定义，静态检查器可能只能推断出基类，业务代码优先直接引用 `RETRIEVAL` 等常量。

## 5. 补齐加载器，再连接真实服务

按下面的顺序实现，先用假客户端测试前两项。

1. **`get_config`** 调用 `client.get("/nacos/v3/client/cs/config", params={"groupName": group, "dataId": data_id})`。按现有协议，客户端已解包 `data`。检查 `content` 为字符串，将其与 `group`、`data_id`、可选的 `md5` 组装成 `ConfigEntry`。避免二次取 `data`。
2. **`load_yaml`** 取得 `entry` 后执行 `raw = yaml.safe_load(entry.content)`，要求根节点为字典，再 `return schema.model_validate(raw)`。空文档、列表、语法错误或校验失败应中止本次加载。不要用空对象兜底。若需拒绝同名重复键，在解析阶段额外检查，解析后的字典可能已经覆盖旧值。
3. **具体客户端** 在 `nacos/nacos_client.py` 中实现 `NacosReader.get`。复用 [令牌缓存](../../src/rag_assistant/infrastructure/config/nacos/nacos_access_token.py)，把令牌放入 `accessToken` 请求头，从设置填入 `namespaceId`。只请求预设的相对路径，设置超时。检查 HTTP 状态和响应中的 `code`，将配置不存在的 `20004` 映射为 `FileNotFoundError`。拒绝访问、服务超时和内容错误应分别报告。按项目约定返回 `data` 对象。接口参数可查 [Nacos Client API](https://nacos.io/docs/latest/manual/user/open-api/)。
4. **真实地址** [NacosSettings](../../src/rag_assistant/infrastructure/config/nacos_settings.py) 的 `server_address` 对应 `NACOS_SERVER_ADDRESS`。旧模板中的 `NACOS_SERVER_ADDR` 无法自动填充该字段。本机建议使用 `http://127.0.0.1:8848`，Compose 内使用 `http://nacos:8848`。保留已有账号密码，命名空间填控制台的实际 ID。实现时同步检查 `.env.example`。不要把服务端签名密钥当成应用凭证。
5. **联调** 用具体客户端实例执行 `await load_config(client, RETRIEVAL)`。只输出 `cfg.version` 和 `cfg.retrieval.vector.top_k`，与控制台对照。日志只保留配置标识和错误字段路径，勿直接打印令牌、配置原文或可能带输入值的异常。

## 6. 给自己留一组可反复运行的测试

对应测试见 `tests/test_nacos_config.py` 和 `tests/test_runtime_configs.py`。以下测试不连接 Nacos，最后一项在完成 `get_config`、`load_yaml` 后应通过。

```python
from pathlib import Path
from unittest import IsolatedAsyncioTestCase

import yaml
from pydantic import ValidationError

from rag_assistant.infrastructure.config.registry import RETRIEVAL, load_config
from rag_assistant.infrastructure.config.schemas.retrieval import RetrievalConfig

TEXT = (Path(__file__).parent / "fixtures" / "retrieval.yaml").read_text(encoding="utf-8")


class FakeReader:
    async def get(self, path, *, params):
        assert path == "/nacos/v3/client/cs/config"
        assert params == {"groupName": "RAG-RUNTIME", "dataId": "retrieval.yaml"}
        return {"content": TEXT}


class RetrievalTests(IsolatedAsyncioTestCase):
    def test_invalid_configs(self):
        for bad in (
            TEXT.replace("top_k: 15", "topk: 15", 1),
            TEXT.replace("top_k: 15", "top_k: 0", 1),
            TEXT.replace("top_k: 15", 'top_k: "15"', 1),
            TEXT.replace("enabled: true", "enabled: false"),
            TEXT.replace("version: 1", "version: 2"),
        ):
            with self.subTest(sample=bad):
                with self.assertRaises(ValidationError):
                    RetrievalConfig.model_validate(yaml.safe_load(bad))

    async def test_load(self):
        cfg = await load_config(FakeReader(), RETRIEVAL)
        self.assertIsInstance(cfg, RetrievalConfig)
        self.assertEqual(cfg.retrieval.vector.top_k, 15)
```

```powershell
uv run python -m unittest discover -s tests -v
```

后续再加空 YAML、未知 Data ID、令牌失效、网络超时和错误内容不覆盖旧快照的用例。保持现有架构测试通过。

## 7. 让编辑器在发布前发现错误

将下面的示例保存为 `scripts/export_retrieval_schema.py`，运行 `uv run python scripts/export_retrieval_schema.py`。每次修改结构后重新生成。导出过程无需连接 Nacos。

```python
import json
from pathlib import Path

from rag_assistant.infrastructure.config.registry import RETRIEVAL

out = Path("schemas/retrieval.schema.json")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(
    json.dumps(RETRIEVAL.schema.model_json_schema(), ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
```

如果使用 VS Code 的 YAML 扩展，可在本地 `tests/fixtures/retrieval.yaml` 第一行加入以下注释。路径以该 YAML 所在目录为起点。

```yaml
# yaml-language-server: $schema=../../schemas/retrieval.schema.json
```

尝试把 `top_k` 改成 `topk`，检查编辑器能否提前提示，再撤销。扩展只影响本地文件，Nacos 控制台不会自动使用这个 JSON Schema。跨字段的 `check_recall` 仍要通过 Python 测试验证。

需要发布模板时，先校验一份脱敏样例，再将 `cfg.model_dump(mode="json")` 传给 `yaml.safe_dump`。示例模型包含必填项，不能直接调用 `RetrievalConfig()`。导出文件作为草稿供人审核，避免覆盖线上已调好的值。

## 8. 扩展到其他配置

| 资源 | 类型设计 | 新增一项时怎么做 |
| --- | --- | --- |
| 模型用途 | `ModelsConfig.models: dict[str, ModelConfig]` | 新增 summary 只需增加 YAML 键。模型名按字符串选择，值仍有字段补全 |
| 文档入库 | `IngestionConfig` 包含 chunk、embedding、worker 和 file | 增加切分策略时同步实现对应算法，并检查是否要重建索引 |
| 普通 Skill YAML | 多个 Data ID 复用 `SkillConfig` | 新建同结构 Skill 只增加定义和本地实现映射，调用前核对注册表与权限 |
| AI 注册中心 Prompt | 复用 `PromptTemplate`，按 Key 和版本或标签查询 | 新版正文无需新类。变量变更时检查调用方能否提供所有变量 |
| MCP、AgentSpec | 先用 `ResourceInfo`，稳定使用的字段再建专用类型 | 不需要为每个服务名称生成类 |

模型配置中，embedding 可以缺少 `temperature` 和 `max_tokens`。先将这两个字段声明为可选并给出 `None` 默认值。调用前按用途校验必需字段，检查 `chat`、`embedding` 等实际必需的键。需要 IDE 补全固定用途时可再写具名访问属性。不要把密码或网关地址放进自由扩展参数。

## 9. 演练一次字段改名和回滚

假设要将 `retrieval.vector.top_k` 改名为 `candidate_count`。仅改向量召回，关键词仍使用 `top_k`。

1. 先在测试中分别构造新旧 YAML。将 `VectorRecall` 的父类改成 `ConfigBase`，显式保留 `enabled` 和 `metric`，避免从 `Recall` 继承旧必填字段。
2. 从 Pydantic 导入 `AliasChoices` 和 `Field`，在 `VectorRecall` 中增加下面的字段。业务代码统一读 `cfg.retrieval.vector.candidate_count`。

   ```python
   candidate_count: PositiveInt = Field(
       validation_alias=AliasChoices("candidate_count", "top_k")
   )
   ```

3. 验证新旧字段各自可读，两者同时出现时因多余字段被拒绝。重新生成 JSON Schema，并分别用 Pydantic 验证兼容样例。先发布同时支持新旧名称的读取端，等 API、Worker、Aegra 中实际使用此配置的进程全部升级后再发布新 YAML。
4. 观察读取结果并保留旧版 YAML。需要回滚旧程序时先恢复旧字段。确认所有调用方和快照都完成迁移后，再在下一次不兼容升级中移除旧别名并调整结构版本。

## 10. 最后再做动态刷新

首次启动取配置、解析、校验，全部成功后再提供给业务。收到更新时先在独立对象中校验，成功后一次替换当前引用。一次问答固定使用同一份配置，下一次问答再读取新值。`frozen=True` 只限制属性重新赋值，字典和列表仍可能被修改，不要原地改动共享集合。

若使用持久化快照，按命名空间 ID、Group、Data ID 和结构版本隔离，恢复时重新校验。新内容错误时保留上次有效值并告警。服务暂时离线时可按项目策略回退；首次启动没有可用的必需配置时明确失败。鉴权失败、明确撤销或停用的资源不能靠旧快照绕过限制。

### 自测清单

- [ ] 离线样例能读到 `15`，IDE 能推断具体类型，五种错误输入均被拒绝。
- [ ] 假客户端测试通过，真实客户端读取结果与控制台一致。
- [ ] 在隔离测试配置中将向量召回数从 15 改为 20，下一次加载生效，无需修改 Python。
- [ ] 再将值改成 0，确认拒绝切换，上一份有效值仍为 20。恢复测试配置。
- [ ] 新增一个模型用途无需新类。字段改名有兼容测试和已验证的回滚顺序。
