CREATE TABLE ex06.trips
(
    vendor_id            UInt8,
    pickup_datetime      DateTime,
    dropoff_datetime     DateTime,
    passenger_count      UInt8,
    trip_distance        Decimal(9, 2),
    ratecode_id          LowCardinality(String),
    pickup_location_id   UInt16,
    dropoff_location_id  UInt16,
    payment_type         UInt8,
    fare_amount          Decimal(9, 2),
    tip_amount           Decimal(9, 2),
    total_amount         Decimal(9, 2)
)
ENGINE = MergeTree
ORDER BY (pickup_location_id, pickup_datetime);

INSERT INTO ex06.trips
SELECT toUInt8(vendor_id), pickup_datetime, dropoff_datetime, passenger_count, trip_distance,
       ifNull(ratecode_id, ''), toUInt16(pickup_location_id), toUInt16(dropoff_location_id),
       payment_type, fare_amount, tip_amount, total_amount
FROM ex06.trips_inferred;
