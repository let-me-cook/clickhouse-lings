CREATE TABLE ex07.sales_by_town
ENGINE = MergeTree
ORDER BY (town, date)
AS SELECT * FROM lings_data.uk_prices;
