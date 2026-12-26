SELECT count(), sum(cityHash64(toUnixTimestamp(ts), toString(method), path, toUInt32(status), toUInt32(duration_ms)))
FROM (SELECT parseDateTimeBestEffort(p[1]) AS ts, p[2] AS method, p[3] AS path,
             toUInt16(p[4]) AS status, toUInt32OrZero(replaceOne(p[5], 'ms', '')) AS duration_ms
      FROM (SELECT splitByChar(' ', line) AS p FROM ex43.raw_logs WHERE line NOT LIKE '2099-%'))
