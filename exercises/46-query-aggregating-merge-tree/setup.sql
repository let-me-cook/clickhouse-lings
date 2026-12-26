CREATE DATABASE ex46;
CREATE TABLE ex46.orders_raw
(order_id UInt64, ts DateTime, shop LowCardinality(String), customer_id UInt32, amount UInt32)
ENGINE = MergeTree ORDER BY order_id;
INSERT INTO ex46.orders_raw
SELECT number, toDateTime('2024-01-01 00:00:00') + cityHash64(number) % (86400 * 366),
       ['north','south','east','west','online','outlet'][cityHash64(number, 1) % 6 + 1],
       cityHash64(number, 2) % 6000, 500 + cityHash64(number, 3) % 20000
FROM numbers(300000);

CREATE TABLE ex46.daily_shop
(
    day Date,
    shop LowCardinality(String),
    orders AggregateFunction(count),
    revenue AggregateFunction(sum, UInt32),
    biggest AggregateFunction(max, UInt32),
    customers AggregateFunction(uniqExact, UInt32)
)
ENGINE = AggregatingMergeTree ORDER BY (day, shop);
SYSTEM STOP MERGES ex46.daily_shop;
INSERT INTO ex46.daily_shop SELECT toDate(ts), shop, countState(), sumState(amount), maxState(amount), uniqExactState(customer_id) FROM ex46.orders_raw WHERE order_id % 4 = 0 GROUP BY toDate(ts), shop;
INSERT INTO ex46.daily_shop SELECT toDate(ts), shop, countState(), sumState(amount), maxState(amount), uniqExactState(customer_id) FROM ex46.orders_raw WHERE order_id % 4 = 1 GROUP BY toDate(ts), shop;
INSERT INTO ex46.daily_shop SELECT toDate(ts), shop, countState(), sumState(amount), maxState(amount), uniqExactState(customer_id) FROM ex46.orders_raw WHERE order_id % 4 = 2 GROUP BY toDate(ts), shop;
INSERT INTO ex46.daily_shop SELECT toDate(ts), shop, countState(), sumState(amount), maxState(amount), uniqExactState(customer_id) FROM ex46.orders_raw WHERE order_id % 4 = 3 GROUP BY toDate(ts), shop;
