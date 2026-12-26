CREATE DATABASE ex56;
CREATE TABLE ex56.initial_state (user_id UInt32, page_views UInt32, duration_s UInt32) ENGINE = MergeTree ORDER BY user_id;
INSERT INTO ex56.initial_state
SELECT number + 1, 1 + cityHash64(number, 1) % 50, 10 + cityHash64(number, 2) % 3000 FROM numbers(5000);
CREATE TABLE ex56.changes (user_id UInt32, page_views UInt32, duration_s UInt32) ENGINE = MergeTree ORDER BY user_id;
INSERT INTO ex56.changes
SELECT user_id, page_views + 1 + cityHash64(user_id, 3) % 20, duration_s + 5 + cityHash64(user_id, 4) % 600
FROM ex56.initial_state WHERE cityHash64(user_id, 5) % 5 < 2;
