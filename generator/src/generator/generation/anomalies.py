"""Политика аномалий: X-Ray сессии и дюп предметов."""

from __future__ import annotations

import enum
import random
from dataclasses import dataclass

XRAY_MIN_TICKS = 20
XRAY_MAX_TICKS = 60


class DupeKind(enum.StrEnum):
    """Вид дюпа: лишний предмет из сундука или выпадение без добычи руды."""

    CHEST = "chest"
    GHOST_DROP = "ghost_drop"


@dataclass(slots=True)
class XRaySession:
    player_id: int
    ticks_left: int


class AnomalyPolicy:
    """Решает, когда начинается X-Ray сессия или дюп, и хранит активных читеров."""

    def __init__(
        self,
        xray_probability: float,
        dupe_probability: float,
        strength: float,
        rng: random.Random,
    ) -> None:
        self._xray_probability = xray_probability
        self._dupe_probability = dupe_probability
        self._strength = strength
        self._rng = rng
        self._sessions: list[XRaySession] = []

    @property
    def strength(self) -> float:
        """Сила аномалии (множитель)."""
        return self._strength

    def tick_xray(self, candidates: list[int]) -> list[int]:
        """Возможно начинает новую сессию; возвращает читеров, активных в этом тике."""
        busy = {s.player_id for s in self._sessions}
        free = [p for p in candidates if p not in busy]
        if free and self._rng.random() < self._xray_probability:
            duration = self._rng.randint(XRAY_MIN_TICKS, XRAY_MAX_TICKS)
            self._sessions.append(XRaySession(self._rng.choice(free), duration))

        active = [s.player_id for s in self._sessions]
        for session in self._sessions:
            session.ticks_left -= 1
        self._sessions = [s for s in self._sessions if s.ticks_left > 0]
        return active

    def decide_dupe(self, candidates: list[int]) -> tuple[int, DupeKind] | None:
        """Игрок и вид дюпа для этого тика или None."""
        if not candidates or self._rng.random() >= self._dupe_probability:
            return None
        return self._rng.choice(candidates), self._rng.choice(list(DupeKind))
