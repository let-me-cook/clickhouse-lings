CREATE TABLE lings_data.nyc_taxi
(
    `trip_id` UInt64,
    `vendor_id` UInt8,
    `pickup_datetime` DateTime,
    `dropoff_datetime` DateTime,
    `passenger_count` UInt8,
    `trip_distance` Decimal(9, 2),
    `ratecode_id` LowCardinality(String),
    `pickup_location_id` UInt16,
    `dropoff_location_id` UInt16,
    `payment_type` UInt8,
    `fare_amount` Decimal(9, 2),
    `extra` Decimal(9, 2),
    `mta_tax` Decimal(9, 2),
    `tip_amount` Decimal(9, 2),
    `tolls_amount` Decimal(9, 2),
    `total_amount` Decimal(9, 2)
)
ENGINE = MergeTree
ORDER BY (pickup_datetime, trip_id)
SETTINGS index_granularity = 8192
