from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    anthropic_api_key: str
    db_host: str = "localhost"
    db_port: int = 3306
    db_user: str
    db_password: str
    db_name: str = "tertulia_db"
    # D19: modelo del compresor por modo; en reflexion el acta es la memoria de patrones (D17).
    compressor_model_default: str = "claude-haiku-4-5-20251001"
    compressor_model_reflexion: str = "claude-sonnet-4-6"


settings = Settings()
