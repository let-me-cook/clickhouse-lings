CREATE VIEW ex57.answer AS
SELECT user_id, sum(item_count * sign) AS item_count, sum(cart_value * sign) AS cart_value
FROM ex57.carts GROUP BY user_id HAVING sum(sign) > 0;
