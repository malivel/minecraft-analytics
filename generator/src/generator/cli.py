"""Точка входа: сборка зависимостей, сигналы остановки, запуск."""

from __future__ import annotations

import argparse
import logging
import random
import signal
import threading
from datetime import UTC, datetime
from types import FrameType

from generator.config import get_settings
from generator.generation.anomalies import AnomalyPolicy
from generator.generation.catalog import BLOCKS, ITEMS, build_players
from generator.generation.events import EventGenerator
from generator.repository import ClickHouseRepository
from generator.retry import RetryInterruptedError, RetryPolicy
from generator.service import GeneratorService

logger = logging.getLogger("generator")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="minecraft-generator")
    parser.add_argument("--once", action="store_true", help="один батч и выход")
    args = parser.parse_args(argv)

    settings = get_settings()
    cfg = settings.generator
    logging.basicConfig(
        level=cfg.log_level.upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    stop_event = threading.Event()

    def handle_signal(signum: int, frame: FrameType | None) -> None:
        logger.info("Получен сигнал %s, останавливаюсь после текущего батча", signum)
        stop_event.set()

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    retry = RetryPolicy(
        max_attempts=cfg.retry_max_attempts,
        base_delay=cfg.retry_base_delay_seconds,
        max_delay=cfg.retry_max_delay_seconds,
        backoff_factor=cfg.retry_backoff_factor,
        stop_event=stop_event,
    )
    repository = ClickHouseRepository(settings.clickhouse, retry)

    try:
        repository.connect()
        rng = random.Random(cfg.seed)
        players = build_players(cfg.players_count, rng, datetime.now(UTC))
        repository.seed_dimensions(players, BLOCKS, ITEMS)

        policy = AnomalyPolicy(
            cfg.xray_probability, cfg.dupe_probability, cfg.anomaly_strength, rng)
        generator = EventGenerator(
            player_ids=repository.player_ids(),
            batch_size=cfg.batch_size,
            rng=rng,
            policy=policy,
            first_event_id=repository.last_event_id() + 1,
        )
        GeneratorService(generator, repository, cfg.interval_seconds, stop_event).run(
            once=args.once
        )
    except RetryInterruptedError:
        logger.info("Остановка во время ожидания повтора")
    finally:
        repository.close()
    return 0
