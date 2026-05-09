from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_prefix": "", "env_file": ".env"}

    database_url: str = "postgresql://ledger:ledger@localhost:5432/ledger"
    redis_url: str = "redis://localhost:6379/0"


settings = Settings()
