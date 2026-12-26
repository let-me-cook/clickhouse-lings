SELECT toStartOfMonth(o.order_date) AS month, o.currency_id AS currency_id, count() AS orders,
       round(sum(toFloat64(o.amount) * r.rate_to_usd), 2) AS usd_total
FROM ex12.orders AS o
INNER JOIN ex12.fx_rates AS r ON o.currency_id = r.currency_id
WHERE o.order_date BETWEEN r.valid_from AND r.valid_to
GROUP BY month, currency_id
ORDER BY month, currency_id
