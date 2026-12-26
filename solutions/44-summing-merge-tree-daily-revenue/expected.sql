SELECT toDate(pickup_datetime) AS day, pickup_location_id, count() AS trips, sum(total_amount) AS revenue
FROM ex44.trips WHERE pickup_datetime < '2099-01-01 00:00:00' GROUP BY day, pickup_location_id
