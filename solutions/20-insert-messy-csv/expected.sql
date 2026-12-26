WITH splitByChar(';', line) AS f
SELECT count(), countIf(f[3] = 'N/A'), countIf(f[4] = 'N/A'),
       round(sum(toFloat32OrNull(f[3])), 0), round(sum(toFloat32OrNull(f[4])), 0),
       sum(cityHash64(toUInt32(f[1]), toDateTime(f[2]), f[5]))
FROM file('ex20/readings.csv', 'LineAsString', 'line String')
WHERE line NOT LIKE '#%' AND line NOT LIKE 'sensor_id;%'
