from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./demo.db"
    jwt_secret: str = "demo-secret-change-me"
    jwt_alg: str = "HS256"
    jwt_expire_hours: int = 24
    invite_expire_days: int = 7
    cors_origins: str = "*"

    class Config:
        env_file = ".env"


settings = Settings()
