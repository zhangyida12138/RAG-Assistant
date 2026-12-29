"""Prompt 按版本、标签或默认 latest 查询。"""

from unittest import IsolatedAsyncioTestCase
from unittest.mock import create_autospec

from rag_assistant.infrastructure.config.nacos.nacos_config import NacosReader
from rag_assistant.infrastructure.config.nacos.nacos_prompt import get_prompt
from rag_assistant.infrastructure.config.nacos.nacos_schema import PromptTemplate


KEY = "grounded-answer"
PATH = "/nacos/v3/client/ai/prompt"
TEMPLATE = "问题：{{question}}\n材料：{{context}}"


class PromptTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.reader = create_autospec(NacosReader, instance=True, spec_set=True)
        self.reader.get.return_value = {
            "promptKey": KEY,
            "version": "1.2.3",
            "template": TEMPLATE,
            "variables": [
                {"name": "question", "description": "原始问题"},
                {"name": "context", "defaultValue": ""},
            ],
        }

    async def test_exact_version_and_variable_names(self):
        prompt = await get_prompt(self.reader, key=KEY, version="1.2.3")
        self.reader.get.assert_awaited_once_with(
            PATH, params={"promptKey": KEY, "version": "1.2.3"}
        )
        self.assertEqual(prompt, PromptTemplate(
            key=KEY, version="1.2.3", template=TEMPLATE, variables=("question", "context")
        ))

    async def test_label_returns_resolved_version(self):
        prompt = await get_prompt(self.reader, key=KEY, label="stable")
        self.reader.get.assert_awaited_once_with(
            PATH, params={"promptKey": KEY, "label": "stable"}
        )
        self.assertEqual(prompt.version, "1.2.3")

    async def test_default_latest_without_variables(self):
        self.reader.get.return_value.update(template="固定说明", variables=[])
        prompt = await get_prompt(self.reader, key=KEY)
        self.reader.get.assert_awaited_once()
        args, kwargs = self.reader.get.await_args
        self.assertEqual(args, (PATH,))
        self.assertIn(kwargs["params"], (
            {"promptKey": KEY}, {"promptKey": KEY, "label": "latest"}
        ))
        self.assertEqual(prompt.variables, ())
        self.assertEqual(prompt.version, "1.2.3")

    async def test_version_and_label_are_mutually_exclusive(self):
        with self.assertRaises(ValueError):
            await get_prompt(self.reader, key=KEY, version="1.2.3", label="stable")
        self.reader.get.assert_not_awaited()

    async def test_missing_version_does_not_fall_back(self):
        self.reader.get.side_effect = FileNotFoundError("missing")
        with self.assertRaises(FileNotFoundError):
            await get_prompt(self.reader, key=KEY, version="9.9.9")
        self.reader.get.assert_awaited_once()
