SELECT count(), sum(price), sum(toUInt32(date)), sum(cityHash64(toString(district), toString(street), toString(type), price))
FROM lings_data.uk_prices WHERE town = 'LONDON' AND date >= '2020-01-01'
