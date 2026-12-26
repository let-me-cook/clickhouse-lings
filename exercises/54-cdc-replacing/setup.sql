CREATE DATABASE ex54;
   CREATE TABLE ex54.cdc_events
   (
       op LowCardinality(String), id UInt32, name String, balance Decimal(12, 2), lsn UInt64
   )
   ENGINE = MergeTree ORDER BY tuple();
   INSERT INTO ex54.cdc_events 
   SELECT op, id, name, balance, lsn FROM
   (
     SELECT id, j,
            [['I'], ['I','U'], ['I','U','U'], ['I','D'], ['I','U','D'], ['I','D','I'], ['I','D','I','U'], ['I','U','D','I','U']][cityHash64(id) % 8 + 1] AS pat,
            pat[j + 1] AS op,
            concat('acct-', toString(id), '-v', toString(j)) AS name,
            toDecimal64((cityHash64(id, j) % 1000000) / 100, 2) AS balance,
            toUInt64(j * 100000 + id) AS lsn
     FROM (SELECT number + 1 AS id FROM numbers(3000))
     ARRAY JOIN range(length(pat)) AS j
   )
   ORDER BY cityHash64(lsn)
;
