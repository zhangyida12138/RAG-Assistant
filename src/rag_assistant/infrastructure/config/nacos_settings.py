from pydantic import field_validator

from .basic_settings import BasicSettingsWithEnv


class NacosSettings(BasicSettingsWithEnv):
    server_address: str = ""
    namespace_id: str = "local"
    username: str = ""
    password: str = ""
    ttl: int = 0

    model_config = {"env_prefix": "NACOS_"}


nacos_settings = NacosSettings()
