SELECT count(), sum(cityHash64(customer_id, email, country, signup_date)) FROM (
   SELECT number + 1 AS customer_id,
          concat('user', toString(number + 1),
                 multiIf(cityHash64(number, 1) % 100 = 0, '@example.test',
                         cityHash64(number, 1) % 100 = 1, '@example.test.org',
                         cityHash64(number, 1) % 100 = 2, '@example.testing',
                         ['@mail.com', '@corp.io', '@example.com', '@post.net'][cityHash64(number, 2) % 4 + 1])) AS email,
          ['DE','FR','US','GB','NL','IN'][cityHash64(number, 3) % 6 + 1] AS country,
          toDate('2020-01-01') + cityHash64(number, 4) % 1500 AS signup_date
   FROM numbers(100000)
)
   WHERE NOT endsWith(email, '@example.test')
