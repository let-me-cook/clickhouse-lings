CREATE VIEW ex31.answer AS
SELECT county, count() AS sales
FROM lings_data.uk_prices
WHERE positionCaseInsensitive(street, 'church') > 0
GROUP BY county
ORDER BY sales DESC, county
LIMIT 10
