CREATE VIEW ex40.answer AS
SELECT toStartOfMonth(pickup_datetime) AS month, payment_type, count() AS trips,
       round(toFloat64(sum(total_amount)), 2) AS revenue
FROM lings_data.nyc_taxi
GROUP BY month, payment_type WITH ROLLUP
