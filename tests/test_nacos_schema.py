"""验证 Nacos 的内部类型约束和日志展示边界。"""

from unittest import TestCase

from pydantic import ValidationError

from rag_assistant.infrastructure.config.nacos.nacos_schema import (
    ConfigEntry,
    PromptTemplate,
    ResourceInfo,
)


class SchemaTests(TestCase):
    def test_config_content_hidden(self):
        entry = ConfigEntry(group="demo", data_id="demo.yaml", content="private-body")
        self.assertIsNone(entry.md5)
        self.assertNotIn("private-body", repr(entry))
        self.assertNotIn("private-body", str(entry))

    def test_prompt_requires_resolved_version(self):
        with self.assertRaises(ValidationError):
            PromptTemplate.model_validate({"key": "qa", "template": "demo", "variables": []})

    def test_prompt_template_hidden(self):
        prompt = PromptTemplate(key="qa", version="1", template="private-template", variables=())
        self.assertNotIn("private-template", repr(prompt))
        self.assertNotIn("private-template", str(prompt))

    def test_resource_metadata_hidden(self):
        info = ResourceInfo(name="qa", metadata={"detail": ["private-meta"]})
        self.assertIsNone(info.version)
        self.assertNotIn("private-meta", repr(info))
        self.assertNotIn("private-meta", str(info))

    def test_resource_metadata_must_be_json_compatible(self):
        with self.assertRaises(ValidationError):
            ResourceInfo.model_validate({"name": "qa", "metadata": {"invalid": object()}})
