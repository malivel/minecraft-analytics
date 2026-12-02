"""Генерация событий добычи блоков, изменений инвентаря и аномалий."""

from __future__ import annotations

import math
import random
from collections import Counter
from datetime import datetime, timedelta
from itertools import count

from generator.generation.anomalies import AnomalyPolicy, DupeKind
from generator.generation.catalog import (
    BLOCK_BY_ID,
    DROPS,
    ITEM_BY_ID,
    RULES_BY_DIM,
    block_points,
    sample_block,
    sample_dimension,
)
from generator.generation.seasonality import activity_factor, online_players
from generator.models import (
    Block,
    BlockAction,
    BlockCategory,
    BlockEvent,
    ChangeReason,
    Dimension,
    InventoryEvent,
    ItemCategory,
    Rarity,
)

RAW_IRON_ID = 3
EMERALD_ID = 9
IRON_PICKAXE_ID = 15
VALUABLE_ITEM_IDS = (8, 9, 10)

BREAK_PROBABILITY = 0.9
ECONOMY_EVENT_PROBABILITY = 0.04
TRADE_LOT = 16
CHEST_ITEM_IDS = (1, 2, 3, 4, 11)
ECONOMY_KINDS = ("craft", "trade", "chest", "death")
ECONOMY_WEIGHTS = (35, 30, 30, 5)

XRAY_EVENTS_PER_TICK = 5

_XRAY_RULES = tuple(
    r
    for r in RULES_BY_DIM[Dimension.OVERWORLD]
    if BLOCK_BY_ID[r.block_id].category is BlockCategory.ORE
    and BLOCK_BY_ID[r.block_id].rarity is not Rarity.COMMON
)
_XRAY_WEIGHTS = [r.weight for r in _XRAY_RULES]


def level_for(xp: int) -> int:
    """Уровень игрока по накопленному опыту."""
    return 1 + int(math.sqrt(xp / 20))


