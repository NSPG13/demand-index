from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env"),
        extra="ignore",
    )

    database_url: str = "postgresql://localhost/demand_index"
    adzuna_app_id: str = ""
    adzuna_app_key: str = ""
    adzuna_country: str = "us"
    openai_api_key: str = ""
    ingestion_interval_minutes: int = 60


settings = Settings()
