CREATE MATERIALIZED VIEW ex43.requests_mv TO ex43.requests AS
SELECT parseDateTimeBestEffort(p[1]) AS ts, p[2] AS method, p[3] AS path,
       toUInt16(p[4]) AS status, toUInt32OrZero(replaceOne(p[5], 'ms', '')) AS duration_ms
FROM (SELECT splitByChar(' ', line) AS p FROM ex43.raw_logs);

INSERT INTO ex43.requests
SELECT parseDateTimeBestEffort(p[1]), p[2], p[3], toUInt16(p[4]), toUInt32OrZero(replaceOne(p[5], 'ms', ''))
FROM (SELECT splitByChar(' ', line) AS p FROM ex43.raw_logs);
