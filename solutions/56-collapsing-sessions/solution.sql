CREATE TABLE ex56.user_sessions
(
    user_id UInt32, page_views UInt32, duration_s UInt32, sign Int8
)
ENGINE = CollapsingMergeTree(sign) ORDER BY user_id;
INSERT INTO ex56.user_sessions SELECT user_id, page_views, duration_s, 1 FROM ex56.initial_state;
INSERT INTO ex56.user_sessions SELECT user_id, page_views, duration_s, -1 FROM ex56.initial_state
WHERE user_id IN (SELECT user_id FROM ex56.changes);
INSERT INTO ex56.user_sessions SELECT user_id, page_views, duration_s, 1 FROM ex56.changes;
