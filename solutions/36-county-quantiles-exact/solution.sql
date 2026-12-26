CREATE VIEW ex36.answer AS
SELECT county, count() AS sales, uniqExact(town) AS towns,
       quantileExact(0.5)(price) AS median_price,
       quantileExact(0.9)(price) AS p90_price
FROM lings_data.uk_prices
WHERE date >= '2023-01-01' AND date < '2024-01-01'
GROUP BY county
HAVING sales >= 1000
ORDER BY p90_price DESC, county
LIMIT 15
