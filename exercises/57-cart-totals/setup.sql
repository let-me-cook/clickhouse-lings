CREATE DATABASE ex57;
CREATE TABLE ex57.carts
(
    user_id UInt32, item_count Int32, cart_value Decimal(12, 2), sign Int8
)
ENGINE = CollapsingMergeTree(sign) ORDER BY user_id;
SYSTEM STOP MERGES ex57.carts;
INSERT INTO ex57.carts SELECT number + 1, toInt32(1 + cityHash64(number + 1, 0) % 12),
       toDecimal64((cityHash64(number + 1, 0, 9) % 50000) / 100, 2), 1 FROM numbers(3000);
INSERT INTO ex57.carts
SELECT u, toInt32(1 + cityHash64(u, 0) % 12), toDecimal64((cityHash64(u, 0, 9) % 50000) / 100, 2), -1
FROM (SELECT number + 1 AS u FROM numbers(3000)) WHERE cityHash64(u) % 3 = 0;
INSERT INTO ex57.carts
SELECT u, toInt32(1 + cityHash64(u, 1) % 12), toDecimal64((cityHash64(u, 1, 9) % 50000) / 100, 2), 1
FROM (SELECT number + 1 AS u FROM numbers(3000)) WHERE cityHash64(u) % 3 = 0;
INSERT INTO ex57.carts
SELECT u, toInt32(1 + cityHash64(u, 1) % 12), toDecimal64((cityHash64(u, 1, 9) % 50000) / 100, 2), -1
FROM (SELECT number + 1 AS u FROM numbers(3000)) WHERE cityHash64(u) % 9 = 0;
INSERT INTO ex57.carts
SELECT u, toInt32(1 + cityHash64(u, 2) % 12), toDecimal64((cityHash64(u, 2, 9) % 50000) / 100, 2), 1
FROM (SELECT number + 1 AS u FROM numbers(3000)) WHERE cityHash64(u) % 9 = 0;
INSERT INTO ex57.carts
SELECT u, toInt32(1 + cityHash64(u, (if(cityHash64(u) % 3 = 0, 1, 0) + if(cityHash64(u) % 9 = 0, 1, 0))) % 12), toDecimal64((cityHash64(u, (if(cityHash64(u) % 3 = 0, 1, 0) + if(cityHash64(u) % 9 = 0, 1, 0)), 9) % 50000) / 100, 2), -1
FROM (SELECT number + 1 AS u FROM numbers(3000)) WHERE cityHash64(u, 5) % 7 = 0;
