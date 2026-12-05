from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Notification Service"
    service_name: str = "notification-service"
    database_url: str = "postgresql+asyncpg://notification:notification@localhost:5437/notification"
    rabbitmq_url: str = "amqp://guest:guest@localhost:5672/"
    jwt_secret: str = "realestate-dev-jwt-secret-change-in-production"
    jwt_algorithm: str = "HS256"


settings = Settings()
