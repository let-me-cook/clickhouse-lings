CREATE TABLE ex04.products
(
    product_id   UInt32,
    sku          String,
    name         String,
    category     LowCardinality(String),
    price        Decimal(10, 2),
    in_stock     Bool,
    launched_on  Date,
    weight_kg    Float32
)
ENGINE = MergeTree
ORDER BY product_id;

INSERT INTO ex04.products
SELECT * FROM file('ex04/products.csv', 'CSVWithNames');
