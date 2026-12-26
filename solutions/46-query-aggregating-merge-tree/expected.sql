SELECT toStartOfMonth(ts) AS month, shop, count() AS orders, sum(amount) AS revenue,
       round(sum(amount) / count(), 2) AS avg_order, max(amount) AS biggest_order,
       uniqExact(customer_id) AS unique_customers
FROM ex46.orders_raw GROUP BY month, shop
