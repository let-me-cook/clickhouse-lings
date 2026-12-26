CREATE VIEW ex41.answer AS
SELECT least(intDiv(price, 100000) * 100000, 1000000) AS band_start,
       if(band_start >= 1000000, '1M+', concat(toString(intDiv(band_start, 1000)), 'k')) AS label,
       count() AS sales
FROM lings_data.uk_prices
WHERE date >= '2023-01-01' AND date < '2024-01-01'
GROUP BY band_start
ORDER BY band_start
