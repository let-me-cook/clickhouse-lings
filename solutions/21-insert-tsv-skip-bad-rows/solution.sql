INSERT INTO ex21.sales FROM INFILE '/var/lib/clickhouse/user_files/ex21/sales.tsv'
SETTINGS input_format_allow_errors_num = 1000
FORMAT TSVWithNames;
