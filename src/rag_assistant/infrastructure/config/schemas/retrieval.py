from typing import Literal, Self

from pydantic import PositiveInt, model_validator

from .base import ConfigBase, VersionedConfig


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


class RetrievalConfig(VersionedConfig):

    retrieval: Retrieval
