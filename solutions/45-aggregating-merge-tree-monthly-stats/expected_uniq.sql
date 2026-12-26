SELECT toStartOfMonth(date) AS month, uniqExact(postcode1) AS unique_postcodes
FROM ex45.sales WHERE date < '2099-01-01' GROUP BY month
