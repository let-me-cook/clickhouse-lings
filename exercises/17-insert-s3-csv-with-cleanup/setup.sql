CREATE DATABASE ex17;
CREATE TABLE ex17.operating_budget
(
    fiscal_year         LowCardinality(String),
    service             LowCardinality(String),
    department          LowCardinality(String),
    program             LowCardinality(String),
    program_code        LowCardinality(String),
    description         String,
    item_category       LowCardinality(String),
    approved_amount     UInt32,
    recommended_amount  UInt32,
    actual_amount       Decimal(12, 2),
    fund                LowCardinality(String),
    fund_type           Enum8('GENERAL FUNDS' = 1, 'FEDERAL FUNDS' = 2, 'OTHER FUNDS' = 3)
)
ENGINE = MergeTree ORDER BY (fiscal_year, program);
