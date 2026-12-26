CREATE VIEW ex39.answer AS
SELECT toStartOfWeek(signed_up_at, 1) AS week_start, count() AS signups
FROM ex39.signups
WHERE signed_up_at >= '2024-01-01' AND signed_up_at < '2024-07-01'
GROUP BY week_start
ORDER BY week_start WITH FILL FROM toDate('2024-01-01') TO toDate('2024-07-01') STEP 7
