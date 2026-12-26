CREATE VIEW ex35.answer AS
SELECT type, count() AS sales, min(price) AS min_price, max(price) AS max_price,
       round(avg(price), 2) AS avg_price
FROM lings_data.uk_prices
WHERE date >= '2023-01-01' AND date < '2024-01-01'
GROUP BY type
ORDER BY toString(type)
