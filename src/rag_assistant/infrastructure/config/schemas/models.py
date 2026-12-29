"""按用途选择模型，网关地址和凭证由环境配置提供。"""

from typing import Self

from pydantic import Field, PositiveInt, model_validator

from .base import ConfigBase, Name, VersionedConfig


class ModelConfig(ConfigBase):
    model: Name
    timeout_seconds: PositiveInt
    temperature: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    max_tokens: PositiveInt | None = None


class ModelsConfig(VersionedConfig):
    models: dict[Name, ModelConfig]

    @model_validator(mode="after")
    def check_purposes(self) -> Self:
        if not {"chat", "embedding"} <= self.models.keys():
            raise ValueError("必须配置 chat 和 embedding")
        for purpose in ("chat", "decision", "reasoning"):
            model = self.models.get(purpose)
            if model and (model.temperature is None or model.max_tokens is None):
                raise ValueError(f"{purpose} 必须配置 temperature 和 max_tokens")
        return self
