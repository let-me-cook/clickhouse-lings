SELECT count(), toFloat64(sum(lifetime_value)), sum(cityHash64(email, country, signup_date))
FROM file('ex13/customers.csv', 'CSVWithNames',
          'customer_id UInt32, name String, email String, signup_date Date, country String, lifetime_value Decimal(12, 2)')
