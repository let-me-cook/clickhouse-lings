CREATE TABLE ex08.trips
ENGINE = MergeTree
ORDER BY (payment_type, pickup_location_id, pickup_datetime)
AS SELECT * FROM lings_data.nyc_taxi;
