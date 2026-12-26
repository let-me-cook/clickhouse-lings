CREATE DATABASE ex18;
CREATE TABLE ex18.zones
(
    id       UInt16,
    borough  LowCardinality(String),
    zone     String
)
ENGINE = MergeTree ORDER BY id;
