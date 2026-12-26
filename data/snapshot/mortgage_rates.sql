CREATE TABLE lings_data.mortgage_rates
(
    `month` Date,
    `variable` Decimal(9, 2),
    `fixed` Decimal(9, 2),
    `bank` Decimal(9, 2)
)
ENGINE = MergeTree
ORDER BY month
SETTINGS index_granularity = 8192
