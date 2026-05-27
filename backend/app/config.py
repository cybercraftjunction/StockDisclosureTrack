from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "DisclosureTrack API"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./disclosure.db"
    cors_origins: str = "http://localhost:3000"
    rate_limit: str = "100/minute"
    environment: str = "development"
    log_level: str = "INFO"
    sec_user_agent: str = "DisclosureTrack/1.0 (your-email@example.com)"
    house_transactions_url: str = (
        "https://house-stock-watcher-data.s3-us-west-2.amazonaws.com/data/all_transactions.json"
    )
    allow_public_sync: bool = True

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
