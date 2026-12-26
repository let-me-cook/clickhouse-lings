CREATE DATABASE ex22;
CREATE TABLE ex22.raw
(
    id String, price String, date String, postcode String, type String,
    is_new String, duration String, town String
)
ENGINE = MergeTree ORDER BY tuple();
INSERT INTO ex22.raw
SELECT concat('{', upper(toString(generateUUIDv4(cityHash64(addr1, price)))), '}'),
       toString(price),
       concat(toString(date), ' 00:00'),
       if(postcode1 = '', '', concat(postcode1, ' ', postcode2)),
       transform(toString(type), ['terraced','semi-detached','detached','flat','other'], ['T','S','D','F','O'], 'O'),
       if(is_new = 1, 'Y', 'N'),
       transform(toString(duration), ['freehold','leasehold','unknown'], ['F','L','U'], 'U'),
       town
FROM lings_data.uk_prices
WHERE date >= '2012-01-01' AND date < '2013-07-01'
LIMIT 1000000;
CREATE TABLE ex22.sales
(
    id         UUID,
    price      UInt32,
    date       Date,
    postcode1  LowCardinality(String),
    postcode2  LowCardinality(String),
    type       Enum8('other' = 0, 'terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4),
    is_new     UInt8,
    duration   Enum8('unknown' = 0, 'freehold' = 1, 'leasehold' = 2),
    town       LowCardinality(String)
)
ENGINE = MergeTree ORDER BY (postcode1, postcode2, date);
