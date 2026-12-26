INSERT INTO ex15.orders
FROM INFILE '/var/lib/clickhouse/user_files/ex15/orders.jsonl'
SELECT order_id, customer.id, customer.country, total, parseDateTimeBestEffort(toString(created_at), 'UTC')
FROM input('order_id UInt64, customer Tuple(id UInt32, country String), total Decimal(10, 2), created_at String')
FORMAT JSONEachRow;
