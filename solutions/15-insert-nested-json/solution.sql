INSERT INTO ex15.orders
SELECT order_id, customer.id, customer.country, total, parseDateTimeBestEffort(toString(created_at), 'UTC')
FROM file('ex15/orders.jsonl', 'JSONEachRow');
