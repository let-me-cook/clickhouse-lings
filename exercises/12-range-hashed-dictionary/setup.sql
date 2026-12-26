CREATE DATABASE ex12;
CREATE TABLE ex12.fx_rates
(
    currency_id  UInt64,
    valid_from   Date,
    valid_to     Date,
    rate_to_usd  Float64
)
ENGINE = MergeTree ORDER BY (currency_id, valid_from);
INSERT INTO ex12.fx_rates
SELECT c AS currency_id,
       toDate('2024-01-01') + toUInt32(w) * 7 AS valid_from,
       valid_from + 6 AS valid_to,
       round([1.08, 1.27, 0.0067, 0.92, 0.74][c] * (1 + ((cityHash64(c, w) % 200) - 100) / 2000), 6)
FROM (SELECT arrayJoin(range(1, 6)) AS c) ARRAY JOIN range(53) AS w;
CREATE TABLE ex12.orders
(
    order_id     UInt64,
    order_date   Date,
    currency_id  UInt64,
    amount       Decimal(12, 2)
)
ENGINE = MergeTree ORDER BY (order_date, order_id);
INSERT INTO ex12.orders
SELECT number, toDate('2024-01-01') + cityHash64(number) % 366, 1 + cityHash64(number, 1) % 5,
       (10 + cityHash64(number, 2) % 100000) / 100
FROM numbers(200000);
