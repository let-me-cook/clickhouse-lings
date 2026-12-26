ALTER TABLE ex47.sales ADD PROJECTION by_town
(SELECT town, toYear(date) AS y, count(), avg(price) GROUP BY town, y);
ALTER TABLE ex47.sales MATERIALIZE PROJECTION by_town SETTINGS mutations_sync = 2;
