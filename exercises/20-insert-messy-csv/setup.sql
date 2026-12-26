CREATE DATABASE ex20;
CREATE TABLE ex20.readings
(
    sensor_id     UInt32,
    reading_time  DateTime,
    temperature   Nullable(Float32),
    humidity      Nullable(Float32),
    status        LowCardinality(String)
)
ENGINE = MergeTree ORDER BY (sensor_id, reading_time);
INSERT INTO FUNCTION file('ex20/readings.csv', 'TSVRaw', 'line String')
SELECT line FROM
(
    SELECT 0 AS k, '# Sensor export v2' AS line
    UNION ALL SELECT 1, '# generated 2024-06-01 by gateway-07'
    UNION ALL SELECT 2, '# units: temperature=C humidity=%'
    UNION ALL SELECT 3, 'sensor_id;reading_time;temperature;humidity;status'
    UNION ALL
    SELECT 4 + number AS k,
           concat(toString(100 + number % 250), ';',
                  toString(toDateTime('2024-05-01 00:00:00') + intDiv(number, 250) * 300), ';',
                  if(cityHash64(number) % 33 = 0, 'N/A', toString(round(15 + (cityHash64(number, 1) % 2000) / 100, 1))), ';',
                  if(cityHash64(number, 2) % 47 = 0, 'N/A', toString(round(30 + (cityHash64(number, 3) % 6000) / 100, 1))), ';',
                  ['ok','ok','ok','ok','warn','fail'][cityHash64(number, 4) % 6 + 1])
    FROM numbers(50000)
)
ORDER BY k
SETTINGS engine_file_truncate_on_insert = 1;
