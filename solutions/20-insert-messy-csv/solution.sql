INSERT INTO ex20.readings
SELECT * FROM file('ex20/readings.csv', 'CSVWithNames')
SETTINGS format_csv_delimiter = ';', input_format_csv_skip_first_lines = 3, format_csv_null_representation = 'N/A';
