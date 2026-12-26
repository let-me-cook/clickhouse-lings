CREATE VIEW ex29.answer AS
SELECT town, count() AS sales, round(avg(price)) AS avg_price
FROM lings_data.uk_prices
WHERE date >= '2022-01-01' AND date < '2023-01-01'
GROUP BY town
HAVING sales >= 100
   AND avg(price) > 2 * (SELECT avg(price) FROM lings_data.uk_prices WHERE date >= '2022-01-01' AND date < '2023-01-01')
ORDER BY avg_price DESC, town
