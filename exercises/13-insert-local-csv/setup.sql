CREATE DATABASE ex13;
CREATE TABLE ex13.customers
(
    customer_id     UInt32,
    name            String,
    email           String,
    signup_date     Date,
    country         LowCardinality(String),
    lifetime_value  Decimal(12, 2)
)
ENGINE = MergeTree ORDER BY customer_id;
INSERT INTO FUNCTION file('ex13/customers.csv', 'CSVWithNames')
SELECT number + 1 AS customer_id,
       concat(['Ana','Ben','Chen','Dana','Eli','Fatima','Gus','Hana'][number % 8 + 1], ' ',
              ['Smith','Ng','Garcia','Okafor','Kim','Novak'][intDiv(number, 8) % 6 + 1]) AS name,
       concat('user', toString(number + 1), '@mail.example') AS email,
       toDate('2019-01-01') + cityHash64(number) % 2000 AS signup_date,
       ['DE','FR','US','GB','NL','IN','BR','JP'][cityHash64(number, 1) % 8 + 1] AS country,
       toDecimal64((cityHash64(number, 2) % 500000) / 100, 2) AS lifetime_value
FROM numbers(20000)
SETTINGS engine_file_truncate_on_insert = 1;
