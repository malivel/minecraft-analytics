"""Конфигурация генератора из переменных окружения и файла .env."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILES = ("../.env", ".env")


class ClickHouseSettings(BaseSettings):
    """Подключение к ClickHouse (префикс CLICKHOUSE_*)."""

    model_config = SettingsConfigDict(
        env_prefix="CLICKHOUSE_",
        env_file=ENV_FILES,
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    host: str = Field(default="localhost")
    port: int = Field(default=8123, ge=1, le=65535)
    db: str = Field(default="minecraft")
    user: str = Field(default="analytics")
    password: str = Field(default="")


class GeneratorSettings(BaseSettings):
    """Настройки генератора (префикс GENERATOR_*)."""

    model_config = SettingsConfigDict(
        env_prefix="GENERATOR_",
        env_file=ENV_FILES,
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    batch_size: int = Field(default=200, ge=1, description="Событий добычи в одном батче")
    interval_seconds: float = Field(default=1.0, ge=0.0, description="Пауза между батчами")
    seed: int = Field(default=42, description="Seed для воспроизводимости")
    players_count: int = Field(default=200, ge=1, description="Число игроков в справочнике")

    xray_probability: float = Field(
        default=0.01, ge=0.0, le=1.0, description="Вероятность старта X-Ray сессии за тик"
    )
    dupe_probability: float = Field(
        default=0.01, ge=0.0, le=1.0, description="Вероятность дюпа за тик"
    )
    anomaly_strength: float = Field(default=3.0, ge=1.0, description="Сила аномалии")

    log_level: str = Field(default="INFO")

    retry_max_attempts: int = Field(default=5, ge=1)
    retry_base_delay_seconds: float = Field(default=0.5, ge=0.0)
    retry_max_delay_seconds: float = Field(default=30.0, ge=0.0)
    retry_backoff_factor: float = Field(default=2.0, ge=1.0)


@dataclass(frozen=True, slots=True)
class Settings:
    generator: GeneratorSettings
    clickhouse: ClickHouseSettings


@lru_cache
def get_settings() -> Settings:
    return Settings(generator=GeneratorSettings(), clickhouse=ClickHouseSettings())
