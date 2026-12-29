from .basic_settings import BasicSettingsWithEnv


class OpenAISettings(BasicSettingsWithEnv):
    api_key: str = ""
    base_url: str = ""
    default_model: str = "qwen"
    embedding_model: str = "embedding"

    model_config = {
        "env_prefix": "OPENAI_AGENT_",
    }


openai_settings = OpenAISettings()
