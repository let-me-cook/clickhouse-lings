INSERT INTO ex25.london_recent
SELECT date, price, district, street, type
FROM lings_data.uk_prices
WHERE town = 'LONDON' AND date >= '2020-01-01';
