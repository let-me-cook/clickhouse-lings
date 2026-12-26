CREATE DATABASE ex55;
CREATE TABLE ex55.inventory
(
    warehouse LowCardinality(String), sku UInt32, qty Int32, version UInt32
)
ENGINE = ReplacingMergeTree(version) ORDER BY (warehouse, sku);
SYSTEM STOP MERGES ex55.inventory;
INSERT INTO ex55.inventory SELECT ['north','south','east','west','central'][number % 5 + 1], intDiv(number, 5) + 1,
       toInt32(cityHash64(number, 1) % 500), 2 FROM numbers(5000);
INSERT INTO ex55.inventory SELECT ['north','south','east','west','central'][number % 5 + 1], intDiv(number, 5) + 1,
       toInt32(cityHash64(number, 2) % 500), 3 FROM numbers(5000) WHERE cityHash64(number, 9) % 2 = 0;
INSERT INTO ex55.inventory SELECT ['north','south','east','west','central'][number % 5 + 1], intDiv(number, 5) + 1,
       toInt32(cityHash64(number, 3) % 500), 1 FROM numbers(5000) WHERE cityHash64(number, 8) % 3 = 0;
INSERT INTO ex55.inventory SELECT ['north','south','east','west','central'][number % 5 + 1], intDiv(number, 5) + 1,
       toInt32(cityHash64(number, 4) % 500), 5 FROM numbers(5000) WHERE cityHash64(number, 7) % 4 = 0;
