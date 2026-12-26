ALTER TABLE ex49.orders ADD INDEX created_at_mm created_at TYPE minmax GRANULARITY 1;
ALTER TABLE ex49.orders MATERIALIZE INDEX created_at_mm SETTINGS mutations_sync = 2;
