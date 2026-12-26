CREATE DICTIONARY ex12.fx_dict
(
    currency_id  UInt64,
    valid_from   Date,
    valid_to     Date,
    rate_to_usd  Float64
)
PRIMARY KEY currency_id
SOURCE(CLICKHOUSE(DB 'ex12' TABLE 'fx_rates'))
LAYOUT(RANGE_HASHED())
RANGE(MIN valid_from MAX valid_to)
LIFETIME(MIN 300 MAX 600);

CREATE VIEW ex12.answer AS
SELECT
    toStartOfMonth(order_date) AS month,
    currency_id,
    count() AS orders,
    round(sum(toFloat64(amount) * dictGet('ex12.fx_dict', 'rate_to_usd', currency_id, order_date)), 2) AS usd_total
FROM ex12.orders
GROUP BY month, currency_id
ORDER BY month, currency_id;
