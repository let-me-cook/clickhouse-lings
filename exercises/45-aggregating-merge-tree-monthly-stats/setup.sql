CREATE DATABASE ex45;
CREATE TABLE ex45.sales ENGINE = MergeTree ORDER BY (postcode1, postcode2, date)
AS SELECT * FROM lings_data.uk_prices WHERE date >= '2015-01-01';
