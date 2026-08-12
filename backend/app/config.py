from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Radiation Detector Platform"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # InfluxDB
    INFLUX_URL: str = "http://localhost:8086"
    INFLUX_TOKEN: str = "my-super-secret-admin-token"
    INFLUX_ORG: str = "radiation-org"
    INFLUX_BUCKET: str = "readings"

    # Auth
    SECRET_KEY: str = "change-me-in-production-use-strong-random"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    DEFAULT_ADMIN_EMAIL: str = "admin@test.com"
    DEFAULT_ADMIN_PASSWORD: str = "admin123"
    DEFAULT_ADMIN_NAME: str = "Admin"

    # Device
    DEFAULT_CPM_TO_USV_FACTOR: float = 0.0057  # SBM-20 / J305, calibrated vs Cs-137
    DEAD_TIME_US: float = 190.0  # SBM-20 datasheet; LND-712 is 90 us

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()