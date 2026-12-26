CREATE DATABASE ex24;
CREATE TABLE ex24.trips
(
    pickup_datetime   DateTime,
    dropoff_datetime  DateTime,
    trip_distance     Decimal(9, 2),
    total_amount      Decimal(9, 2)
)
ENGINE = MergeTree ORDER BY pickup_datetime;
INSERT INTO ex24.trips
SELECT pickup_datetime, dropoff_datetime, trip_distance, total_amount
FROM lings_data.nyc_taxi
WHERE pickup_datetime >= '2009-02-01' AND pickup_datetime < '2009-03-01' AND dropoff_datetime >= pickup_datetime;
