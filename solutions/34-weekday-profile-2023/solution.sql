CREATE VIEW ex34.answer AS
SELECT toDayOfWeek(date) AS weekday_num,
       formatDateTime(date, '%W') AS weekday_name,
       count() AS sales,
       round(100 * countIf(is_new = 1) / count(), 2) AS pct_new
FROM lings_data.uk_prices
WHERE date >= '2023-01-01' AND date < '2024-01-01'
GROUP BY weekday_num, weekday_name
ORDER BY weekday_num
