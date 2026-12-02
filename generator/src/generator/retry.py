"""Повторные попытки с экспоненциальным backoff и джиттером."""

from __future__ import annotations

import logging
import random
import threading
from collections.abc import Callable

logger = logging.getLogger(__name__)


class RetryExhaustedError(Exception):
    """Все попытки исчерпаны."""


class RetryInterruptedError(Exception):
    """Ожидание между попытками прервано сигналом остановки."""


class RetryPolicy:
    def __init__(
        self,
        max_attempts: int,
        base_delay: float,
        max_delay: float,
        backoff_factor: float,
        stop_event: threading.Event,
        rng: random.Random | None = None,
    ) -> None:
        self._max_attempts = max_attempts
        self._base_delay = base_delay
        self._max_delay = max_delay
        self._backoff_factor = backoff_factor
        self._stop_event = stop_event
        self._rng = rng or random.Random()

    def delay_for(self, attempt: int) -> float:
        """Задержка после неудачной попытки номер attempt (с джиттером 50-100%)."""
        delay = min(self._max_delay, self._base_delay * self._backoff_factor ** (attempt - 1))
        return delay * (0.5 + self._rng.random() / 2)

    def call[T](self, func: Callable[[], T], description: str) -> T:
        for attempt in range(1, self._max_attempts + 1):
            try:
                return func()
            except Exception as exc:
                if attempt == self._max_attempts:
                    raise RetryExhaustedError(
                        f"{description}: все {self._max_attempts} попыток не удались"
                    ) from exc
                delay = self.delay_for(attempt)
                logger.warning(
                    "%s: попытка %d/%d не удалась (%s), повтор через %.1f с",
                    description,
                    attempt,
                    self._max_attempts,
                    exc,
                    delay,
                )
                if self._stop_event.wait(delay):
                    raise RetryInterruptedError(description) from exc
        raise RuntimeError("недостижимо")
