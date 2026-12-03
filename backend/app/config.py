from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    app_name: str = "Wayfinder API"
    api_prefix: str = "/api"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    geocoder_base_url: str = "https://nominatim.openstreetmap.org"
    router_base_url: str = "https://valhalla1.openstreetmap.de"
    overpass_base_url: str = "https://maps.vk.com/osm/tools/overpass/api/interpreter"
    wayfinder_user_agent: str = "Wayfinder/0.2 (development)"
    provider_timeout_seconds: float = 20.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
