ALTER TABLE ex48.trips ADD PROJECTION by_zone
(SELECT pickup_location_id, count(), sum(total_amount), avg(trip_distance) GROUP BY pickup_location_id);
ALTER TABLE ex48.trips MATERIALIZE PROJECTION by_zone SETTINGS mutations_sync = 2;
