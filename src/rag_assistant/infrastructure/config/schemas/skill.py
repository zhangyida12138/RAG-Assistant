"""普通 Skill YAML 的声明结构。此处不执行实现或授予权限。"""

from typing import Literal, Self

from pydantic import JsonValue, model_validator

from .base import ConfigBase, Name, VersionedConfig


class InputSchema(ConfigBase):
    type: Literal["object"]
    properties: dict[Name, dict[str, JsonValue]]
    required: list[Name]

    @model_validator(mode="after")
    def check_required(self) -> Self:
        if not set(self.required) <= self.properties.keys():
            raise ValueError("required 包含未声明的参数")
        return self


class Scope(ConfigBase):
    requires_authenticated_user: bool


class SkillConfig(VersionedConfig):
    id: Name
    enabled: bool
    implementation: Name
    prompt_version: Name
    input_schema: InputSchema
    scope: Scope
