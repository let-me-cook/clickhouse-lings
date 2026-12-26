CREATE VIEW ex28.answer AS
SELECT date, price, street, town
FROM lings_data.uk_prices
WHERE county = 'GREATER LONDON' AND date >= '2022-01-01' AND date < '2023-01-01'
ORDER BY price DESC, date, street, town
LIMIT 10
