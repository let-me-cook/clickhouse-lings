SELECT toStartOfMonth(date) AS month, count() AS sales, avg(price) AS avg_price, max(price) AS max_price
FROM ex45.sales WHERE date < '2099-01-01' GROUP BY month
