CREATE DATABASE ex49;
CREATE TABLE ex49.orders
(
    order_id UInt64,
    created_at DateTime,
    customer_id UInt32,
    status LowCardinality(String),
    amount UInt32
)
ENGINE = MergeTree ORDER BY order_id;
INSERT INTO ex49.orders
SELECT number, toDateTime('2023-01-01 00:00:00') + intDiv(number * 864, 1000) + cityHash64(number, 1) % 14400,
       cityHash64(number, 2) % 500000, ['new','paid','shipped','delivered','cancelled'][cityHash64(number, 3) % 5 + 1],
       100 + cityHash64(number, 4) % 90000
FROM numbers(10000000);
