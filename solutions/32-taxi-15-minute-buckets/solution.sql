CREATE VIEW ex32.answer AS
SELECT toStartOfInterval(pickup_datetime, INTERVAL 15 MINUTE) AS bucket,
       count() AS trips,
       round(toFloat64(avg(fare_amount)), 2) AS avg_fare
FROM lings_data.nyc_taxi
WHERE pickup_datetime >= '2009-03-14 00:00:00' AND pickup_datetime < '2009-03-15 00:00:00'
GROUP BY bucket
ORDER BY bucket
