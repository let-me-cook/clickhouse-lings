CREATE DATABASE ex52;
   CREATE TABLE ex52.orders
   (
       order_id    UInt64,
       customer_id UInt32,
       order_date  Date,
       amount      Decimal(10, 2)
   )
   ENGINE = MergeTree ORDER BY (customer_id, order_id);
   INSERT INTO ex52.orders 
   SELECT number + 1 AS order_id,
          1 + cityHash64(number) % 50000 AS customer_id,
          toDate('2023-01-01') + cityHash64(number, 1) % 700 AS order_date,
          toDecimal64((cityHash64(number, 2) % 100000) / 100, 2) AS amount
   FROM numbers(2000000)
;
   CREATE TABLE ex52.gdpr_requests (customer_id UInt32, requested_at Date) ENGINE = MergeTree ORDER BY customer_id;
   INSERT INTO ex52.gdpr_requests
   SELECT customer_id, toDate('2024-03-01') + customer_id % 30
   FROM (SELECT DISTINCT 1 + cityHash64(number, 77) % 50000 AS customer_id FROM numbers(600));
