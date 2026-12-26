CREATE DATABASE ex48;
CREATE TABLE ex48.trips ENGINE = MergeTree ORDER BY pickup_datetime
AS SELECT trip_id, pickup_datetime, pickup_location_id, dropoff_location_id, passenger_count,
          trip_distance, fare_amount, tip_amount, total_amount
   FROM lings_data.nyc_taxi WHERE toYYYYMM(pickup_datetime) BETWEEN 200901 AND 200903;
