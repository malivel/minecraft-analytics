"""Доменные модели: справочники и события (зеркало SQL-таблиц ClickHouse)."""

from __future__ import annotations

import enum
from dataclasses import dataclass
from datetime import datetime


class Dimension(enum.StrEnum):
    OVERWORLD = "overworld"
    NETHER = "nether"
    END = "end"


class BlockAction(enum.StrEnum):
    BREAK = "break"
    PLACE = "place"


class BlockCategory(enum.StrEnum):
    STONE = "stone"
    ORE = "ore"
    WOOD = "wood"


class Rarity(enum.StrEnum):
    COMMON = "common"
    RARE = "rare"
    EPIC = "epic"


class ItemCategory(enum.StrEnum):
    RESOURCE = "resource"
    TOOL = "tool"
    ARMOR = "armor"


class ChangeReason(enum.StrEnum):
    BLOCK_DROP = "block_drop"
    CRAFT = "craft"
    CHEST = "chest"
    TRADE = "trade"
    DEATH = "death"


@dataclass(frozen=True, slots=True)
class Player:
    player_id: int
    nickname: str
    country: str
    registered_at: datetime


@dataclass(frozen=True, slots=True)
class Block:
    block_id: int
    block_name: str
    category: BlockCategory
    rarity: Rarity
    hardness: float


@dataclass(frozen=True, slots=True)
class Item:
    item_id: int
    item_name: str
    stack_size: int
    category: ItemCategory
    base_value: float


@dataclass(frozen=True, slots=True)
class BlockEvent:
    event_id: int
    event_time: datetime
    player_id: int
    block_id: int
    dimension: Dimension
    action: BlockAction
    y_coord: int
    level: int
    points: int
    is_anomaly: bool


@dataclass(frozen=True, slots=True)
class InventoryEvent:
    event_id: int
    event_time: datetime
    player_id: int
    item_id: int
    amount_delta: int
    change_reason: ChangeReason
    is_anomaly: bool
