CREATE DATABASE ex42;
CREATE TABLE ex42.sales ENGINE = MergeTree ORDER BY (town, date)
AS SELECT * FROM lings_data.uk_prices WHERE date >= '2018-01-01';
