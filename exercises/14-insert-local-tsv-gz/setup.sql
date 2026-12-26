CREATE DATABASE ex14;
CREATE TABLE ex14.events
(
    user_id      UInt64,
    event_type   LowCardinality(String),
    ts           DateTime,
    value        Float64,
    ingested_at  DateTime DEFAULT now()
)
ENGINE = MergeTree ORDER BY (user_id, ts);
INSERT INTO FUNCTION file('ex14/events.tsv.gz', 'TabSeparated')
SELECT toDateTime('2024-03-01 00:00:00') + cityHash64(number) % (86400 * 30) AS ts,
       ['view','click','add_to_cart','purchase','search'][cityHash64(number, 1) % 5 + 1] AS event_type,
       1000 + cityHash64(number, 2) % 20000 AS user_id,
       round((cityHash64(number, 3) % 100000) / 100, 2) AS value
FROM numbers(300000)
SETTINGS engine_file_truncate_on_insert = 1;
