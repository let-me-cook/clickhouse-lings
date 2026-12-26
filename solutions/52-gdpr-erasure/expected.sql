SELECT count(), sum(cityHash64(order_id, customer_id, order_date, amount)) FROM (
   SELECT number + 1 AS order_id,
          1 + cityHash64(number) % 50000 AS customer_id,
          toDate('2023-01-01') + cityHash64(number, 1) % 700 AS order_date,
          toDecimal64((cityHash64(number, 2) % 100000) / 100, 2) AS amount
   FROM numbers(2000000)
)
   WHERE customer_id NOT IN (SELECT customer_id FROM ex52.gdpr_requests)
