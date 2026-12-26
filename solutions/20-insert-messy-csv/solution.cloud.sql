SET format_csv_delimiter = ';', input_format_csv_skip_first_lines = 3, format_csv_null_representation = 'N/A';
INSERT INTO ex20.readings
FROM INFILE '/var/lib/clickhouse/user_files/ex20/readings.csv'
SELECT * FROM input('sensor_id UInt32, reading_time DateTime, temperature Nullable(Float32), humidity Nullable(Float32), status String')
FORMAT CSVWithNames;
