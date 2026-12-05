from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Users Service"
    service_name: str = "users_service"
    database_url: str = "postgresql+asyncpg://users:users@localhost:5438/users"
    rabbitmq_url: str = "amqp://guest:guest@localhost:5672/"
    deal_service_url: str = "http://localhost:8002"
    jwt_secret: str = "realestate-dev-jwt-secret-change-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24
    admin_email: str = "admin@perm-realty.example"
    admin_password: str = "AdminPerm2025!"
    admin_full_name: str = "Администратор системы"


settings = Settings()
