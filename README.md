# clickhouse-lings

Rustlings-style practice for the **ClickHouse Certified Developer** exam. The exam is
hands-on: about 10-12 tasks in 2 hours, typed into `clickhouse-client` against a real
service with the docs open, and graded on the end state. This repo gives you the same loop
locally: read a task, solve it in `clickhouse-client` against a real server with
realistically sized data, and let a checker grade what you built.

- A single-node ClickHouse 26.11 server in a **WSL Containers (`wslc`)** container, data in a named volume
- Public datasets (28.6M UK property sales, 20M NYC taxi trips, crypto prices, lookup tables),
  loaded once into the `lings_data` database, plus small deterministic synthetic tables per exercise
- Exercises grouped by the [official exam objectives](https://clickhouse.com/learn/certification),
  each with an exam-style task, an isolated database, a checker and three progressive hints
- `lings mock`: a timed 2-hour mock exam with 10-12 tasks spread across all objectives

The runner is plain **Windows Python** (standard library only). Only ClickHouse runs in Linux,
alone in wslc's own small VM, which shuts itself down when you stop it. No WSL distro and no
Docker are needed. (Docker still works as a fallback, see the end of this file.)

## Install (Windows)

Prerequisites:

1. WSL Containers: `wsl --update` (needs WSL 2.9.3 or later; check with `wslc --version`).
2. Python 3.11+ on Windows (`py -3 --version`). Nothing to pip install except the runner itself.

Then, in PowerShell or Windows Terminal:

```powershell
git clone https://github.com/let-me-cook/clickhouse-lings
cd clickhouse-lings
py -3 -m pip install -e .      # puts a `lings` command on PATH (no .bat/.ps1 involved)
lings setup                    # creates the container, loads the datasets
```

Without the install step, `py -3 -m chlings <command>` works the same from this folder.

`lings setup` creates the container (pulling the image the first time) and loads the shared
datasets. If `data/snapshot/` holds a local copy (`<table>.sql` + `<table>.native.zst`, ~575 MB),
loading takes under a minute; otherwise about 650 MB is downloaded from public S3 buckets.
Re-running it is safe: datasets that are already loaded are skipped.

### Memory

- `config/server.xml` caps ClickHouse at 3 GB (`max_server_memory_usage`) with small caches;
  `config/users.xml` caps a single query at 2.5 GB and 4 threads. All 57 exercises pass with this.
- The container is limited to 4 GB (`-m 4G`), and the wslc VM itself to 4 GB via
  `%LOCALAPPDATA%\wslc\settings.yaml` (`session.memorySize: 4GB`). Apply edits to that file
  with `wslc system session terminate`.
- In Task Manager the VM shows as `vmmemwslc-…`. Expect ~0.6 GB idle and up to ~3 GB on the
  heaviest exercises (Linux keeps file cache until the cap).
- `lings down` stops ClickHouse; about 30 s later the wslc VM shuts down and frees **all** of
  its memory. Any `lings` command (or `lings up`) starts it again, which takes a few seconds.

The server listens on `127.0.0.1:8123` (HTTP) and `127.0.0.1:9000` (native) only.

## Daily use

```powershell
lings list            # all exercises, grouped by objective, with progress
lings next            # set up and show the next unfinished exercise
lings client          # open clickhouse-client inside the container (where you do the work)
lings check           # grade the current exercise (or: lings check 07)
lings hint            # next hint for the current exercise (up to 3; the last links the docs)
lings reset 07        # drop the exercise database(s) and recreate the starting state
lings show 07         # show a task (sets it up the first time)
lings local           # clickhouse-local: look at exercise files with file()
lings status          # server, datasets and mock-exam history
lings up / lings down # start / stop ClickHouse (data is kept); commands auto-start it anyway
```

Typical loop: `lings next`, read the task, then in a second terminal pane run `lings client`
and solve it (the docs at clickhouse.com/docs are allowed, just like in the exam), then
`lings check`. If a check fails, the message says what was expected and what was found,
without giving the answer away.

In `lings client`, Enter adds a new line and a query runs when a line ends with `;`
(`--multiline`). Tab autocompletes, so indent with spaces (or not at all; whitespace is ignored).

Each exercise works in its own database (`ex07`, `ex42`, ...), created by its setup script.
Shared datasets live in `lings_data`; treat them as read-only.

Local files: tasks that load "a local file" put it under `/var/lib/clickhouse/user_files/exNN/`
inside the container. `lings client` runs clickhouse-client in that container, so
`INSERT ... FROM INFILE '/var/lib/clickhouse/user_files/...'` works. The server-side `file('exNN/...')`
table function can read those files too.

### ClickHouse Cloud

The exercises can run on a ClickHouse Cloud service instead of the local server:

```powershell
lings cloud login     # asks for host, user and password (Cloud console: Connect > native client)
lings setup           # loads the shared datasets into the service, once
lings cloud off       # back to the local server
lings cloud on        # use the saved Cloud connection again
lings cloud logout    # forget the connection and delete the saved password
```

After that every command (`next`, `client`, `check`, `mock`, ...) works on your service.

- **Use a practice service.** `lings` creates and drops databases named `exNN` in it, plus
  `lings_data`. Storage and compute are billed by ClickHouse as usual.
- `clickhouse-client` runs in a small client-only container (`clickhouse-lings-client`), because
  there is no native Windows client. Switching to Cloud stops the local server to free its memory.
- Most file exercises (04, 19, 20, 21, 23) give a link on Cloud: the files are in `data/files/` in this
  repo, and the service reads them with `url()`. A fork can point `LINGS_FILES_URL` at its own copy.
- Exercises 13-15 are about loading a *local* file, so there the file is on your side and you send it with
  `FROM INFILE`. `lings client` starts in the files folder, so short paths like `ex13/customers.csv` work.
  `lings local` opens clickhouse-local, where `file()` works, to look at the file.
- Passed exercises count on both servers, but the databases are separate: the first `lings next` or
  `lings show` on the other server sets the exercise up there.
- The password is stored in plain text in `.lings/cloud.json` (git-ignored) and inside the client
  container. `lings cloud logout` removes both.
- If the connection fails, check the service's IP access list and that port 9440 isn't blocked.

#### Log in with a Cloud API key

```bash
lings cloud login --api-key-file ~/path/to/key.txt     # lines ending in API_KEY=... and API_SECRET=...
```

Instead of asking for a password, this finds the service (`--service NAME` if there are several), **sets a new
password for its `default` user**, and sets its idle timeout to 60 minutes. After that `lings down` stops the
service, so no compute is billed, and `lings up` or any other command that needs it starts it again. Only the
key file's location is saved, so keep the file where it is.

#### macOS (no container)

On a Mac, `lings` works with ClickHouse Cloud only and uses the native `clickhouse` program, not a container:

```bash
brew install --cask clickhouse
uv tool install --python 3.12 -e .     # or pip install -e . with Python 3.11+
lings cloud login
lings setup
```

The files for exercises 13-15 are in `.lings/user_files/`. The password is
in `.lings/cloud.json` and `.lings/client.xml` (both git-ignored, readable only by you); `lings cloud logout`
removes both. `LINGS_ENGINE=docker` selects the container setup instead.

### Mock exam

```bash
lings mock start       # picks 10-12 tasks spread over all 5 objective groups, starts a 2h timer
lings mock             # status: time left + task list
lings mock show 3      # read task 3 (no hints in mock mode)
lings mock reset 3     # reset task 3's database
lings mock finish      # score everything now
```

During a mock, `check`, `hint` and `show` are disabled for the mock's exercises, like the
real exam. Every `lings` command shows the remaining time. When the timer runs out, the next
`lings mock` command scores the exam automatically. Tasks are weighted by difficulty (1-3
points), and 70% is a pass, matching the real exam's pass mark. Results are stored in the
mock history (`lings status`). Options: `--seed N` repeats a selection, `--count N` sets
the number of tasks, and `--minutes M` changes the duration.

Progress is stored in `.lings/progress.json`. Delete it to start over.

## Exam objectives → exercises

<!-- OBJECTIVES:BEGIN -->
| Objective | Exercises |
|---|---|
| **1. Modeling data** | |
| 1.1 Create a new database | 01 Create a database with a comment (★)<br>02 New database, then move a table into it (★★) |
| 1.2 Create a table that meets given criteria or matches a file format | 03 Create a table from a specification (★)<br>04 Create a table that matches a CSV file, then load it (★★) |
| 1.3 Choose efficient column data types | 05 Choose efficient column types (property sales) (★★)<br>06 Fix an inferred schema (taxi trips) (★★) |
| 1.4 Define an efficient primary key for a MergeTree table's query patterns | 07 Primary key for a known query pattern (★★)<br>08 Primary key column order and cardinality (★★★)<br>09 Sorting key longer than the primary key (★★) |
| 1.5 Define and query a dictionary | 10 Dictionary over a lookup table (★★)<br>11 Dictionary loaded from a URL (★★)<br>12 Time-ranged dictionary for exchange rates (★★★) |
| **2. Inserting data** | |
| 2.1 Insert a local file into a table | 13 Load a local CSV file (★)<br>14 Load a compressed TSV whose columns are in a different order (★★)<br>15 Load newline-delimited JSON with a nested object (★★) |
| 2.2 Insert a file from cloud storage into a table | 16 Load a Parquet file from S3 (★)<br>17 Load and clean a quirky CSV from S3 (★★★)<br>18 Load a small lookup CSV from S3 (★) |
| 2.3 Insert a Parquet, CSV or TSV file into a table | 19 Load a Parquet file whose columns are named differently (★★)<br>20 Load a CSV with a preamble, semicolons and N/A values (★★)<br>21 Load a TSV file that contains some broken rows (★★) |
| 2.4 Apply minor transformations to columns during insert | 22 Clean up raw property data while inserting (★★)<br>23 Parse European dates and currency strings on insert (★★)<br>24 Compute a column automatically on insert (★★) |
| 2.5 Insert data from one table into another | 25 Copy a filtered subset into another table (★)<br>26 Copy one month into a daily-partitioned table (★★)<br>27 Migrate rows into a new schema (★★) |
| **3. Analyzing data** | |
| 3.1 Write a query that meets a given criterion | 28 Ten priciest sales in a county (★)<br>29 Towns well above the national average (★★)<br>30 Where JFK trips end (★★) |
| 3.2 Write queries using regular functions (string search, time truncation, ...) | 31 Streets named after churches (★)<br>32 Taxi trips per quarter hour (★★)<br>33 Domains behind checkout traffic (★★)<br>34 Sales by day of the week (★★) |
| 3.3 Write queries using aggregate functions (min/max/sum/avg, uniques, quantiles) | 35 Price statistics per property type (★)<br>36 Exact quantiles per county (★★)<br>37 Busiest towns with conditional aggregates (★★) |
| 3.4 Use GROUP BY to aggregate into time buckets or other groupings | 38 Monthly sales and average price (★)<br>39 Weekly signups including empty weeks (★★★)<br>40 Monthly report with subtotals and grand total (★★)<br>41 Price band histogram (★★) |
| **4. Optimizing query performance** | |
| 4.1 Define a materialized view storing a non-aggregation query result | 42 Materialized view that filters and copies new rows (★★)<br>43 Materialized view that parses raw log lines (★★) |
| 4.2 Define a materialized view storing aggregates (AggregatingMergeTree / SummingMergeTree) | 44 Pre-aggregate with SummingMergeTree (★★)<br>45 Monthly statistics with AggregatingMergeTree (★★★)<br>46 Query a table that holds aggregation states (★★) |
| 4.3 Define a projection on a table | 47 Speed up a query with a projection (★★)<br>48 Aggregate projection for a dashboard query (★★★) |
| 4.4 Define a set or minmax skipping index | 49 Minmax skipping index on a correlated column (★★)<br>50 Set skipping index for a rare value (★★★) |
| **5. Deduplication and mutations** | |
| 5.1 Perform a lightweight delete | 51 Remove test accounts with a lightweight delete (★)<br>52 Erase the orders of customers who requested deletion (★★) |
| 5.2 Implement an efficient upsert strategy with ReplacingMergeTree | 53 Upserts where the latest timestamp wins (★★)<br>54 Apply a change feed with inserts, updates and deletes (★★★)<br>55 Current stock per warehouse despite unmerged duplicates (★★) |
| 5.3 Implement an efficient frequent-update strategy with CollapsingMergeTree | 56 Frequent updates with CollapsingMergeTree (★★)<br>57 Current cart state from collapsing rows (★★) |

Total: 57 exercises.
<!-- OBJECTIVES:END -->

## Avoiding spoilers

- Reference solutions are in `solutions/`. The runner never prints them, so don't open that
  directory until you've solved an exercise (or given up).
- `exercises/NN-*/check.py` shows *what* is graded (thresholds, structural requirements).
  Reading it is a mild spoiler, but it contains no solutions. Expected results for query tasks
  are computed from `solutions/NN-*/expected.sql`.
- Hints are revealed one at a time. Only the last one links to the docs page that has the answer.

## Layout

```
chlings/                 runner (main.py), container control (engine.py), clickhouse-client
                         wrapper (ch.py), checker helpers, dataset loader
config/                  server + user profile overrides (mounted read-only into the container)
data/files/              exercise files that Cloud services read by URL
data/snapshot/           optional local copy of lings_data (DDL + Native/zstd), mounted at /snapshot
exercises/NN-slug/       exercise.toml (task + hints), setup.sql, check.py
solutions/NN-slug/       solution.sql (+ expected.sql, solution.cloud.sql)   <- spoilers
tools/verify.py          maintainer check: start state fails, reference solution passes
pyproject.toml           only to install the `lings` command
lings, setup.sh,         Linux/Docker fallback (bash wrapper, compose file)
  docker-compose.yml
vendor/                  clone of ClickHouse/clickhouse-academy (source material, git-ignored)
```

## Notes on the environment

- `config/users.xml` turns on `s3_allow_server_credentials_in_user_queries`. ClickHouse 26.x
  otherwise rejects a plain `s3('https://public-bucket/...')` unless you add `NOSIGN`. The
  container has no AWS credentials, so this only restores the ClickHouse Cloud behaviour that
  the exam and the courses use. It also sets `date_time_input_format = best_effort`, as Cloud does.
- `query_log` is enabled with a short flush interval; checkers use it to measure rows read.
- The container is created by `chlings/engine.py` (wslc has no compose support). After editing
  `config/`, run `lings up --recreate`; data in the volume is kept.
- To wipe everything: `wslc stop clickhouse-lings`, `wslc rm clickhouse-lings`,
  `wslc volume rm clickhouse-lings-data`, then `lings setup` again.
- Maintainer check of every exercise: `py -3 tools\verify.py` (the `-3` makes the `py`
  launcher ignore the Linux shebang).

### Docker fallback (Linux or a WSL distro)

`./setup.sh` still works inside a Linux/WSL distro with Docker Engine: it starts the server
with `docker compose up -d --wait` and sets `LINGS_ENGINE=docker`. Set `LINGS_ENGINE=docker`
yourself when running `./lings` there; otherwise the runner prefers `wslc.exe` when it can see it.

## Source material and license

Exercise ideas and datasets come partly from the lab solutions in
[ClickHouse/clickhouse-academy](https://github.com/ClickHouse/clickhouse-academy) (mainly
`realtime-analytics` and `query-optimization`, with `developer` and `fundamentals` as secondary
sources). It is cloned into `vendor/`. No solution file is copied verbatim: task prompts were
reverse-engineered from what each lab achieves, and exercises for objectives the labs don't
cover were written from scratch.

That repository is licensed **Creative Commons Attribution-NonCommercial-ShareAlike 4.0
(CC BY-NC-SA 4.0)**. It permits copying and adapting the material for **non-commercial**
purposes, provided you **give attribution** and **share adaptations under the same license**.
Because parts of this exercise set are adapted from it, treat clickhouse-lings as CC BY-NC-SA
4.0 too: fine for personal study and sharing with other learners, not for commercial use.
The datasets are public datasets hosted by ClickHouse; see their original sources for their terms.
