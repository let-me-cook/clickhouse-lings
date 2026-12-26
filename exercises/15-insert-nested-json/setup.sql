CREATE DATABASE ex15;
CREATE TABLE ex15.orders
(
    order_id     UInt64,
    customer_id  UInt32,
    country      LowCardinality(String),
    total        Decimal(10, 2),
    created_at   DateTime('UTC')
)
ENGINE = MergeTree ORDER BY order_id;
INSERT INTO FUNCTION file('ex15/orders.jsonl', 'JSONEachRow')
SELECT number + 1 AS order_id,
       CAST((toUInt32(1000 + cityHash64(number) % 5000), ['DE','FR','US','GB'][cityHash64(number, 1) % 4 + 1]),
            'Tuple(id UInt32, country String)') AS customer,
       toString(toDecimal64((cityHash64(number, 2) % 100000) / 100, 2)) AS total,
       formatDateTime(toDateTime('2024-01-01 00:00:00', 'UTC') + cityHash64(number, 3) % (86400 * 180),
                      '%Y-%m-%dT%H:%i:%SZ', 'UTC') AS created_at,
       concat('trace-', hex(cityHash64(number))) AS trace_id
FROM numbers(50000)
SETTINGS engine_file_truncate_on_insert = 1;