class EventGenerator:
    """Создаёт события добычи, вытекающие изменения инвентаря и аномалии."""

    def __init__(
        self,
        player_ids: list[int],
        batch_size: int,
        rng: random.Random,
        policy: AnomalyPolicy,
        first_event_id: int = 1,
    ) -> None:
        self._player_ids = player_ids
        self._batch_size = batch_size
        self._rng = rng
        self._policy = policy
        self._event_ids = count(first_event_id)
        self._xp: dict[int, int] = {pid: rng.randint(0, 3000) for pid in player_ids}
        self._inventory: dict[int, Counter[int]] = {pid: Counter() for pid in player_ids}

    def generate_batch(self, now: datetime) -> tuple[list[BlockEvent], list[InventoryEvent]]:
        """Один батч: события за последнюю секунду (обычные и аномальные)."""
        rng = self._rng
        events_count = max(1, round(self._batch_size * activity_factor(now)))
        online = rng.sample(self._player_ids, online_players(len(self._player_ids), now))
        base = now.replace(microsecond=0)

        cheaters = self._policy.tick_xray(online)
        cheater_set = set(cheaters)
        pool = [p for p in online if p not in cheater_set]

        block_events: list[BlockEvent] = []
        inventory_events: list[InventoryEvent] = []

        if pool:
            for _ in range(events_count):
                player_id = rng.choice(pool)
                ts = self._random_ts(base)
                block_event, drops = self._mine(player_id, ts)
                block_events.append(block_event)
                inventory_events.extend(drops)
                if rng.random() < ECONOMY_EVENT_PROBABILITY:
                    inventory_events.extend(self._economy_events(player_id, ts))

        xray_events = max(1, round(XRAY_EVENTS_PER_TICK * self._policy.strength))
        for player_id in cheaters:
            for _ in range(xray_events):
                block_event, drops = self._xray_mine(player_id, self._random_ts(base))
                block_events.append(block_event)
                inventory_events.extend(drops)

        dupe = self._policy.decide_dupe(online)
        if dupe is not None:
            player_id, kind = dupe
            inventory_events.extend(self._dupe_events(player_id, kind, self._random_ts(base)))

        return block_events, inventory_events

    def _random_ts(self, base: datetime) -> datetime:
        return base - timedelta(milliseconds=self._rng.randint(0, 999))

    def _mine(self, player_id: int, ts: datetime) -> tuple[BlockEvent, list[InventoryEvent]]:
        dimension = sample_dimension(self._rng)
        block, y = sample_block(dimension, self._rng)
        is_break = self._rng.random() < BREAK_PROBABILITY
        return self._record_mining(player_id, ts, block, dimension, y, is_break, False)

    def _xray_mine(self, player_id: int, ts: datetime) -> tuple[BlockEvent, list[InventoryEvent]]:
        """X-Ray: только редкие руды на глубине, камень не копается."""
        rule = self._rng.choices(_XRAY_RULES, weights=_XRAY_WEIGHTS)[0]
        y = self._rng.randint(rule.y_min, rule.y_max)
        block = BLOCK_BY_ID[rule.block_id]
        return self._record_mining(player_id, ts, block, rule.dimension, y, True, True)

    def _record_mining(
        self,
        player_id: int,
        ts: datetime,
        block: Block,
        dimension: Dimension,
        y: int,
        is_break: bool,
        is_anomaly: bool,
    ) -> tuple[BlockEvent, list[InventoryEvent]]:
        points = block_points(block) if is_break else 0
        self._xp[player_id] += points

        event = BlockEvent(
            event_id=next(self._event_ids),
            event_time=ts,
            player_id=player_id,
            block_id=block.block_id,
            dimension=dimension,
            action=BlockAction.BREAK if is_break else BlockAction.PLACE,
            y_coord=y,
            level=level_for(self._xp[player_id]),
            points=points,
            is_anomaly=is_anomaly,
        )

        drops: list[InventoryEvent] = []
        if is_break:
            rule = DROPS[block.block_id]
            amount = self._rng.randint(rule.min_amount, rule.max_amount)
            drops.append(
                self._inventory_event(
                    player_id, ts, rule.item_id, amount, ChangeReason.BLOCK_DROP
                )
            )
        return event, drops

    def _inventory_event(
        self,
        player_id: int,
        ts: datetime,
        item_id: int,
        delta: int,
        reason: ChangeReason,
        is_anomaly: bool = False,
    ) -> InventoryEvent:
        self._inventory[player_id][item_id] += delta
        return InventoryEvent(
            event_id=next(self._event_ids),
            event_time=ts,
            player_id=player_id,
            item_id=item_id,
            amount_delta=delta,
            change_reason=reason,
            is_anomaly=is_anomaly,
        )

    def _dupe_events(
        self, player_id: int, kind: DupeKind, ts: datetime
    ) -> list[InventoryEvent]:
        """Дюп: ценные предметы появляются из сундука или без добычи руды."""
        rng = self._rng
        strength = self._policy.strength
        events: list[InventoryEvent] = []
        for _ in range(rng.randint(2, 4)):
            item_id = rng.choice(VALUABLE_ITEM_IDS)
            if kind is DupeKind.CHEST:
                reason = ChangeReason.CHEST
                amount = max(1, round(rng.randint(8, 16) * strength))
            else:
                reason = ChangeReason.BLOCK_DROP
                amount = max(1, round(rng.randint(2, 5) * strength))
            events.append(self._inventory_event(player_id, ts, item_id, amount, reason, True))
        return events

    def _economy_events(self, player_id: int, ts: datetime) -> list[InventoryEvent]:
        """Крафт, торговля, находка в сундуке или потери при смерти."""
        rng = self._rng
        stock = self._inventory[player_id]
        kind = rng.choices(ECONOMY_KINDS, weights=ECONOMY_WEIGHTS)[0]

        if kind == "craft":
            if stock[RAW_IRON_ID] < 3:
                return []
            return [
                self._inventory_event(player_id, ts, RAW_IRON_ID, -3, ChangeReason.CRAFT),
                self._inventory_event(player_id, ts, IRON_PICKAXE_ID, 1, ChangeReason.CRAFT),
            ]

        if kind == "trade":
            sellable = [
                item_id
                for item_id, amount in stock.items()
                if amount >= TRADE_LOT
                and item_id != EMERALD_ID
                and ITEM_BY_ID[item_id].category is ItemCategory.RESOURCE
            ]
            if not sellable:
                return []
            item_id = rng.choice(sellable)
            return [
                self._inventory_event(player_id, ts, item_id, -TRADE_LOT, ChangeReason.TRADE),
                self._inventory_event(player_id, ts, EMERALD_ID, 1, ChangeReason.TRADE),
            ]

        if kind == "chest":
            item_id = rng.choice(CHEST_ITEM_IDS)
            amount = rng.randint(1, 8)
            return [self._inventory_event(player_id, ts, item_id, amount, ChangeReason.CHEST)]

        owned = [item_id for item_id, amount in stock.items() if amount > 0]
        if not owned:
            return []
        lost = rng.sample(owned, k=min(3, len(owned)))
        return [
            self._inventory_event(
                player_id, ts, item_id, -max(1, stock[item_id] // 2), ChangeReason.DEATH
            )
            for item_id in lost
        ]
