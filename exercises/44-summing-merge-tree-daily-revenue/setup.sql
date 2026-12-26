CREATE DATABASE ex44;
CREATE TABLE ex44.trips ENGINE = MergeTree ORDER BY pickup_datetime
AS SELECT trip_id, pickup_datetime, pickup_location_id, passenger_count, trip_distance, total_amount
   FROM lings_data.nyc_taxi WHERE toYYYYMM(pickup_datetime) = 200901;
