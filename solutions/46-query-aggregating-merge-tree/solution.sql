CREATE VIEW ex46.answer AS
SELECT month, shop, n AS orders, rev AS revenue, round(rev / n, 2) AS avg_order, big AS biggest_order, cust AS unique_customers
FROM
(
    SELECT toStartOfMonth(day) AS month, shop, countMerge(orders) AS n, sumMerge(revenue) AS rev,
           maxMerge(biggest) AS big, uniqExactMerge(customers) AS cust
    FROM ex46.daily_shop GROUP BY month, shop
);
