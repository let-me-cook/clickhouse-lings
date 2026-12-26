CREATE DATABASE ex21;
CREATE TABLE ex21.sales
(
    sale_id     UInt32,
    sku         LowCardinality(String),
    qty         UInt16,
    unit_price  Decimal(8, 2),
    sold_at     DateTime
)
ENGINE = MergeTree ORDER BY sale_id;
INSERT INTO FUNCTION file('ex21/sales.tsv', 'TSVWithNames', 'sale_id UInt32, sku String, qty String, unit_price Decimal(8, 2), sold_at DateTime')
SELECT number + 1,
       concat('SKU-', toString(cityHash64(number) % 900 + 100)),
       if(cityHash64(number, 9) % 2500 = 7, ['twelve', 'n.a.', '3 units', '??'][number % 4 + 1], toString(1 + cityHash64(number, 1) % 20)),
       toDecimal64((99 + cityHash64(number, 2) % 20000) / 100, 2),
       toDateTime('2024-01-01 00:00:00') + cityHash64(number, 3) % (86400 * 90)
FROM numbers(100000)
SETTINGS engine_file_truncate_on_insert = 1;
