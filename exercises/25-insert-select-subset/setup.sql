CREATE DATABASE ex25;
CREATE TABLE ex25.london_recent
(
    date      Date,
    price     UInt32,
    district  LowCardinality(String),
    street    LowCardinality(String),
    type      Enum8('other' = 0, 'terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4)
)
ENGINE = MergeTree ORDER BY (district, date);
