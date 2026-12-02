## Данные: ClickHouse и генератор

Тема: **«Добыча ресурсов и экономика инвентаря»** (Minecraft).

### Таблицы

**Справочники:** `dim_players` (игроки), `dim_blocks` (блоки: категория, редкость, прочность), `dim_items` (предметы: стопка, категория, ценность).

**Факты:**

| Таблица | Зерно | Ключевые поля |
|---|---|---|
| `block_events` | одно действие игрока с одним блоком | `player_id`, `block_id`, `dimension`, `action`, `y_coord`, `level`, `points`, `is_anomaly` |
| `inventory_events` | одно изменение предмета в инвентаре игрока | `player_id`, `item_id`, `amount_delta`, `change_reason`, `is_anomaly` |

Движок фактов: `MergeTree`, партиции по дню (`toYYYYMMDD(event_time)`), `ORDER BY (player_id, event_time)`. Схема создаётся автоматически скриптами из `clickhouse/init/`, данные хранятся в именованном томе `clickhouse_data`.

```mermaid
flowchart LR
    P[dim_players] --> B[block_events]
    K[dim_blocks] --> B
    P --> I[inventory_events]
    T[dim_items] --> I
```

### Materialized Views

Агрегаты считаются ClickHouse автоматически при каждой записи генератора.

| Таблица агрегата | Движок | Ключ | Что считает |
|---|---|---|---|
| `blocks_per_minute` | SummingMergeTree | минута, блок | число действий, опыт |
| `player_ore_ratio_daily` | AggregatingMergeTree | день, игрок | счётчики блоков, руд, редких руд, камня |
| `player_wealth_delta_hourly` | SummingMergeTree | час, игрок, предмет | прирост предметов, прирост из сундуков |
| `dimension_activity_hourly` | SummingMergeTree | час, мир | число действий, опыт |

Запросы к агрегатам нужно писать с `sum(...)` и `GROUP BY`, так как строки с одним ключом склеиваются не сразу. Доля редких руд: `sum(rare_ore_breaks) / sum(total_breaks)`.

### Генератор (Python)

Код в `generator/`, запускается сервисом `generator` в `docker compose`.

- Каждую секунду пишет батч событий (`GENERATOR_BATCH_SIZE`), вставка пачками.
- Справочники заполняются при первом старте (200 игроков, 16 блоков, 18 предметов), повторно не дублируются.
- **Реалистичность:** суточный пик онлайна около 21:00 (UTC), в выходные активность выше на 25%; редкие и эпические руды в Верхнем мире только на `y < 0`; добыча блока порождает выпадение предмета (`block_drop`); уровень игрока растёт с опытом; есть крафт, торговля, находки в сундуках и потери при смерти.
- Retry с экспоненциальным backoff и джиттером при недоступности ClickHouse, graceful shutdown по `SIGINT`/`SIGTERM`.
- Детерминизм: одинаковый `GENERATOR_SEED` даёт одинаковые данные.

### Аномалии

| Аномалия | Как заложена | Где помечена | Как найти |
|---|---|---|---|
| **X-Ray** | сессия 20-60 тиков: игрок копает только редкие руды на глубине, камень не трогает | `block_events.is_anomaly = true` | высокая доля редких руд в `player_ore_ratio_daily` |
| **Дюп** | ценные предметы (алмазы, изумруды, незеритовые обломки) появляются из сундука или как `block_drop` без добычи руды, в количестве × `anomaly_strength` | `inventory_events.is_anomaly = true` | аномальный прирост в `player_wealth_delta_hourly` |

```sql
-- X-Ray: игроки с самой высокой долей редких руд
SELECT player_id, sum(rare_ore_breaks) / sum(total_breaks) AS rare_ratio
FROM minecraft.player_ore_ratio_daily
GROUP BY player_id ORDER BY rare_ratio DESC LIMIT 10;

-- Дюп: прирост алмазов, изумрудов и незеритовых обломков
SELECT player_id, item_id, sum(gain_sum) AS gain
FROM minecraft.player_wealth_delta_hourly
WHERE item_id IN (8, 9, 10)
GROUP BY player_id, item_id ORDER BY gain DESC LIMIT 10;
```

### Настройки генератора (`.env`)

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `GENERATOR_SEED` | `42` | воспроизводимость |
| `GENERATOR_BATCH_SIZE` | `200` | число событий добычи в батче |
| `GENERATOR_INTERVAL_SECONDS` | `1.0` | пауза между батчами |
| `GENERATOR_PLAYERS_COUNT` | `200` | игроков в справочнике |
| `GENERATOR_XRAY_PROBABILITY` | `0.01` | вероятность старта X-Ray сессии за тик |
| `GENERATOR_DUPE_PROBABILITY` | `0.01` | вероятность дюпа за тик |
| `GENERATOR_ANOMALY_STRENGTH` | `3.0` | сила аномалий |

ClickHouse доступен на портах `8123` (HTTP) и `9000` (native); логин и пароль задаются в `.env` (`CLICKHOUSE_USER`, `CLICKHOUSE_PASSWORD`).