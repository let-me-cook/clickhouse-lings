SELECT warehouse, toInt64(sum(qty)) AS total_qty
FROM (SELECT warehouse, sku, argMax(qty, version) AS qty FROM ex55.inventory WHERE warehouse != 'zz-test' GROUP BY warehouse, sku)
GROUP BY warehouse
