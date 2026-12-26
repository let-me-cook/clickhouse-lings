CREATE DATABASE ex33;
CREATE TABLE ex33.web_logs
(
    ts      DateTime,
    url     String,
    status  UInt16
)
ENGINE = MergeTree ORDER BY ts;
INSERT INTO ex33.web_logs
SELECT toDateTime('2024-05-01 00:00:00') + intDiv(number * 7, 3) AS ts,
       concat(['https://', 'http://'][cityHash64(number, 1) % 4 = 0 ? 2 : 1],
              ['www.', ''][cityHash64(number, 2) % 3 = 0 ? 2 : 1],
              multiIf(h < 30, 'shop.example.com', h < 52, 'example.org', h < 66, 'store.acme.io', h < 76, 'books.example.net', h < 84, 'acme.io', h < 90, 'cart.example.com', 'blog.example.org'),
              ['/home', '/checkout', '/checkout/payment', '/product/17', '/product/42', '/search', '/cart', '/blog/checkout-tips', '/account'][cityHash64(number, 4) % 9 + 1],
              multiIf(cityHash64(number, 5) % 10 = 0, '?next=/checkout', cityHash64(number, 5) % 10 = 1, '?utm=mail', '')
       ) AS url,
       [200, 200, 200, 302, 404, 500][cityHash64(number, 6) % 6 + 1] AS status
FROM (SELECT number, cityHash64(number, 3) % 100 AS h FROM numbers(60000));
