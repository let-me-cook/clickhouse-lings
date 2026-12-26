INSERT INTO ex27.events_v2
SELECT id, toDateTime(ts), JSONExtractUInt(payload, 'user'), JSONExtractString(payload, 'action')
FROM ex27.events_v1;
