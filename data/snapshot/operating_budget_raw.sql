CREATE TABLE lings_data.operating_budget_raw
(
    `fiscal_year` String,
    `service` String,
    `department` String,
    `program` String,
    `description` String,
    `item_category` String,
    `approved_amount` String,
    `recommended_amount` String,
    `actual_amount` Float64,
    `fund` String,
    `fund_type` String
)
ENGINE = MergeTree
ORDER BY tuple()
SETTINGS index_granularity = 8192
