"""Основной цикл: батч событий, запись, пауза; корректная остановка."""

from __future__ import annotations

import logging
import threading
import time
from datetime import UTC, datetime

from generator.generation.events import EventGenerator
from generator.repository import ClickHouseRepository
from generator.retry import RetryInterruptedError

logger = logging.getLogger(__name__)


class GeneratorService:
    def __init__(
        self,
        generator: EventGenerator,
        repository: ClickHouseRepository,
        interval_seconds: float,
        stop_event: threading.Event,
    ) -> None:
        self._generator = generator
        self._repository = repository
        self._interval = interval_seconds
        self._stop_event = stop_event

    def run(self, once: bool = False) -> None:
        batches = 0
        while not self._stop_event.is_set():
            started = time.monotonic()
            blocks, inventory = self._generator.generate_batch(datetime.now(UTC))
            try:
                self._repository.insert_block_events(blocks)
                self._repository.insert_inventory_events(inventory)
            except RetryInterruptedError:
                logger.info("Запись прервана остановкой")
                break
            batches += 1
            logger.info(
                "Батч %d: block_events=%d (аномалий %d), inventory_events=%d (аномалий %d)",
                batches,
                len(blocks),
                sum(e.is_anomaly for e in blocks),
                len(inventory),
                sum(e.is_anomaly for e in inventory),
            )
            if once:
                break
            self._stop_event.wait(max(0.0, self._interval - (time.monotonic() - started)))
        logger.info("Генератор остановлен, записано батчей: %d", batches)
