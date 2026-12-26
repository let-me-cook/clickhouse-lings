CREATE DATABASE ex50;
CREATE TABLE ex50.logs
(
    service LowCardinality(String),
    ts DateTime,
    error_code UInt16,
    latency_ms UInt32,
    message String
)
ENGINE = MergeTree ORDER BY (service, ts);
INSERT INTO ex50.logs
SELECT s, ts, multiIf(inc, 503, cityHash64(n, 4) % 1500 = 0, 520, cityHash64(n, 5) % 700 = 1, 404, 0),
       cityHash64(n, 6) % 3000, concat('request handled ', toString(n))
FROM
(
    SELECT number AS n, concat('svc-', toString(cityHash64(number, 1) % 20)) AS s,
           toDateTime('2024-03-01 00:00:00') + intDiv(number, 4) AS ts,
           intDiv(number, 1000000) AS i,
           (number >= i * 1000000 + cityHash64(i, 7) % 900000
            AND number < i * 1000000 + cityHash64(i, 7) % 900000 + 2500
            AND concat('svc-', toString(cityHash64(i, 8) % 20)) = s
            AND cityHash64(number, 9) % 10 < 8) AS inc
    FROM numbers(10000000)
);
