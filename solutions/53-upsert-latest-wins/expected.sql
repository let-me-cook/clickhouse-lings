SELECT product_id, argMax(name, updated_at) AS name, argMax(price, updated_at) AS price, max(updated_at) AS updated_at
FROM (SELECT product_id, name, price, updated_at FROM ex53.products_snapshot
      UNION ALL SELECT product_id, name, price, updated_at FROM ex53.product_updates) AS u
GROUP BY product_id SETTINGS prefer_column_name_to_alias = 1
