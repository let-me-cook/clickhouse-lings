INSERT INTO ex14.events (ts, event_type, user_id, value)
FROM INFILE '/var/lib/clickhouse/user_files/ex14/events.tsv.gz' COMPRESSION 'gzip'
FORMAT TabSeparated;
