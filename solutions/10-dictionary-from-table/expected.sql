SELECT ifNull(z.borough, '') AS borough, count() AS trips
FROM ex10.trips AS t
LEFT JOIN ex10.zones AS z ON t.pickup_location_id = z.id
GROUP BY borough
ORDER BY trips DESC
