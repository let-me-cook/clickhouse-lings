CREATE TABLE ex09.listings
ENGINE = MergeTree
PRIMARY KEY (county, town)
ORDER BY (county, town, street, date)
AS SELECT * FROM lings_data.uk_prices WHERE date >= '2015-01-01';
