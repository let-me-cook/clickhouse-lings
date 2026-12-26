CREATE DATABASE ex06;
CREATE TABLE ex06.trips_inferred
(
    vendor_id            Nullable(String),
    pickup_datetime      Nullable(DateTime64(6, 'UTC')),
    dropoff_datetime     Nullable(DateTime64(6, 'UTC')),
    passenger_count      Nullable(Int64),
    trip_distance        Nullable(Float64),
    ratecode_id          Nullable(String),
    pickup_location_id   Nullable(String),
    dropoff_location_id  Nullable(String),
    payment_type         Nullable(Int64),
    fare_amount          Nullable(Float64),
    tip_amount           Nullable(Float64),
    total_amount         Nullable(Float64)
)
ENGINE = MergeTree ORDER BY tuple();
INSERT INTO ex06.trips_inferred
SELECT toString(vendor_id), pickup_datetime, dropoff_datetime, passenger_count, toFloat64(trip_distance),
       ratecode_id, toString(pickup_location_id), toString(dropoff_location_id), payment_type,
       toFloat64(fare_amount), toFloat64(tip_amount), toFloat64(total_amount)
FROM lings_data.nyc_taxi
WHERE pickup_datetime < '2009-02-01'
ORDER BY trip_id;
OPTIMIZE TABLE ex06.trips_inferred FINAL;
