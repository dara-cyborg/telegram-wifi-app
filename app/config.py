from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    telegram_bot_token: str
    telegram_group_chat_id: str
    admin_telegram_id: int | None = None
    admin_telegram_ids: str | None = None
    timezone: str = "Asia/Phnom_Penh"
    database_path: str = "./data/tracker.db"
    dev_mode: bool = False
    port: int = 8001
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @model_validator(mode="after")
    def require_admin_ids(self):
        if not self.admin_ids:
            raise ValueError("Configure ADMIN_TELEGRAM_IDS or ADMIN_TELEGRAM_ID")
        return self

    @property
    def admin_ids(self) -> frozenset[int]:
        ids = set()
        if self.admin_telegram_id is not None:
            ids.add(self.admin_telegram_id)
        if self.admin_telegram_ids:
            try:
                ids.update(
                    int(value.strip())
                    for value in self.admin_telegram_ids.split(",")
                    if value.strip()
                )
            except ValueError as error:
                raise ValueError("ADMIN_TELEGRAM_IDS must be comma-separated integers") from error
        return frozenset(ids)

    @property
    def dev_admin_id(self) -> int:
        if self.admin_telegram_id is not None:
            return self.admin_telegram_id
        return min(self.admin_ids)


@lru_cache
def get_settings() -> Settings:
    return Settings()
