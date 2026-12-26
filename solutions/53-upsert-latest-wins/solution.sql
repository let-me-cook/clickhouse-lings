CREATE TABLE ex53.products
(
    product_id UInt32, name String, price Decimal(10, 2), updated_at DateTime
)
ENGINE = ReplacingMergeTree(updated_at) ORDER BY product_id;
INSERT INTO ex53.products SELECT product_id, name, price, updated_at FROM ex53.products_snapshot;
INSERT INTO ex53.products SELECT product_id, name, price, updated_at FROM ex53.product_updates;
