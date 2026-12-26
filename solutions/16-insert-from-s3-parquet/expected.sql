SELECT count(), uniqExact(crypto_name), sum(toUInt32(trade_date)), round(sum(toFloat64(price)), 0)
FROM lings_data.crypto_prices
