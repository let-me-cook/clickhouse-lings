CREATE TABLE ex44.daily_zone_revenue
(day Date, pickup_location_id UInt16, trips UInt64, revenue Decimal(18, 2))
ENGINE = SummingMergeTree ORDER BY (day, pickup_location_id);

CREATE MATERIALIZED VIEW ex44.daily_zone_revenue_mv TO ex44.daily_zone_revenue AS
SELECT toDate(pickup_datetime) AS day, pickup_location_id, count() AS trips, sum(total_amount) AS revenue
FROM ex44.trips GROUP BY day, pickup_location_id;

INSERT INTO ex44.daily_zone_revenue
SELECT toDate(pickup_datetime) AS day, pickup_location_id, count() AS trips, sum(total_amount) AS revenue
FROM ex44.trips GROUP BY day, pickup_location_id;
