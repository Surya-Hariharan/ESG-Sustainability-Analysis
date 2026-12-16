from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "ESG Analytics API"
    VERSION: str = "2.0.0"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "esg_db"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = ""

    NEWS_API_KEY: str = ""
    GROQ_API_KEY: str = ""

    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0

    CORS_ORIGINS_STR: str = "http://localhost:8080,http://127.0.0.1:8080,http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173"
    ALLOWED_HOSTS_STR: str = "localhost,127.0.0.1"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def CORS_ORIGINS(self) -> list[str]:
        return [value.strip() for value in self.CORS_ORIGINS_STR.split(",") if value.strip()]

    @property
    def ALLOWED_HOSTS(self) -> list[str]:
        return [value.strip() for value in self.ALLOWED_HOSTS_STR.split(",") if value.strip()]


settings = Settings()
