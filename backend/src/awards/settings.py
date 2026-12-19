from pathlib import Path
from urllib.parse import urlsplit

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AWARDS_", env_file=PROJECT / ".env", extra="ignore"
    )

    site_url: str = "http://127.0.0.1:5173"
    database_url: str = f"sqlite:///{PROJECT / '.local' / 'awards.db'}"
    storage_dir: Path = PROJECT / ".local" / "media"
    run_icon_worker: bool = False
    media_accel_redirect: bool = False
    telegram_bot_token: SecretStr = SecretStr("")
    telegram_bot_username: str = ""
    telegram_client_id: str = ""
    telegram_client_secret: SecretStr = SecretStr("")
    admin_token: SecretStr = SecretStr("")
    openrouter_api_key: SecretStr = SecretStr("")
    openrouter_image_model: str = "bytedance-seed/seedream-4.5"
    storage_bucket: str = ""
    storage_endpoint: str = ""
    storage_region: str = "us-east-1"
    upload_limit: int = 50 * 1024 * 1024

    @model_validator(mode="after")
    def validate_origin(self):
        origin = urlsplit(self.site_url)
        if origin.scheme not in {"https", "http"} or not origin.hostname or origin.path:
            raise ValueError("AWARDS_SITE_URL must be an origin with no trailing slash")
        if origin.query or origin.fragment or origin.username:
            raise ValueError("AWARDS_SITE_URL must be an origin")
        local = origin.hostname in {"localhost", "127.0.0.1", "::1"}
        if not local and origin.scheme != "https":
            raise ValueError("Public origins require HTTPS")
        return self

    @property
    def secure_cookies(self) -> bool:
        return self.site_url.startswith("https://")

    @property
    def telegram_widget_configured(self) -> bool:
        return bool(self.telegram_bot_username and self.telegram_bot_token.get_secret_value())

    @property
    def telegram_configured(self) -> bool:
        return bool(self.telegram_client_id and self.telegram_client_secret.get_secret_value())


settings = Settings()
