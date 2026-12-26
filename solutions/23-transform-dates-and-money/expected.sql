SELECT count(), sum(toUnixTimestamp(parseDateTime(paid_at, '%d/%m/%Y %H:%i'))),
       toFloat64(sum(toDecimal64(replaceAll(replaceAll(amount, '$', ''), ',', ''), 2))),
       sum(cityHash64(payment_id, upper(trimBoth(country))))
FROM file('ex23/payments.csv', 'CSVWithNames', 'payment_id UInt32, paid_at String, amount String, country String')
