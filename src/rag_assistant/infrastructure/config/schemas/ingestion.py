"""文档切分、向量批处理、Worker 与文件限制。"""

from typing import Self

from pydantic import Field, NonNegativeInt, PositiveInt, model_validator

from .base import ConfigBase, Name, VersionedConfig


class Chunk(ConfigBase):
    strategy: Name
    size_tokens: PositiveInt
    overlap_tokens: NonNegativeInt

    @model_validator(mode="after")
    def check_overlap(self) -> Self:
        if self.overlap_tokens >= self.size_tokens:
            raise ValueError("重叠长度必须小于切分长度")
        return self


class Embedding(ConfigBase):
    batch_size: PositiveInt
    max_retries: NonNegativeInt


class Worker(ConfigBase):
    concurrency: PositiveInt


class FileLimits(ConfigBase):
    max_size_mb: PositiveInt
    allowed_extensions: list[Name] = Field(min_length=1)


class Ingestion(ConfigBase):
    chunk: Chunk
    embedding: Embedding
    worker: Worker
    file: FileLimits


class IngestionConfig(VersionedConfig):
    ingestion: Ingestion
