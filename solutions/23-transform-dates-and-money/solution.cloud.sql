INSERT INTO ex23.payments
FROM INFILE '/var/lib/clickhouse/user_files/ex23/payments.csv'
SELECT
    payment_id,
    parseDateTime(paid_at, '%d/%m/%Y %H:%i'),
    toDecimal64(replaceRegexpAll(amount, '[$,]', ''), 2),
    upper(trimBoth(country))
FROM input('payment_id UInt32, paid_at String, amount String, country String')
FORMAT CSVWithNames;
