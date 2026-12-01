-- 1. blocks_per_minute
CREATE TABLE IF NOT EXISTS minecraft.blocks_per_minute
(
    minute        DateTime,
    block_id      UInt16,
    actions_count UInt64,
    points_sum    UInt64
)
ENGINE = SummingMergeTree
PARTITION BY toYYYYMMDD(minute)
ORDER BY (minute, block_id);

CREATE MATERIALIZED VIEW IF NOT EXISTS minecraft.blocks_per_minute_mv
TO minecraft.blocks_per_minute AS
SELECT
    toStartOfMinute(event_time) AS minute,
    block_id,
    count()                     AS actions_count,
    sum(points)                 AS points_sum
FROM minecraft.block_events
GROUP BY minute, block_id;


-- 2. player_ore_ratio_daily
CREATE TABLE IF NOT EXISTS minecraft.player_ore_ratio_daily
(
    day             Date,
    player_id       UInt32,
    total_breaks    SimpleAggregateFunction(sum, UInt64),
    ore_breaks      SimpleAggregateFunction(sum, UInt64),
    rare_ore_breaks SimpleAggregateFunction(sum, UInt64),
    stone_breaks    SimpleAggregateFunction(sum, UInt64)
)
ENGINE = AggregatingMergeTree
PARTITION BY toYYYYMMDD(day)
ORDER BY (day, player_id);

-- dim_blocks must be filled before block_events, otherwise the JOIN drops rows
CREATE MATERIALIZED VIEW IF NOT EXISTS minecraft.player_ore_ratio_daily_mv
TO minecraft.player_ore_ratio_daily AS
SELECT
    toDate(e.event_time)                                          AS day,
    e.player_id                                                   AS player_id,
    count()                                                       AS total_breaks,
    countIf(b.category = 'ore')                                   AS ore_breaks,
    countIf(b.category = 'ore' AND b.rarity IN ('rare', 'epic'))  AS rare_ore_breaks,
    countIf(b.category = 'stone')                                 AS stone_breaks
FROM minecraft.block_events AS e
INNER JOIN minecraft.dim_blocks AS b ON e.block_id = b.block_id
WHERE e.action = 'break'
GROUP BY day, player_id;


-- 3. player_wealth_delta_hourly
CREATE TABLE IF NOT EXISTS minecraft.player_wealth_delta_hourly
(
    hour         DateTime,
    player_id    UInt32,
    item_id      UInt16,
    delta_sum    Int64,
    gain_sum     Int64,
    chest_gain   Int64,
    events_count UInt64
)
ENGINE = SummingMergeTree
PARTITION BY toYYYYMMDD(hour)
ORDER BY (hour, player_id, item_id);

CREATE MATERIALIZED VIEW IF NOT EXISTS minecraft.player_wealth_delta_hourly_mv
TO minecraft.player_wealth_delta_hourly AS
SELECT
    toStartOfHour(event_time)                                                   AS hour,
    player_id,
    item_id,
    sum(amount_delta)                                                           AS delta_sum,
    sumIf(amount_delta, amount_delta > 0)                                       AS gain_sum,
    sumIf(amount_delta, change_reason = 'chest' AND amount_delta > 0)           AS chest_gain,
    count()                                                                     AS events_count
FROM minecraft.inventory_events
GROUP BY hour, player_id, item_id;


-- 4. dimension_activity_hourly
CREATE TABLE IF NOT EXISTS minecraft.dimension_activity_hourly
(
    hour          DateTime,
    dimension     Enum8('overworld' = 1, 'nether' = 2, 'end' = 3),
    actions_count UInt64,
    points_sum    UInt64
)
ENGINE = SummingMergeTree
PARTITION BY toYYYYMMDD(hour)
ORDER BY (hour, dimension);

CREATE MATERIALIZED VIEW IF NOT EXISTS minecraft.dimension_activity_hourly_mv
TO minecraft.dimension_activity_hourly AS
SELECT
    toStartOfHour(event_time) AS hour,
    dimension,
    count()                   AS actions_count,
    sum(points)               AS points_sum
FROM minecraft.block_events
GROUP BY hour, dimension;