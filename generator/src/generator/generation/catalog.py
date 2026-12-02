"""Справочники и правила мира: блоки, предметы, игроки, появление блоков, выпадения."""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime, timedelta

from generator.models import (
    Block,
    BlockCategory,
    Dimension,
    Item,
    ItemCategory,
    Player,
    Rarity,
)

BLOCKS: tuple[Block, ...] = (
    Block(1, "stone", BlockCategory.STONE, Rarity.COMMON, 1.5),
    Block(2, "deepslate", BlockCategory.STONE, Rarity.COMMON, 3.0),
    Block(3, "andesite", BlockCategory.STONE, Rarity.COMMON, 1.5),
    Block(4, "coal_ore", BlockCategory.ORE, Rarity.COMMON, 3.0),
    Block(5, "iron_ore", BlockCategory.ORE, Rarity.COMMON, 3.0),
    Block(6, "copper_ore", BlockCategory.ORE, Rarity.COMMON, 3.0),
    Block(7, "gold_ore", BlockCategory.ORE, Rarity.RARE, 3.0),
    Block(8, "redstone_ore", BlockCategory.ORE, Rarity.RARE, 3.0),
    Block(9, "lapis_ore", BlockCategory.ORE, Rarity.RARE, 3.0),
    Block(10, "diamond_ore", BlockCategory.ORE, Rarity.EPIC, 3.0),
    Block(11, "emerald_ore", BlockCategory.ORE, Rarity.EPIC, 3.0),
    Block(12, "ancient_debris", BlockCategory.ORE, Rarity.EPIC, 30.0),
    Block(13, "oak_log", BlockCategory.WOOD, Rarity.COMMON, 2.0),
    Block(14, "birch_log", BlockCategory.WOOD, Rarity.COMMON, 2.0),
    Block(15, "netherrack", BlockCategory.STONE, Rarity.COMMON, 0.4),
    Block(16, "end_stone", BlockCategory.STONE, Rarity.COMMON, 3.0),
)

ITEMS: tuple[Item, ...] = (
    Item(1, "cobblestone", 64, ItemCategory.RESOURCE, 0.1),
    Item(2, "coal", 64, ItemCategory.RESOURCE, 1.0),
    Item(3, "raw_iron", 64, ItemCategory.RESOURCE, 2.0),
    Item(4, "raw_copper", 64, ItemCategory.RESOURCE, 1.5),
    Item(5, "raw_gold", 64, ItemCategory.RESOURCE, 5.0),
    Item(6, "redstone", 64, ItemCategory.RESOURCE, 3.0),
    Item(7, "lapis_lazuli", 64, ItemCategory.RESOURCE, 4.0),
    Item(8, "diamond", 64, ItemCategory.RESOURCE, 50.0),
    Item(9, "emerald", 64, ItemCategory.RESOURCE, 40.0),
    Item(10, "netherite_scrap", 64, ItemCategory.RESOURCE, 100.0),
    Item(11, "oak_log", 64, ItemCategory.RESOURCE, 0.5),
    Item(12, "birch_log", 64, ItemCategory.RESOURCE, 0.5),
    Item(13, "netherrack", 64, ItemCategory.RESOURCE, 0.1),
    Item(14, "end_stone", 64, ItemCategory.RESOURCE, 0.2),
    Item(15, "iron_pickaxe", 1, ItemCategory.TOOL, 20.0),
    Item(16, "diamond_pickaxe", 1, ItemCategory.TOOL, 120.0),
    Item(17, "iron_chestplate", 1, ItemCategory.ARMOR, 60.0),
    Item(18, "diamond_chestplate", 1, ItemCategory.ARMOR, 250.0),
)

BLOCK_BY_ID: dict[int, Block] = {b.block_id: b for b in BLOCKS}
ITEM_BY_ID: dict[int, Item] = {i.item_id: i for i in ITEMS}


@dataclass(frozen=True, slots=True)
class SpawnRule:
    """Где и как часто встречается блок."""

    block_id: int
    dimension: Dimension
    y_min: int
    y_max: int
    weight: float


