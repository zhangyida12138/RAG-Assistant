"""业务配置统一拒绝未知字段、隐式转换与不支持的结构版本。"""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator

Name = Annotated[str, StringConstraints(min_length=1, pattern=r"\S")]


class ConfigBase(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, frozen=True, hide_input_in_errors=True
    )


class VersionedConfig(ConfigBase):
    version: Literal[1]

    @field_validator("version", mode="before")
    @classmethod
    def check_integer(cls, value: object) -> int:
        if type(value) is not int:
            raise ValueError("版本必须为整数")
        return value
