CREATE VIEW ex30.answer AS
SELECT z.borough AS borough, z.zone AS zone, count() AS trips
FROM lings_data.nyc_taxi AS t
INNER JOIN lings_data.taxi_zones AS z ON t.dropoff_location_id = z.id
WHERE t.pickup_location_id IN (SELECT id FROM lings_data.taxi_zones WHERE zone = 'JFK Airport')
GROUP BY z.borough, z.zone
ORDER BY trips DESC, zone
LIMIT 10
