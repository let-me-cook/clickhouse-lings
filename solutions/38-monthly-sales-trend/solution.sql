CREATE VIEW ex38.answer AS
SELECT toStartOfMonth(date) AS month, count() AS sales, round(avg(price), 2) AS avg_price
FROM lings_data.uk_prices
WHERE date >= '2019-01-01' AND date < '2022-01-01'
GROUP BY month
ORDER BY month
