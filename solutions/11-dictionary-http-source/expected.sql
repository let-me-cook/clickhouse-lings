SELECT s.month AS month, s.sales AS sales, toFloat64(r.variable) AS variable_rate
FROM (SELECT toStartOfMonth(date) AS month, count() AS sales FROM lings_data.uk_prices
      WHERE toYear(date) = 2022 GROUP BY month) AS s
LEFT JOIN lings_data.mortgage_rates AS r ON toStartOfMonth(r.month) = s.month
ORDER BY month
