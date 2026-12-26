CREATE DATABASE ex16;
CREATE TABLE ex16.crypto_prices
(
    trade_date    Date,
    crypto_name   LowCardinality(String),
    volume        Float32,
    price         Float32,
    market_cap    Float32,
    change_1_day  Float32
)
ENGINE = MergeTree ORDER BY (crypto_name, trade_date);
