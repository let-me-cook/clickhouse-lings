"""Shared, read-only datasets in the `lings_data` database.

Exercises never modify `lings_data`; their setup scripts copy or sample from it
into their own `exNN` database. Loading is idempotent: a dataset whose table
already holds the expected number of rows is skipped.
"""
from __future__ import annotations

import time

from . import ch, engine
from .engine import ROOT

# Optional local copy of lings_data: data/snapshot/<table>.sql (DDL) + <table>.native.zst.
# The folder is mounted read-only at /snapshot in the container, so loading from it
# needs no download. Without it, datasets are fetched from the public S3 URLs below.
SNAPSHOT_DIR = ROOT / "data" / "snapshot"

UK_URL = "https://learn-clickhouse.s3.us-east-2.amazonaws.com/uk_property_prices.snappy.parquet"
TAXI_URL = "https://datasets-documentation.s3.eu-west-3.amazonaws.com/nyc-taxi/clickhouse-academy/nyc_taxi_h1-2009.parquet"
ZONES_URL = "https://datasets-documentation.s3.eu-west-3.amazonaws.com/nyc-taxi/clickhouse-academy/taxi_zone_lookup.csv"
RATES_URL = "https://learnclickhouse.s3.us-east-2.amazonaws.com/datasets/mortgage_rates.csv"
CRYPTO_URL = "https://learnclickhouse.s3.us-east-2.amazonaws.com/datasets/crypto_prices.parquet"
BUDGET_URL = "https://learn-clickhouse.s3.us-east-2.amazonaws.com/operating_budget.csv"

# name -> (min_rows_expected, create+insert SQL)
DATASETS: list[tuple[str, int, str, str]] = [
    ("uk_prices", 28_000_000, "UK property sales 1995-2023 (~28.6M rows, ~230 MB download)", f"""
CREATE OR REPLACE TABLE lings_data.uk_prices
(
    price      UInt32,
    date       Date,
    postcode1  LowCardinality(String),
    postcode2  LowCardinality(String),
    type       Enum8('other' = 0, 'terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4),
    is_new     UInt8,
    duration   Enum8('unknown' = 0, 'freehold' = 1, 'leasehold' = 2),
    addr1      String,
    addr2      String,
    street     LowCardinality(String),
    locality   LowCardinality(String),
    town       LowCardinality(String),
    district   LowCardinality(String),
    county     LowCardinality(String)
)
ENGINE = MergeTree
ORDER BY (postcode1, postcode2, date);

INSERT INTO lings_data.uk_prices
SELECT price, CAST(date AS Date), postcode1, postcode2, type, is_new, duration,
       addr1, addr2, street, locality, town, district, county
FROM s3('{UK_URL}');
"""),
    ("nyc_taxi", 19_000_000,
     "NYC taxi trips Jan-Jun 2009, first 20M rows of the file (~350 MB download)", f"""
CREATE OR REPLACE TABLE lings_data.nyc_taxi
(
    trip_id              UInt64,
    vendor_id            UInt8,
    pickup_datetime      DateTime,
    dropoff_datetime     DateTime,
    passenger_count      UInt8,
    trip_distance        Decimal32(2),
    ratecode_id          LowCardinality(String),
    pickup_location_id   UInt16,
    dropoff_location_id  UInt16,
    payment_type         UInt8,
    fare_amount          Decimal32(2),
    extra                Decimal32(2),
    mta_tax              Decimal32(2),
    tip_amount           Decimal32(2),
    tolls_amount         Decimal32(2),
    total_amount         Decimal32(2)
)
ENGINE = MergeTree
ORDER BY (pickup_datetime, trip_id);

INSERT INTO lings_data.nyc_taxi
SELECT
    cityHash64(pickup_datetime, dropoff_datetime, pickup_location_id, dropoff_location_id,
               total_amount, trip_distance) AS trip_id,
    toUInt8OrZero(assumeNotNull(vendor_id)),
    toDateTime(assumeNotNull(pickup_datetime)),
    toDateTime(assumeNotNull(dropoff_datetime)),
    toUInt8(least(greatest(ifNull(passenger_count, 0), 0), 255)),
    toDecimal32(least(greatest(ifNull(trip_distance, 0), -9999), 9999), 2),
    ifNull(ratecode_id, ''),
    toUInt16OrZero(assumeNotNull(pickup_location_id)),
    toUInt16OrZero(assumeNotNull(dropoff_location_id)),
    toUInt8(least(greatest(ifNull(payment_type, 0), 0), 255)),
    toDecimal32(least(greatest(ifNull(fare_amount, 0), -99999), 99999), 2),
    toDecimal32(least(greatest(ifNull(extra, 0), -99999), 99999), 2),
    toDecimal32(least(greatest(ifNull(mta_tax, 0), -99999), 99999), 2),
    toDecimal32(least(greatest(ifNull(tip_amount, 0), -99999), 99999), 2),
    toDecimal32(least(greatest(ifNull(tolls_amount, 0), -99999), 99999), 2),
    toDecimal32(least(greatest(ifNull(total_amount, 0), -99999), 99999), 2)
FROM
(
    -- Row groups in this file are shuffled across months, so the first 20M rows are a
    -- representative ~24% sample of H1 2009. Reading sequentially keeps it deterministic
    -- and downloads only the first ~25% of the 1.4 GB file.
    SELECT * FROM s3('{TAXI_URL}') LIMIT 20000000
)
WHERE pickup_datetime IS NOT NULL AND dropoff_datetime IS NOT NULL
SETTINGS max_threads = 1, max_parsing_threads = 1;
"""),
    ("taxi_zones", 250, "NYC taxi zone lookup (265 rows)", f"""
CREATE OR REPLACE TABLE lings_data.taxi_zones
(
    id       UInt16,
    borough  LowCardinality(String),
    zone     String
)
ENGINE = MergeTree
ORDER BY id;

INSERT INTO lings_data.taxi_zones
SELECT toUInt16(c1), c2, c3
FROM s3('{ZONES_URL}', 'CSV', 'c1 String, c2 String, c3 String')
WHERE c1 != 'id' AND c1 != 'c1';
"""),
    ("mortgage_rates", 200, "UK monthly mortgage rates (small CSV)", f"""
CREATE OR REPLACE TABLE lings_data.mortgage_rates
(
    month     Date,
    variable  Decimal32(2),
    fixed     Decimal32(2),
    bank      Decimal32(2)
)
ENGINE = MergeTree
ORDER BY month;

INSERT INTO lings_data.mortgage_rates
SELECT toDate(date), variable, fixed, bank
FROM s3('{RATES_URL}', 'CSVWithNames');
"""),
    ("crypto_prices", 2_000_000, "Daily crypto prices (~2.4M rows, 36 MB parquet)", f"""
CREATE OR REPLACE TABLE lings_data.crypto_prices
(
    trade_date    Date,
    crypto_name   LowCardinality(String),
    volume        Float32,
    price         Float32,
    market_cap    Float32,
    change_1_day  Float32
)
ENGINE = MergeTree
ORDER BY (crypto_name, trade_date);

INSERT INTO lings_data.crypto_prices
SELECT CAST(trade_date AS Date), crypto_name, volume, price, market_cap, change_1_day
FROM s3('{CRYPTO_URL}');
"""),
    ("operating_budget_raw", 5_000, "South Dakota operating budget (~1 MB, '~'-delimited CSV)", f"""
CREATE OR REPLACE TABLE lings_data.operating_budget_raw
ENGINE = MergeTree ORDER BY tuple()
AS SELECT *
FROM s3('{BUDGET_URL}', 'CSVWithNames')
SETTINGS format_csv_delimiter = '~', schema_inference_make_columns_nullable = 0;
"""),
]


