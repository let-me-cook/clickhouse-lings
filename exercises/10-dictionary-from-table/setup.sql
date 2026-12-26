CREATE DATABASE ex10;
CREATE TABLE ex10.zones ENGINE = MergeTree ORDER BY id AS SELECT * FROM lings_data.taxi_zones;
CREATE TABLE ex10.trips ENGINE = MergeTree ORDER BY pickup_datetime AS
SELECT pickup_datetime, pickup_location_id, dropoff_location_id, total_amount
FROM lings_data.nyc_taxi
WHERE pickup_datetime >= '2009-03-01' AND pickup_datetime < '2009-04-01';
