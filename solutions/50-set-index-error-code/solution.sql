ALTER TABLE ex50.logs ADD INDEX error_code_set error_code TYPE set(10) GRANULARITY 1;
ALTER TABLE ex50.logs MATERIALIZE INDEX error_code_set SETTINGS mutations_sync = 2;
