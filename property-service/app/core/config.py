from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Property Service"
    database_url: str = "postgresql+asyncpg://property:property@localhost:5434/property"
    service_name: str = "property-service"
    rabbitmq_url: str = "amqp://guest:guest@localhost:5672/"


settings = Settings()
