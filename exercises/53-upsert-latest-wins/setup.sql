CREATE DATABASE ex53;
CREATE TABLE ex53.products_snapshot
(
    product_id UInt32, name String, price Decimal(10, 2), updated_at DateTime
)
ENGINE = MergeTree ORDER BY product_id;
INSERT INTO ex53.products_snapshot
SELECT number + 1, concat('Product ', toString(number + 1), ' snapshot'),
       toDecimal64(5 + (cityHash64(number) % 20000) / 100, 2),
       toDateTime('2024-06-01 00:00:00') + number
FROM numbers(10000);
CREATE TABLE ex53.product_updates
(
    update_id UInt32, product_id UInt32, name String, price Decimal(10, 2), updated_at DateTime
)
ENGINE = MergeTree ORDER BY update_id;
INSERT INTO ex53.product_updates
SELECT number AS update_id, 1 + cityHash64(number, 5) % 10000 AS product_id,
       concat('Product ', toString(product_id), ' u', toString(number)),
       toDecimal64(5 + (cityHash64(number, 6) % 20000) / 100, 2),
       toDateTime('2024-05-01 00:00:00') + cityHash64(number, 7) % (61 * 86400) AS updated_at
FROM numbers(30000)
ORDER BY cityHash64(number, 99);
