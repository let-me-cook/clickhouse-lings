SELECT count(), sum(cityHash64(user_id, event_type, ts)), round(sum(value), 2), 0
FROM file('ex14/events.tsv.gz', 'TabSeparated', 'ts DateTime, event_type String, user_id UInt64, value Float64')
