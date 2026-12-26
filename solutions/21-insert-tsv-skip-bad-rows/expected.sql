SELECT count(), sum(toUInt16(qty)), sum(sale_id), toFloat64(sum(unit_price)), 0
FROM file('ex21/sales.tsv', 'TSVWithNames', 'sale_id UInt32, sku String, qty String, unit_price Decimal(8, 2), sold_at DateTime')
WHERE toUInt16OrNull(qty) IS NOT NULL
