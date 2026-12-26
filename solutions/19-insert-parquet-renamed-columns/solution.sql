INSERT INTO ex19.trips
    (trip_id, pickup_datetime, dropoff_datetime, trip_distance, fare_amount, tip_amount, pickup_location_id, payment_type)
SELECT tripId, pickupTime, dropoffTime, distanceMiles, fareUsd, tipUsd, pickupZone, paymentType
FROM file('ex19/trips.parquet');
