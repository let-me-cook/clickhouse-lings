CREATE DATABASE ex19;
CREATE TABLE ex19.trips
(
    trip_id             UInt64,
    pickup_datetime     DateTime,
    dropoff_datetime    DateTime,
    trip_distance       Decimal(9, 2),
    fare_amount         Decimal(9, 2),
    tip_amount          Decimal(9, 2),
    pickup_location_id  UInt16,
    payment_type        UInt8
)
ENGINE = MergeTree ORDER BY (pickup_datetime, trip_id);
INSERT INTO FUNCTION file('ex19/trips.parquet', 'Parquet')
SELECT trip_id AS tripId,
       toDateTime64(pickup_datetime, 3) AS pickupTime,
       toDateTime64(dropoff_datetime, 3) AS dropoffTime,
       toFloat64(trip_distance) AS distanceMiles,
       toFloat64(fare_amount) AS fareUsd,
       toFloat64(tip_amount) AS tipUsd,
       toInt32(pickup_location_id) AS pickupZone,
       toInt32(payment_type) AS paymentType
FROM lings_data.nyc_taxi
WHERE pickup_datetime >= '2009-04-01' AND pickup_datetime < '2009-04-09'
ORDER BY trip_id
LIMIT 500000
SETTINGS engine_file_truncate_on_insert = 1;
