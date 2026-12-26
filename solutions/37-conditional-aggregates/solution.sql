CREATE VIEW ex37.answer AS
SELECT town, count() AS sales, max(price) AS max_price,
       countIf(type = 'detached') AS detached_sales,
       round(avgIf(price, is_new = 1)) AS avg_new_price
FROM lings_data.uk_prices
WHERE date >= '2022-01-01' AND date < '2023-01-01'
GROUP BY town
ORDER BY sales DESC, town
LIMIT 10
