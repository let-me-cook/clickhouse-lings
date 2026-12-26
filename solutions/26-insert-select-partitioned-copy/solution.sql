CREATE TABLE ex26.trips_feb AS lings_data.nyc_taxi
ENGINE = MergeTree
PARTITION BY toDate(pickup_datetime)
ORDER BY (pickup_datetime, trip_id);

INSERT INTO ex26.trips_feb
SELECT * FROM lings_data.nyc_taxi
WHERE pickup_datetime >= '2009-02-01' AND pickup_datetime < '2009-03-01';
