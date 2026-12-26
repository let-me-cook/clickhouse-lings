CREATE TABLE ex03.page_views
(
    event_time    DateTime64(3, 'UTC'),
    user_id       UInt64,
    session_id    UUID,
    url           String,
    referrer      Nullable(String),
    country_code  FixedString(2),
    duration_ms   UInt32,
    tags          Array(String)
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(event_time)
ORDER BY (user_id, event_time);
