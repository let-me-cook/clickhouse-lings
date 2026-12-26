CREATE TABLE lings_data.taxi_zones
(
    `id` UInt16,
    `borough` LowCardinality(String),
    `zone` String
)
ENGINE = MergeTree
ORDER BY id
SETTINGS index_granularity = 8192
