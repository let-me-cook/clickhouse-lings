CREATE TABLE ex05.sales
(
    price      UInt32,
    date       Date,
    postcode1  LowCardinality(String),
    postcode2  LowCardinality(String),
    type       Enum8('other' = 0, 'terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4),
    is_new     UInt8,
    duration   Enum8('unknown' = 0, 'freehold' = 1, 'leasehold' = 2),
    addr1      String,
    addr2      String,
    street     LowCardinality(String),
    locality   LowCardinality(String),
    town       LowCardinality(String),
    district   LowCardinality(String),
    county     LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY (postcode1, postcode2, date);

INSERT INTO ex05.sales SELECT * FROM ex05.sales_raw;
