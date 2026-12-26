SELECT count(), sum(cityHash64(order_id, toUInt32(JSONExtractUInt(customer, 'id')), JSONExtractString(customer, 'country'))),
       toFloat64(sum(toDecimal64(total, 2))), sum(toUnixTimestamp(parseDateTimeBestEffort(created_at, 'UTC')))
FROM file('ex15/orders.jsonl', 'JSONEachRow', 'order_id UInt64, customer String, total String, created_at String')
SETTINGS input_format_json_read_objects_as_strings = 1
