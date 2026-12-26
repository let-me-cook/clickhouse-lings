CREATE DATABASE ex02_staging;
CREATE TABLE ex02_staging.orders_2023
(
    order_id   UInt32,
    order_date Date,
    amount     Decimal(10, 2)
)
ENGINE = MergeTree ORDER BY order_id;
INSERT INTO ex02_staging.orders_2023
SELECT number + 1, toDate('2023-01-01') + number % 365, (cityHash64(number) % 100000) / 100
FROM numbers(1000);
CREATE TABLE ex02_staging.setup_info ENGINE = MergeTree ORDER BY tuple() AS
SELECT uuid AS original_uuid FROM system.tables WHERE database = 'ex02_staging' AND name = 'orders_2023';
