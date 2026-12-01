CREATE TABLE IF NOT EXISTS minecraft.dim_players
(
    player_id     UInt32,
    nickname      String,
    country       LowCardinality(String),
    registered_at DateTime
)
ENGINE = MergeTree
ORDER BY player_id;

CREATE TABLE IF NOT EXISTS minecraft.dim_blocks
(
    block_id   UInt16,
    block_name String,
    category   Enum8('stone' = 1, 'ore' = 2, 'wood' = 3),
    rarity     Enum8('common' = 1, 'rare' = 2, 'epic' = 3),
    hardness   Float32
)
ENGINE = MergeTree
ORDER BY block_id;

CREATE TABLE IF NOT EXISTS minecraft.dim_items
(
    item_id    UInt16,
    item_name  String,
    stack_size UInt8,
    category   Enum8('resource' = 1, 'tool' = 2, 'armor' = 3),
    base_value Float32
)
ENGINE = MergeTree
ORDER BY item_id;