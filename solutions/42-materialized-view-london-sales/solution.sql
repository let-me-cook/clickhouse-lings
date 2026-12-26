CREATE TABLE ex42.london_sales
(
    date Date, price UInt32, district LowCardinality(String), street LowCardinality(String),
    type Enum8('other' = 0, 'terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4)
)
ENGINE = MergeTree ORDER BY (district, date);

CREATE MATERIALIZED VIEW ex42.london_sales_mv TO ex42.london_sales AS
SELECT date, price, district, street, type FROM ex42.sales WHERE town = 'LONDON';

INSERT INTO ex42.london_sales
SELECT date, price, district, street, type FROM ex42.sales WHERE town = 'LONDON';
