INSERT INTO ex13.customers FROM INFILE '/var/lib/clickhouse/user_files/ex13/customers.csv' FORMAT CSVWithNames;
