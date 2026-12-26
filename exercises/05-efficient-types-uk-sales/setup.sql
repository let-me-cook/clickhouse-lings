CREATE DATABASE ex05;
CREATE TABLE ex05.sales_raw
(
    price String, date String, postcode1 String, postcode2 String, type String, is_new String,
    duration String, addr1 String, addr2 String, street String, locality String, town String,
    district String, county String
)
ENGINE = MergeTree ORDER BY tuple();
INSERT INTO ex05.sales_raw
SELECT toString(price), toString(date), postcode1, postcode2, toString(type), toString(is_new),
       toString(duration), addr1, addr2, street, locality, town, district, county
FROM lings_data.uk_prices
WHERE date >= '2019-01-01'
ORDER BY postcode1, postcode2, date;
OPTIMIZE TABLE ex05.sales_raw FINAL;
