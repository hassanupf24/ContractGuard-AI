from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    POSTGRES_USER: str = "contractguard"
    POSTGRES_PASSWORD: str = "contractguard_pass"
    POSTGRES_DB: str = "contractguard"
    DB_URL: str = "postgresql+asyncpg://contractguard:contractguard_pass@localhost:5432/contractguard"
    
    REDIS_URL: str = "redis://localhost:6379/0"
    
    OPENAI_API_KEY: str = ""
    
    SECRET_KEY: str = "super_secret_key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()
