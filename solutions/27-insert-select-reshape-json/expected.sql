SELECT count(), sum(cityHash64(id, toDateTime(ts))), sum(cityHash64(id, JSONExtractUInt(payload, 'user'))),
       sum(cityHash64(id, JSONExtractString(payload, 'action')))
FROM ex27.events_v1
