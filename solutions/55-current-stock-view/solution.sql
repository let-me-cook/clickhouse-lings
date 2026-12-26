CREATE VIEW ex55.answer AS
SELECT warehouse, sum(qty) AS total_qty FROM ex55.inventory FINAL GROUP BY warehouse;
