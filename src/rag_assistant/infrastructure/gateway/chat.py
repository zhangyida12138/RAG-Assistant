"""为兼容 OpenAI Chat Completions 的模型保留服务端返回的推理内容。"""

from typing import Any

from langchain_core.outputs import ChatGenerationChunk, ChatResult
from langchain_openai import ChatOpenAI


def _reasoning(data: dict) -> str | None:
    value = data.get("reasoning_content") or data.get("reasoning")
    return value if isinstance(value, str) and value else None


class ReasoningChatModel(ChatOpenAI):
    thinking: bool = False
    output_version: str = "v1"

    @property
    def _default_params(self) -> dict[str, Any]:
        params = super()._default_params
        params["extra_body"] = {
            **(params.get("extra_body") or {}),
            "enable_thinking": self.thinking,
        }
        return params

    def _create_chat_result(
        self, response: Any, generation_info: dict | None = None
    ) -> ChatResult:
        result = super()._create_chat_result(response, generation_info)
        data = response if isinstance(response, dict) else response.model_dump()
        for generation, choice in zip(result.generations, data["choices"]):
            reasoning = _reasoning(choice["message"])
            if reasoning:
                message = generation.message
                blocks = list(message.content_blocks)
                if not any(block["type"] == "reasoning" for block in blocks):
                    blocks.insert(0, {"type": "reasoning", "reasoning": reasoning})
                message.content = blocks
                message.response_metadata["output_version"] = "v1"
                message.additional_kwargs.pop("reasoning_content", None)
        return result

    def _convert_chunk_to_generation_chunk(
        self, chunk: dict, default_chunk_class: type, base_generation_info: dict | None
    ) -> ChatGenerationChunk | None:
        result = super()._convert_chunk_to_generation_chunk(
            chunk, default_chunk_class, base_generation_info
        )
        choices = chunk.get("choices") or chunk.get("chunk", {}).get("choices")
        if result is None or not choices:
            return result
        message = result.message
        reasoning = _reasoning(choices[0].get("delta") or {})
        blocks = []
        if reasoning:
            blocks.append({"type": "reasoning", "reasoning": reasoning, "index": 0})
        if isinstance(message.content, str):
            if message.content:
                blocks.append({"type": "text", "text": message.content, "index": 1})
        else:
            blocks.extend(message.content)
        if blocks:
            message.content = blocks
            message.response_metadata["output_version"] = "v1"
        return result
