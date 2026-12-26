CREATE DICTIONARY ex11.mortgage_rates_dict
(
    date      DateTime,
    variable  Decimal32(2),
    fixed     Decimal32(2),
    bank      Decimal32(2)
)
PRIMARY KEY date
SOURCE(HTTP(URL 'https://learnclickhouse.s3.us-east-2.amazonaws.com/datasets/mortgage_rates.csv' FORMAT 'CSVWithNames'))
LAYOUT(COMPLEX_KEY_HASHED())
LIFETIME(MIN 0 MAX 86400);

CREATE VIEW ex11.answer AS
SELECT
    toStartOfMonth(date) AS month,
    count() AS sales,
    toFloat64(dictGet('ex11.mortgage_rates_dict', 'variable', tuple(toDateTime(toLastDayOfMonth(month))))) AS variable_rate
FROM lings_data.uk_prices
WHERE toYear(date) = 2022
GROUP BY month
ORDER BY month;
