CREATE DATABASE ex04;
INSERT INTO FUNCTION file('ex04/products.csv', 'CSVWithNames')
SELECT
    number + 1 AS product_id,
    concat('SKU-', leftPad(toString(number + 1), 6, '0')) AS sku,
    concat(['Classic','Ultra','Mini','Pro','Eco','Smart'][number % 6 + 1], ' ',
           ['Kettle','Lamp','Chair','Desk','Fan','Mug','Shelf','Clock'][intDiv(number, 6) % 8 + 1], ' ',
           toString(number % 97)) AS name,
    ['kitchen','lighting','furniture','office','garden','decor','storage','electronics'][cityHash64(number) % 8 + 1] AS category,
    round(2 + (cityHash64(number, 1) % 50000) / 100, 2) AS price,
    cityHash64(number, 2) % 5 != 0 AS in_stock,
    toDate('2015-01-01') + cityHash64(number, 3) % 3500 AS launched_on,
    round((cityHash64(number, 4) % 20000) / 1000, 3) AS weight_kg
FROM numbers(5000)
SETTINGS engine_file_truncate_on_insert = 1;
