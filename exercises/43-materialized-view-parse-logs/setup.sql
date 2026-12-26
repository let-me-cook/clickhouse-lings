CREATE DATABASE ex43;
CREATE TABLE ex43.raw_logs (line String) ENGINE = MergeTree ORDER BY tuple();
CREATE TABLE ex43.requests
(
    ts DateTime,
    method LowCardinality(String),
    path String,
    status UInt16,
    duration_ms UInt32
)
ENGINE = MergeTree ORDER BY ts;
INSERT INTO ex43.raw_logs
SELECT concat(formatDateTime(toDateTime('2024-05-01 00:00:00') + intDiv(number, 3), '%Y-%m-%dT%H:%i:%SZ'), ' ',
              ['GET','GET','GET','POST','PUT','DELETE'][cityHash64(number, 1) % 6 + 1], ' ',
              ['/api/users/' || toString(cityHash64(number, 2) % 500), '/api/orders', '/static/app.js',
               '/login', '/api/search?q=' || toString(cityHash64(number, 4) % 50), '/health'][cityHash64(number, 3) % 6 + 1], ' ',
              toString([200,200,200,201,301,404,500,503][cityHash64(number, 5) % 8 + 1]), ' ',
              toString(cityHash64(number, 6) % 4000), 'ms')
FROM numbers(40000);