# Редкие и эпические руды в Верхнем мире только на y < 0 (исключение: древние обломки в Незере).
_RULES: tuple[SpawnRule, ...] = (
    SpawnRule(1, Dimension.OVERWORLD, 0, 64, 30.0),
    SpawnRule(2, Dimension.OVERWORLD, -64, -1, 22.0),
    SpawnRule(3, Dimension.OVERWORLD, 0, 64, 8.0),
    SpawnRule(4, Dimension.OVERWORLD, 0, 96, 6.0),
    SpawnRule(5, Dimension.OVERWORLD, -16, 64, 5.0),
    SpawnRule(6, Dimension.OVERWORLD, 0, 48, 4.0),
    SpawnRule(7, Dimension.OVERWORLD, -64, -1, 1.2),
    SpawnRule(8, Dimension.OVERWORLD, -64, -1, 1.5),
    SpawnRule(9, Dimension.OVERWORLD, -64, -1, 1.0),
    SpawnRule(10, Dimension.OVERWORLD, -64, -1, 0.5),
    SpawnRule(11, Dimension.OVERWORLD, -64, -1, 0.2),
    SpawnRule(13, Dimension.OVERWORLD, 63, 90, 5.0),
    SpawnRule(14, Dimension.OVERWORLD, 63, 90, 3.0),
    SpawnRule(15, Dimension.NETHER, 0, 120, 40.0),
    SpawnRule(12, Dimension.NETHER, 8, 22, 0.3),
    SpawnRule(16, Dimension.END, 0, 80, 40.0),
)

RULES_BY_DIM: dict[Dimension, tuple[SpawnRule, ...]] = {
    dim: tuple(r for r in _RULES if r.dimension is dim) for dim in Dimension
}
WEIGHTS_BY_DIM: dict[Dimension, list[float]] = {
    dim: [r.weight for r in rules] for dim, rules in RULES_BY_DIM.items()
}

DIMENSION_WEIGHTS: dict[Dimension, float] = {
    Dimension.OVERWORLD: 0.85,
    Dimension.NETHER: 0.10,
    Dimension.END: 0.05,
}


@dataclass(frozen=True, slots=True)
class DropRule:
    """Что выпадает из блока при добыче."""

    item_id: int
    min_amount: int
    max_amount: int


DROPS: dict[int, DropRule] = {
    1: DropRule(1, 1, 1),
    2: DropRule(1, 1, 1),
    3: DropRule(1, 1, 1),
    4: DropRule(2, 1, 2),
    5: DropRule(3, 1, 1),
    6: DropRule(4, 2, 5),
    7: DropRule(5, 1, 1),
    8: DropRule(6, 4, 5),
    9: DropRule(7, 4, 9),
    10: DropRule(8, 1, 1),
    11: DropRule(9, 1, 1),
    12: DropRule(10, 1, 1),
    13: DropRule(11, 1, 1),
    14: DropRule(12, 1, 1),
    15: DropRule(13, 1, 1),
    16: DropRule(14, 1, 1),
}

_ADJECTIVES = (
    "Dark", "Swift", "Iron", "Golden", "Silent", "Lucky", "Crazy", "Frozen",
    "Mighty", "Tiny", "Brave", "Shadow", "Red", "Blue", "Wild",
)
_NOUNS = (
    "Miner", "Digger", "Creeper", "Steve", "Builder", "Wolf", "Knight", "Ninja",
    "Pickaxe", "Zombie", "Dragon", "Fox", "Slime", "Ranger", "Smith",
)
_COUNTRIES = ("RU", "US", "DE", "BR", "PL", "JP", "KR", "FR", "GB", "CA")
_COUNTRY_WEIGHTS = (30, 15, 10, 10, 8, 7, 6, 5, 5, 4)


def build_players(count: int, rng: random.Random, now: datetime) -> list[Player]:
    """Создаёт справочник игроков (детерминированно при одинаковом seed)."""
    players: list[Player] = []
    for player_id in range(1, count + 1):
        nickname = f"{rng.choice(_ADJECTIVES)}{rng.choice(_NOUNS)}{player_id}"
        country = rng.choices(_COUNTRIES, weights=_COUNTRY_WEIGHTS)[0]
        registered_at = (now - timedelta(days=rng.randint(1, 365), seconds=rng.randint(0, 86399)))
        players.append(Player(player_id, nickname, country, registered_at.replace(microsecond=0)))
    return players


def sample_dimension(rng: random.Random) -> Dimension:
    """Выбирает мир, в котором игрок совершает действие."""
    return rng.choices(list(DIMENSION_WEIGHTS), weights=list(DIMENSION_WEIGHTS.values()))[0]


def sample_block(dimension: Dimension, rng: random.Random) -> tuple[Block, int]:
    """Выбирает блок и высоту по правилам появления в выбранном мире."""
    rule = rng.choices(RULES_BY_DIM[dimension], weights=WEIGHTS_BY_DIM[dimension])[0]
    return BLOCK_BY_ID[rule.block_id], rng.randint(rule.y_min, rule.y_max)


def block_points(block: Block) -> int:
    """Опыт за добычу блока."""
    if block.category is BlockCategory.ORE:
        return {Rarity.COMMON: 2, Rarity.RARE: 5, Rarity.EPIC: 10}[block.rarity]
    return 1
