CREATE TABLE ex45.monthly_stats
(
    month Date,
    sales AggregateFunction(count),
    avg_price AggregateFunction(avg, UInt32),
    max_price SimpleAggregateFunction(max, UInt32),
    unique_postcodes AggregateFunction(uniq, LowCardinality(String))
)
ENGINE = AggregatingMergeTree ORDER BY month;

CREATE MATERIALIZED VIEW ex45.monthly_stats_mv TO ex45.monthly_stats AS
SELECT toStartOfMonth(date) AS month, countState() AS sales, avgState(price) AS avg_price,
       max(price) AS max_price, uniqState(postcode1) AS unique_postcodes
FROM ex45.sales GROUP BY month;

INSERT INTO ex45.monthly_stats
SELECT toStartOfMonth(date) AS month, countState() AS sales, avgState(price) AS avg_price,
       max(price) AS max_price, uniqState(postcode1) AS unique_postcodes
FROM ex45.sales GROUP BY month;
