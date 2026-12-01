CREATE TABLE IF NOT EXISTS minecraft.block_events
(
    event_id   UInt64,
    event_time DateTime64(3),
    player_id  UInt32,
    block_id   UInt16,
    dimension  Enum8('overworld' = 1, 'nether' = 2, 'end' = 3),
    action     Enum8('break' = 1, 'place' = 2),
    y_coord    Int16,
    level      UInt16,
    points     UInt16,
    is_anomaly Bool
)
ENGINE = MergeTree
PARTITION BY toYYYYMMDD(event_time)
ORDER BY (player_id, event_time);

CREATE TABLE IF NOT EXISTS minecraft.inventory_events
(
    event_id      UInt64,
    event_time    DateTime64(3),
    player_id     UInt32,
    item_id       UInt16,
    amount_delta  Int32,
    change_reason Enum8('block_drop' = 1, 'craft' = 2, 'chest' = 3, 'trade' = 4, 'death' = 5),
    is_anomaly    Bool
)
ENGINE = MergeTree
PARTITION BY toYYYYMMDD(event_time)
ORDER BY (player_id, event_time);