CREATE DICTIONARY ex10.zone_dict
(
    id       UInt64,
    borough  String,
    zone     String
)
PRIMARY KEY id
SOURCE(CLICKHOUSE(DB 'ex10' TABLE 'zones'))
LAYOUT(FLAT())
LIFETIME(MIN 300 MAX 3600);

CREATE VIEW ex10.answer AS
SELECT dictGet('ex10.zone_dict', 'borough', pickup_location_id) AS borough, count() AS trips
FROM ex10.trips
GROUP BY borough
ORDER BY trips DESC;
