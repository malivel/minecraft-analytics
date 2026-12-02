"""Запись справочников и событий в ClickHouse."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import Any

import clickhouse_connect
from clickhouse_connect.driver.client import Client

from generator.config import ClickHouseSettings
from generator.models import Block, BlockEvent, InventoryEvent, Item, Player
from generator.retry import RetryPolicy

logger = logging.getLogger(__name__)

PLAYER_COLUMNS = ["player_id", "nickname", "country", "registered_at"]
BLOCK_COLUMNS = ["block_id", "block_name", "category", "rarity", "hardness"]
ITEM_COLUMNS = ["item_id", "item_name", "stack_size", "category", "base_value"]
BLOCK_EVENT_COLUMNS = [
    "event_id",
    "event_time",
    "player_id",
    "block_id",
    "dimension",
    "action",
    "y_coord",
    "level",
    "points",
    "is_anomaly",
]
INVENTORY_EVENT_COLUMNS = [
    "event_id",
    "event_time",
    "player_id",
    "item_id",
    "amount_delta",
    "change_reason",
    "is_anomaly",
]


class ClickHouseRepository:
    def __init__(self, settings: ClickHouseSettings, retry: RetryPolicy) -> None:
        self._settings = settings
        self._retry = retry
        self._client: Client | None = None

    @property
    def client(self) -> Client:
        if self._client is None:
            raise RuntimeError("Нет подключения: сначала вызовите connect()")
        return self._client

    def connect(self) -> None:
        self._client = self._retry.call(self._open, "подключение к ClickHouse")
        logger.info("Подключено к ClickHouse %s:%s", self._settings.host, self._settings.port)

    def _open(self) -> Client:
        s = self._settings
        return clickhouse_connect.get_client(
            host=s.host,
            port=s.port,
            username=s.user,
            password=s.password,
            database=s.db,
        )

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None

    # --- справочники -------------------------------------------------------

    def seed_dimensions(
        self, players: Sequence[Player], blocks: Sequence[Block], items: Sequence[Item]
    ) -> None:
        """Заполняет справочники, только если они пустые (без дублей при перезапуске)."""
        self._seed(
            "dim_players",
            PLAYER_COLUMNS,
            [[p.player_id, p.nickname, p.country, p.registered_at] for p in players],
        )
        self._seed(
            "dim_blocks",
            BLOCK_COLUMNS,
            [
                [b.block_id, b.block_name, b.category.value, b.rarity.value, b.hardness]
                for b in blocks
            ],
        )
        self._seed(
            "dim_items",
            ITEM_COLUMNS,
            [
                [i.item_id, i.item_name, i.stack_size, i.category.value, i.base_value]
                for i in items
            ],
        )

    def _seed(self, table: str, columns: list[str], rows: list[list[Any]]) -> None:
        def operation() -> None:
            total = self.client.query(f"SELECT count() FROM {table}").result_rows[0][0]
            if total == 0:
                self.client.insert(table, rows, column_names=columns)
                logger.info("Справочник %s заполнен: %d строк", table, len(rows))
            else:
                logger.info("Справочник %s уже заполнен (%d строк)", table, total)

        self._retry.call(operation, f"заполнение {table}")

    def player_ids(self) -> list[int]:
        def operation() -> list[int]:
            rows = self.client.query("SELECT player_id FROM dim_players ORDER BY player_id")
            return [int(row[0]) for row in rows.result_rows]

        return self._retry.call(operation, "чтение игроков")

    def last_event_id(self) -> int:
        """Максимальный event_id в обеих таблицах (чтобы после перезапуска не было повторов)."""

        def operation() -> int:
            rows = self.client.query(
                "SELECT greatest("
                "(SELECT max(event_id) FROM block_events), "
                "(SELECT max(event_id) FROM inventory_events))"
            )
            return int(rows.result_rows[0][0])

        return self._retry.call(operation, "чтение последнего event_id")

    # --- события -----------------------------------------------------------

    def insert_block_events(self, events: Sequence[BlockEvent]) -> None:
        if not events:
            return
        rows = [
            [
                e.event_id,
                e.event_time,
                e.player_id,
                e.block_id,
                e.dimension.value,
                e.action.value,
                e.y_coord,
                e.level,
                e.points,
                e.is_anomaly,
            ]
            for e in events
        ]
        self._retry.call(
            lambda: self.client.insert("block_events", rows, column_names=BLOCK_EVENT_COLUMNS),
            "запись block_events",
        )

    def insert_inventory_events(self, events: Sequence[InventoryEvent]) -> None:
        if not events:
            return
        rows = [
            [
                e.event_id,
                e.event_time,
                e.player_id,
                e.item_id,
                e.amount_delta,
                e.change_reason.value,
                e.is_anomaly,
            ]
            for e in events
        ]
        self._retry.call(
            lambda: self.client.insert(
                "inventory_events", rows, column_names=INVENTORY_EVENT_COLUMNS
            ),
            "запись inventory_events",
        )
