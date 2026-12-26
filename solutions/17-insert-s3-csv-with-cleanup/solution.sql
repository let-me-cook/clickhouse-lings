INSERT INTO ex17.operating_budget
WITH splitByChar('(', c4) AS parts
SELECT
    c1, c2, c3,
    trimBoth(parts[1]) AS program,
    splitByChar(')', parts[2])[1] AS program_code,
    c5, c6,
    toUInt32OrZero(c7), toUInt32OrZero(c8),
    toDecimal64(c9, 2),
    c10, c11
FROM s3('https://learn-clickhouse.s3.us-east-2.amazonaws.com/operating_budget.csv', 'CSV',
        'c1 String, c2 String, c3 String, c4 String, c5 String, c6 String, c7 String, c8 String, c9 String, c10 String, c11 String')
SETTINGS format_csv_delimiter = '~', input_format_csv_skip_first_lines = 1;
