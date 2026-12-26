ALTER TABLE ex24.trips
    ADD COLUMN trip_seconds UInt32 MATERIALIZED dateDiff('second', pickup_datetime, dropoff_datetime);
ALTER TABLE ex24.trips MATERIALIZE COLUMN trip_seconds SETTINGS mutations_sync = 2;
