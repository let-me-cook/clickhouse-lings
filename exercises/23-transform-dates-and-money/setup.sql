CREATE DATABASE ex23;
CREATE TABLE ex23.payments
(
    payment_id  UInt32,
    paid_at     DateTime,
    amount      Decimal(12, 2),
    country     LowCardinality(String)
)
ENGINE = MergeTree ORDER BY payment_id;
INSERT INTO FUNCTION file('ex23/payments.csv', 'CSVWithNames', 'payment_id UInt32, paid_at String, amount String, country String')
WITH toDateTime('2024-01-01 00:00:00') + (cityHash64(number) % (86400 * 365)) AS t,
     (cityHash64(number, 1) % 500000) AS cents
SELECT number + 1,
       formatDateTime(t, '%d/%m/%Y %H:%i'),
       concat('$', if(intDiv(cents, 100) >= 1000, concat(toString(intDiv(cents, 100000)), ',', leftPad(toString(intDiv(cents, 100) % 1000), 3, '0')), toString(intDiv(cents, 100))), '.', leftPad(toString(cents % 100), 2, '0')),
       concat(if(number % 3 = 0, ' ', ''), [' germany', 'France ', 'SPAIN', 'italy', ' Netherlands ', 'poland'][cityHash64(number, 2) % 6 + 1], if(number % 5 = 0, '  ', ''))
FROM numbers(40000)
SETTINGS engine_file_truncate_on_insert = 1;
