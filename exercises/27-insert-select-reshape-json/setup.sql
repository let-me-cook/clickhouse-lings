CREATE DATABASE ex27;
CREATE TABLE ex27.events_v1
(
    id       UInt64,
    ts       String,
    payload  String
)
ENGINE = MergeTree ORDER BY id;
INSERT INTO ex27.events_v1
SELECT number + 1,
       toString(toDateTime('2024-04-01 00:00:00') + cityHash64(number) % (86400 * 60)),
       concat('{"user": ', toString(1 + cityHash64(number, 1) % 50000),
              ', "action": "', ['click', 'view', 'scroll', 'purchase'][cityHash64(number, 2) % 4 + 1],
              '", "meta": {"v": ', toString(number % 7), ', "src": "app"}}')
FROM numbers(400000);
CREATE TABLE ex27.events_v2
(
    id       UInt64,
    ts       DateTime,
    user_id  UInt64,
    action   LowCardinality(String)
)
ENGINE = MergeTree ORDER BY (user_id, ts);
