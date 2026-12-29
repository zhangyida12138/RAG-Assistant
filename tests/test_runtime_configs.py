import asyncio
from pathlib import Path
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock

import yaml
from pydantic import ValidationError

from rag_assistant.infrastructure.config.registry import (
    ANSWER_WITH_SOURCES, INGESTION, MODELS, RETRIEVAL, ConfigStore,
)

TEXT = (Path(__file__).parent / "fixtures/retrieval.yaml").read_text(encoding="utf8")
MODELS_TEXT = """
version: 1
models:
  chat: {model: chat, temperature: 0.2, max_tokens: 100, timeout_seconds: 10}
  embedding: {model: embed, timeout_seconds: 5}
  summary: {model: brief, timeout_seconds: 10}
"""
SKILL_TEXT = """
id: answer-with-sources
version: 1
enabled: true
implementation: grounded_answer
prompt_version: grounded-answer-v1
input_schema:
  type: object
  properties: {question: {type: string}}
  required: [question]
scope: {requires_authenticated_user: true}
"""


class RuntimeTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.reader = AsyncMock()
        self.store = ConfigStore(self.reader)
        self.reader.get.return_value = {"content": TEXT}

    async def test_concurrent_load_and_refresh(self):
        snapshots = await asyncio.gather(*(self.store.get(RETRIEVAL) for _ in range(8)))
        self.reader.get.assert_awaited_once()
        self.reader.get.return_value = {"content": TEXT.replace("15", "20")}
        await self.store.refresh(RETRIEVAL)
        self.assertEqual(snapshots[0].retrieval.vector.top_k, 15)
        for invalid in ("0", '"15"'):
            self.reader.get.return_value = {"content": TEXT.replace("15", invalid)}
            with self.assertRaises(ValidationError):
                await self.store.refresh(RETRIEVAL)
            self.assertEqual((await self.store.get(RETRIEVAL)).retrieval.vector.top_k, 20)

    async def test_revocation_and_outage(self):
        await self.store.get(RETRIEVAL)
        self.reader.get.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            await self.store.refresh(RETRIEVAL)
        self.assertEqual((await self.store.get(RETRIEVAL)).version, 1)
        for error in (PermissionError, FileNotFoundError):
            self.reader.get.side_effect = error
            with self.assertRaises(error):
                await self.store.refresh(RETRIEVAL)
            with self.assertRaises(error):
                await self.store.get(RETRIEVAL)
            self.reader.get.side_effect = None
            await self.store.get(RETRIEVAL)

    async def test_invalid_first_load(self):
        for bad in (
            TEXT.replace("top_k", "topk", 1),
            TEXT.replace("enabled: true", "enabled: false"),
            TEXT.replace("version: 1", "version: 2"),
            TEXT.replace("version: 1", "version: true"),
            TEXT.replace("top_k: 15", "top_k: 1\n    top_k: 15", 1),
        ):
            self.reader.get.return_value = {"content": bad}
            with self.assertRaises(ValueError):
                await self.store.get(RETRIEVAL)

    async def test_models_are_extensible_and_isolated(self):
        self.reader.get.return_value = {"content": MODELS_TEXT}
        cfg = await self.store.get(MODELS)
        self.assertIsNone(cfg.models["embedding"].temperature)
        cfg.models.clear()
        self.assertEqual((await self.store.get(MODELS)).models["summary"].model, "brief")
        for key in ("chat", "embedding"):
            data = yaml.safe_load(MODELS_TEXT)
            del data["models"][key]
            with self.assertRaises(ValidationError):
                MODELS.schema.model_validate(data)

    async def test_skill_uses_prompt_version_only(self):
        self.reader.get.return_value = {"content": SKILL_TEXT}
        cfg = await self.store.get(ANSWER_WITH_SOURCES)
        self.assertEqual(cfg.prompt_version, "grounded-answer-v1")
        data = yaml.safe_load(SKILL_TEXT)
        data["prompt"] = {"key": data.pop("prompt_version")}
        with self.assertRaises(ValidationError):
            ANSWER_WITH_SOURCES.schema.model_validate(data)

    def test_ingestion_overlap(self):
        data = yaml.safe_load("""
version: 1
ingestion:
  chunk: {strategy: paragraph, size_tokens: 500, overlap_tokens: 50}
  embedding: {batch_size: 8, max_retries: 3}
  worker: {concurrency: 1}
  file: {max_size_mb: 5, allowed_extensions: [txt, md]}
""")
        self.assertEqual(INGESTION.schema.model_validate(data).ingestion.worker.concurrency, 1)
        data["ingestion"]["chunk"]["overlap_tokens"] = 500
        with self.assertRaises(ValidationError):
            INGESTION.schema.model_validate(data)
