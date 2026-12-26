"""Exam objectives, condensed from https://clickhouse.com/learn/certification
(ClickHouse Certified Developer). See that page for the exact wording."""

GROUPS = {
    "1": "Modeling data",
    "2": "Inserting data",
    "3": "Analyzing data",
    "4": "Optimizing query performance",
    "5": "Deduplication and mutations",
}

OBJECTIVES = {
    "1.1": "Create a new database",
    "1.2": "Create a table that meets given criteria or matches a file format",
    "1.3": "Choose efficient column data types",
    "1.4": "Define an efficient primary key for a MergeTree table's query patterns",
    "1.5": "Define and query a dictionary",
    "2.1": "Insert a local file into a table",
    "2.2": "Insert a file from cloud storage into a table",
    "2.3": "Insert a Parquet, CSV or TSV file into a table",
    "2.4": "Apply minor transformations to columns during insert",
    "2.5": "Insert data from one table into another",
    "3.1": "Write a query that meets a given criterion",
    "3.2": "Write queries using regular functions (string search, time truncation, ...)",
    "3.3": "Write queries using aggregate functions (min/max/sum/avg, uniques, quantiles)",
    "3.4": "Use GROUP BY to aggregate into time buckets or other groupings",
    "4.1": "Define a materialized view storing a non-aggregation query result",
    "4.2": "Define a materialized view storing aggregates (AggregatingMergeTree / SummingMergeTree)",
    "4.3": "Define a projection on a table",
    "4.4": "Define a set or minmax skipping index",
    "5.1": "Perform a lightweight delete",
    "5.2": "Implement an efficient upsert strategy with ReplacingMergeTree",
    "5.3": "Implement an efficient frequent-update strategy with CollapsingMergeTree",
}
