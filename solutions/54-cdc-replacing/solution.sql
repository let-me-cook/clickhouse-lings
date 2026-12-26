CREATE TABLE ex54.accounts
(
    id UInt32, name String, balance Decimal(12, 2), lsn UInt64, is_deleted UInt8
)
ENGINE = ReplacingMergeTree(lsn, is_deleted) ORDER BY id;
INSERT INTO ex54.accounts SELECT id, name, balance, lsn, op = 'D' FROM ex54.cdc_events;