def status() -> dict[str, int]:
    """Row counts of loaded datasets (missing tables are absent)."""
    try:
        r = ch.rows("SELECT name, total_rows FROM system.tables WHERE database = 'lings_data'")
    except ch.CHError:
        return {}
    return {name: int(n or 0) for name, n in r}


def load(force: bool = False, only: list[str] | None = None, log=print) -> bool:
    ch.run("CREATE DATABASE IF NOT EXISTS lings_data COMMENT 'Shared read-only datasets for clickhouse-lings'")
    have = status()
    ok = True
    for name, min_rows, desc, sql in DATASETS:
        if only and name not in only:
            continue
        if not force and have.get(name, 0) >= min_rows:
            log(f"  [skip] lings_data.{name}: already loaded ({have[name]:,} rows)")
            continue
        t0 = time.time()
        ddl, data = SNAPSHOT_DIR / f"{name}.sql", SNAPSHOT_DIR / f"{name}.native.zst"
        # Cloud fetches from S3 itself, which beats uploading the snapshot from here.
        if not engine.CLOUD and ddl.exists() and data.exists():
            log(f"  [load] lings_data.{name}: from local snapshot ({data.stat().st_size / 1e6:,.0f} MB) ...")
            create = ddl.read_text(encoding="utf-8").strip().rstrip(";")
            create = create.replace("CREATE TABLE", "CREATE OR REPLACE TABLE", 1)
            sql = (f"{create};\nINSERT INTO lings_data.{name} FROM INFILE '/snapshot/{name}.native.zst' "
                   "COMPRESSION 'zstd' FORMAT Native;")
        else:
            log(f"  [load] lings_data.{name}: {desc} ...")
        try:
            ch.run(sql, timeout=7200)
        except ch.CHError as e:
            log(f"  [FAIL] lings_data.{name}: {e.short}")
            ok = False
            continue
        n = ch.scalar(f"SELECT count() FROM lings_data.{name}")
        log(f"         done: {int(n):,} rows in {time.time() - t0:.0f}s")
        if int(n) < min_rows:
            log(f"  [WARN] expected at least {min_rows:,} rows")
            ok = False
    ch.run("OPTIMIZE TABLE lings_data.taxi_zones FINAL; OPTIMIZE TABLE lings_data.mortgage_rates FINAL")
    return ok
