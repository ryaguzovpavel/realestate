from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Deal Service"
    database_url: str = "postgresql+asyncpg://deal:deal@localhost:5435/deal"
    service_name: str = "deal-service"
    rabbitmq_url: str = "amqp://guest:guest@localhost:5672/"


settings = Settings()
