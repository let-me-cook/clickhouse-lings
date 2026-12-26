CREATE DATABASE ex47;
CREATE TABLE ex47.sales ENGINE = MergeTree ORDER BY (postcode1, postcode2, date)
AS SELECT * FROM lings_data.uk_prices WHERE date >= '2010-01-01';
