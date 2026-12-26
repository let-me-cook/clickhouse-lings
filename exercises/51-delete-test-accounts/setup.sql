CREATE DATABASE ex51;
   CREATE TABLE ex51.customers
   (
       customer_id  UInt32,
       email        String,
       country      LowCardinality(String),
       signup_date  Date
   )
   ENGINE = MergeTree ORDER BY customer_id;
   INSERT INTO ex51.customers 
   SELECT number + 1 AS customer_id,
          concat('user', toString(number + 1),
                 multiIf(cityHash64(number, 1) % 100 = 0, '@example.test',
                         cityHash64(number, 1) % 100 = 1, '@example.test.org',
                         cityHash64(number, 1) % 100 = 2, '@example.testing',
                         ['@mail.com', '@corp.io', '@example.com', '@post.net'][cityHash64(number, 2) % 4 + 1])) AS email,
          ['DE','FR','US','GB','NL','IN'][cityHash64(number, 3) % 6 + 1] AS country,
          toDate('2020-01-01') + cityHash64(number, 4) % 1500 AS signup_date
   FROM numbers(100000)
;
