"""Суточная и недельная активность игроков (чистые функции времени)."""

from __future__ import annotations

from datetime import datetime

MAX_ONLINE_SHARE = 0.5

# Относительная активность по часам суток (0..23): ночью минимум, вечером пик.
_HOURLY: tuple[float, ...] = (
    0.50, 0.35, 0.25, 0.18, 0.15, 0.15, 0.20, 0.28,
    0.35, 0.42, 0.48, 0.52, 0.58, 0.60, 0.60, 0.62,
    0.68, 0.75, 0.85, 0.95, 1.00, 1.00, 0.90, 0.70,
)


def hourly_activity(at: datetime) -> float:
    """Суточный множитель (0.15 ночью, 1.0 вечером), с плавным переходом между часами."""
    hour = at.hour + at.minute / 60.0 + at.second / 3600.0
    low = int(hour)
    frac = hour - low
    start = _HOURLY[low % 24]
    end = _HOURLY[(low + 1) % 24]
    return start + (end - start) * frac


def weekly_activity(at: datetime) -> float:
    """В выходные игроков больше."""
    return 1.25 if at.weekday() >= 5 else 1.0


def activity_factor(at: datetime) -> float:
    return hourly_activity(at) * weekly_activity(at)


def online_players(total: int, at: datetime) -> int:
    """Сколько игроков из справочника сейчас онлайн."""
    share = min(1.0, activity_factor(at) * MAX_ONLINE_SHARE)
    return max(1, round(total * share))
