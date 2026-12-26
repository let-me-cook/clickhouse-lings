SELECT i.user_id AS user_id, if(c.user_id = 0, i.page_views, c.page_views) AS page_views,
       if(c.user_id = 0, i.duration_s, c.duration_s) AS duration_s
FROM ex56.initial_state AS i LEFT JOIN ex56.changes AS c ON i.user_id = c.user_id
