from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Reporting Service"
    service_name: str = "reporting_service"
    database_url: str = "postgresql+asyncpg://reporting:reporting@localhost:5436/reporting"
    property_service_url: str = "http://localhost:8001"
    deal_service_url: str = "http://localhost:8002"


settings = Settings()
