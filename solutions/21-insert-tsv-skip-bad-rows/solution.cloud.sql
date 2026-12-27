INSERT INTO ex21.sales
SELECT * FROM file('ex21/sales.tsv', 'TSVWithNames')
SETTINGS input_format_allow_errors_num = 1000;
