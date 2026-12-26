INSERT INTO ex23.payments
SELECT
    payment_id,
    parseDateTime(paid_at, '%d/%m/%Y %H:%i'),
    toDecimal64(replaceRegexpAll(amount, '[$,]', ''), 2),
    upper(trimBoth(country))
FROM file('ex23/payments.csv', 'CSVWithNames', 'payment_id UInt32, paid_at String, amount String, country String');
