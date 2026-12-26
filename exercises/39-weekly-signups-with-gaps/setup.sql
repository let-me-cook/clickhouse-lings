CREATE DATABASE ex39;
CREATE TABLE ex39.signups
(
    signup_id    UInt32,
    signed_up_at DateTime,
    plan         LowCardinality(String)
)
ENGINE = MergeTree ORDER BY signed_up_at;
INSERT INTO ex39.signups
SELECT number AS signup_id,
       toDateTime('2023-11-27 00:00:00') + (w * 7 + cityHash64(number, 4) % 7) * 86400 + cityHash64(number, 2) % 86400 AS signed_up_at,
       ['free', 'pro', 'team'][cityHash64(number, 3) % 3 + 1] AS plan
FROM (SELECT number, cityHash64(number) % 44 AS w FROM numbers(260))
WHERE w % 4 != 1 AND w NOT IN (14, 15);
