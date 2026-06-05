# Data shape — shops.csv

Concrete description of the input data the ingestion pipeline must handle.
Source: `~/Downloads/shops (1).csv` (12 rows). Authoritative for MVP.

## Schema

| Field | Type | Notes |
|-------|------|-------|
| `mall_name` | string | Inconsistent casing/spelling — must normalize. |
| `shop_name` | string | Tenant name; treat as unique key for a shop document. |
| `category` | string | e.g. Sports, Fashion, Cafe, Beauty, Electronics, Books, Supermarket, Jewelry. |
| `floor` | string | Mixed numeric (`1`,`2`,`3`) and labels (`G`, `M`) — keep as-is. |
| `description` | string | Short free text. |
| `open_time` | string | Many formats — must normalize. |
| `close_time` | string | Many formats — must normalize. |

## Raw rows (as provided)

| mall_name | shop_name | category | floor | open_time | close_time |
|-----------|-----------|----------|-------|-----------|------------|
| Icon Siam | Nike | Sports | 1 | 10:00 AM | 10:00 PM |
| icon-siam | Apple Store | Electronics | 2 | 10am | 10pm |
| ICONSIAM | Starbucks | Cafe | G | 08:00 | 22:00 |
| Siam Center | Zara | Fashion | 1 | 10:00 | 22:00 |
| Siam-Center | Sephora | Beauty | G | 10:00 AM | 10:00 PM |
| Siam Center | Adidas | Sports | 2 | 9.30 | 21.30 |
| Siam Paragon | Kinokuniya | Books | 3 | 10:00 | 22:00 |
| SiamParagon | Gourmet Market | Supermarket | G | 0900 | 2200 |
| Siam Paragon | Rolex | Jewelry | M | 11:00 AM | 8:00 PM |
| Icon Siam | Uniqlo | Fashion | 3 | 10am | 10:00 PM |
| Siam Center | Lush | Beauty | 1 | 10:00 | 10pm |
| Siam Paragon | H&M | Fashion | 1 | 10.00 | 22.00 |

## Required test fixture edge case

The provided source CSV has 12 rows and no overnight opening hours. Tests for the ingestion
pipeline must still include an additional fixture row that crosses midnight so time-range
metadata and Qdrant filter behavior are not accidentally designed only for same-day hours:

| mall_name | shop_name | category | floor | description | open_time | close_time |
|-----------|-----------|----------|-------|-------------|-----------|------------|
| Siam Paragon | Night Market | Food | G | Late-night food stalls. | 10:00 PM | 2:00 AM |

Expected normalized/derived values:

| Field | Expected |
|-------|----------|
| `open_time` | `22:00` |
| `close_time` | `02:00` |
| `open_minutes` | `1320` |
| `close_minutes` | `120` |
| `cross_midnight` | `true` |

This row is an accepted **test fixture requirement**, not a new source CSV row. Keep
`data/shops.csv` aligned with the provided 12-row source unless ClickUp/source data changes.
Implementation tests should create the overnight row in-memory or as a dedicated test
fixture. After implementation validates this behavior, promote the reusable dataset/time
contract to the Knowledge Layer and update source-map/freshness there. If the actual source
dataset changes, refresh Requirements from ClickUp/source first, then update this data
contract.

## Known data-quality issues + normalization

### 1. Mall name variants -> canonical

| Raw variants | Canonical (proposed) |
|--------------|----------------------|
| `Icon Siam`, `icon-siam`, `ICONSIAM` | `ICONSIAM` |
| `Siam Center`, `Siam-Center` | `Siam Center` |
| `Siam Paragon`, `SiamParagon` | `Siam Paragon` |

Implement through the typed `mall` validator. The validator checks configured reference
values first, such as existing `mall_name` payload values in the Qdrant `shops`
collection when Docker/local init has seeded them. If no reference mapping exists, it uses
the first corrected/canonical value observed for that mall group in the current batch.
The validator records `{wrong_version: correct_version}` corrections for downstream
normalization. Unknown mall values are not row-fatal; keep the row, record a
warning/check miss, and let the normalizer apply the configured fallback.

### 2. Time formats -> one canonical format

Observed: `10:00 AM`, `10am`, `08:00`, `9.30`, `0900`, `22.00`, `10:00 PM`, `21.30`,
`2200`, `8:00 PM`, `10pm`, `10.00`.

Normalize all to 24-hour `HH:MM`:

| Raw | Normalized |
|-----|-----------|
| `10:00 AM`, `10am`, `10.00` | `10:00` |
| `08:00` | `08:00` |
| `9.30` | `09:30` |
| `0900` | `09:00` |
| `10:00 PM`, `10pm` | `22:00` |
| `22:00`, `2200`, `22.00` | `22:00` |
| `21.30` | `21:30` |
| `8:00 PM` | `20:00` |
| `2:00 AM` | `02:00` |

Unparseable time -> store `null` and log; do not guess.

### 3. Floor values

`1`, `2`, `3`, `G` (ground), `M` (mezzanine). Mixed numeric + label is valid — keep the
raw label; do not coerce `G`/`M` to numbers.

## Derived facts

- 3 malls x 4 shops = 12 tenants.
  - ICONSIAM: Nike, Apple Store, Starbucks, Uniqlo.
  - Siam Center: Zara, Sephora, Adidas, Lush.
  - Siam Paragon: Kinokuniya, Gourmet Market, Rolex, H&M.
- Dataset is tiny: **one document per shop** is enough for MVP; no chunking required.

## Document shape (after build)

Each row becomes one searchable document:

- Embedded text: a single natural-language string combining shop, mall, category,
  floor, description, and normalized hours.
- Metadata (for filtering / source display): `mall_name`, `shop_name`, `category`,
  `floor`, `open_time`, `close_time` (display `HH:MM`), plus numeric `open_minutes`,
  `close_minutes` (int, minutes from midnight), and `cross_midnight` when both time
  values are parseable, to support time **range** queries.

Metadata values are the **canonical / normalized** forms so exact filters match; see
`query-space.md` for which query types each field serves.
