INSERT INTO ex19.trips
FROM INFILE '/var/lib/clickhouse/user_files/ex19/trips.parquet'
SELECT tripId, pickupTime, dropoffTime, distanceMiles, fareUsd, tipUsd, pickupZone, paymentType
FROM input('tripId UInt64, pickupTime DateTime64(3), dropoffTime DateTime64(3), distanceMiles Float64, fareUsd Float64, tipUsd Float64, pickupZone Int32, paymentType Int32')
FORMAT Parquet;
