WITH splitByChar(' ', postcode) AS pc, lower(substring(id, 2, 36)) AS uid
SELECT count(), sum(toUInt32(price)), sum(toUInt32(toDate(substring(date, 1, 10)))), sum(cityHash64(uid)),
       sum(cityHash64(uid, pc[1], pc[2])),
       sum(cityHash64(uid, transform(type, ['T','S','D','F','O'], ['terraced','semi-detached','detached','flat','other'], 'other'))),
       sum(cityHash64(uid, toUInt8(is_new = 'Y'))),
       sum(cityHash64(uid, transform(duration, ['F','L','U'], ['freehold','leasehold','unknown'], 'unknown'))),
       sum(cityHash64(uid, town))
FROM ex22.raw
