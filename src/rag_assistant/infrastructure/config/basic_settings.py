from pydantic_settings import BaseSettings


class BasicSettingsWithEnv(BaseSettings):
    model_config = {
        "env_file": ".env",
        "extra": "ignore",
    }
