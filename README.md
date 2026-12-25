# Walmart Data Engineering Project

A hands-on data engineering project that uses **Neon PostgreSQL** as the operational source and **Databricks** for JDBC-based ingestion, Delta Lake storage, incremental processing, watermark management, and data validation.

> **Project status:** Bronze ingestion and validation are implemented. Silver/Gold transformations, Airflow orchestration, and the Microsoft Fabric handoff are planned next steps—not completed components.

## Architecture

![Walmart Data Engineering Architecture](walmart-data-engineering-architecture.png)

Solid arrows represent the implemented source-to-Bronze flow. Dashed arrows represent proposed or future components.

## Project objectives

- Load a Walmart-style operational dataset into Neon PostgreSQL.
- Isolate development work from the primary database by using a Neon database fork.
- Ingest source tables into Databricks using JDBC.
- Build a repeatable, timestamp-based incremental ingestion pattern.
- Store source data as managed Delta tables in a Bronze layer.
- Track ingestion progress with per-table watermarks.
- Validate source-to-Bronze consistency and ingestion metadata.
- Prepare the foundation for Silver/Gold transformations and orchestration.

## Technology stack

| Area | Technology |
|---|---|
| Operational database | Neon PostgreSQL |
| Source setup and SQL | PostgreSQL `psql`, Neon CLI |
| Development environment | VS Code |
| Lakehouse / processing | Databricks, Apache Spark |
| Ingestion connectivity | JDBC |
| Storage format | Delta Lake |
| Governance / catalog | Unity Catalog |
| Secrets | Databricks secret scope |
| Planned orchestration | Apache Airflow |
| Planned downstream analytics | Microsoft Fabric |

## Source dataset

The source database contains six tables in the `raw` schema:

| Table | Initial rows |
|---|---:|
| `customers` | 2,000 |
| `stores` | 25 |
| `products` | 500 |
| `employees` | 250 |
| `orders` | 10,000 |
| `order_items` | 30,021 |
| **Total** | **42,796** |

The CSV files were loaded into the matching PostgreSQL tables using PostgreSQL `COPY` (via `psql`).

## Database setup

Create a Neon project and database, then connect with the unpooled connection string from your local `.env` file. In PowerShell:

```powershell
$env:DATABASE_URL = (Get-Content .env |
  Where-Object { $_ -match '^DATABASE_URL_UNPOOLED=' } |
  Select-Object -First 1).Split('=',2)[1].Trim('"').Trim("'")

psql "$env:DATABASE_URL"
```

Create the project database and connect to it:

```sql
CREATE DATABASE walmart_db;
\c walmart_db
SELECT current_database();
```

Create the `raw` schema and six source tables using the SQL definition in your project (for example, `walmart_schema.sql`). Load the matching CSV files with `COPY`.

**Important:** Keep credentials out of Git. Do not commit `.env`, database URLs, passwords, tokens, or secret values.

## Source isolation

A Neon database fork was created from `walmart_db` for development and ingestion work. The fork provides an isolated working copy so experiments do not modify the primary database.

Use the fork's connection details for Databricks ingestion. Treat the primary database as the protected source.

## Databricks connection

The Databricks notebook connects to Neon PostgreSQL using Spark's JDBC data source. The database username and password are retrieved from a Databricks secret scope rather than being hard-coded in the notebook.

The connection string can be obtained with the Neon CLI:

```bash
neonctl connection-string --database-name walmart_db
```

Configure the JDBC URL, driver, and secret references in your Databricks environment. Never paste live credentials into notebooks, source files, screenshots, or this README.

## Bronze ingestion design

The current Bronze ingestion implementation:

1. Reads six tables from the Neon `raw` schema through JDBC.
2. Performs an initial full load when no prior watermark exists.
3. Uses `updated_timestamp` for timestamp-based incremental extraction.
4. Applies a five-minute lookback window to reduce the risk of missing late-arriving updates.
5. Adds ingestion metadata:
   - `ingestion_timestamp` — time the record was ingested.
   - `source_system` — source identifier (for example, `neon_postgresql`).
   - `batch_id` — unique identifier for the ingestion batch.
6. Writes to managed Delta tables in the Databricks `bronze` schema.
7. Uses Delta `MERGE` and source primary keys to insert new records and update existing records.
8. Preserves inactive records using the source `is_active` field.

### Watermark management

The `control.ingestion_watermarks` table tracks ingestion progress separately for each source table. The control data includes the last successful watermark, batch ID, execution status, execution timestamp, and processed record count.

The watermark is advanced only after the corresponding Bronze write or merge succeeds. This prevents a failed write from being treated as a completed ingestion.

### Validation

The initial Bronze load was checked against Neon for:

- Source-to-Bronze record counts.
- Primary-key uniqueness and duplicate records.
- Null primary keys.
- Null `updated_timestamp` values.
- Preservation of inactive records.
- Completeness of ingestion metadata.
- Watermark control-table entries and execution status.
- Batch ID distribution.

Initial source volume: **42,796 records across six tables**.

## Incremental ingestion classification

This implementation is **timestamp-based incremental ingestion (CDC-style)**. It is not transaction-log-based CDC.

Because extraction is based on `updated_timestamp`, hard deletes in the source are not automatically detected. A production implementation would need an explicit deletion strategy, such as soft-delete flags, tombstones, periodic reconciliation, or a transaction-log CDC solution.

## Proposed metadata-driven orchestration

The proposed client metadata includes:

| Column | Purpose | Example |
|---|---|---|
| `Client_Name` | Source/client identifier | Walmart |
| `Region` | Client region | Europe |
| `Time_Zone` | Client's IANA time zone | `Europe/London` |
| `Execution_Frequency` | Configured run interval | 4 hours |
| `Status` | Whether the client is enabled | Active |

Proposed execution flow:

1. Run one scheduler on an hourly UTC cadence.
2. Retrieve active client metadata.
3. Convert the current UTC time to each client's configured time zone.
4. Determine whether the configured execution frequency is due.
5. Filter eligible clients.
6. Execute ingestion for each eligible client using a `ForEach`-style parallel or controlled loop.

Use IANA time-zone identifiers and time-zone-aware date handling so daylight-saving transitions are handled correctly. For monitoring, the proposal includes Azure Monitor and Log Analytics; Logic Apps can be used for detailed failure notifications if the project adopts that Azure monitoring path.

## Roadmap

- [x] Create Neon PostgreSQL project and `walmart_db`.
- [x] Create the `raw` schema and six source tables.
- [x] Load the six CSV files using PostgreSQL `COPY`.
- [x] Create a Neon fork for isolated development.
- [x] Connect Databricks to Neon through JDBC.
- [x] Implement initial and timestamp-based incremental Bronze ingestion.
- [x] Add ingestion metadata and per-table watermark tracking.
- [x] Validate the initial Bronze load.
- [ ] Test incremental behavior with controlled source inserts and updates.
- [ ] Build Silver transformations and data-quality rules.
- [ ] Build Gold business-ready datasets.
- [ ] Add Airflow orchestration, retries, and dependency management.
- [ ] Implement the metadata-driven multi-client scheduling design.
- [ ] Transfer Gold datasets to Microsoft Fabric.

## Repository structure

A suggested repository layout:

```text
walmart-data-engineering/
├── data/
│   └── README.md                 # Dataset placement and handling notes
├── sql/
│   └── walmart_schema.sql        # Source schema and table definitions
├── notebooks/
│   └── bronze_ingestion.py       # Exported Databricks notebook source
├── orchestration/
│   └── dags/                     # Future Airflow DAGs
├── docs/
│   └── architecture/             # Optional source diagram files
├── walmart-data-engineering-architecture.png
├── .gitignore
└── README.md
```

Adjust the paths to match the actual repository. Do not commit private or licensed datasets unless you have permission to redistribute them.

## Reproducibility and security notes

- Use environment variables or a secret manager for credentials.
- Use Databricks secret scopes for database usernames and passwords.
- Prefer the Neon fork for development and testing.
- Keep the primary database protected from experimental writes.
- Confirm catalog, schema, and table permissions before writing managed Delta tables.
- Record batch IDs and ingestion outcomes to support troubleshooting and reruns.

## Author

**Rafiul Islam**  
Aspiring Data Engineer | Data Platform Engineering

This project is being developed as a practical learning project focused on reliable ingestion, incremental processing, lakehouse fundamentals, and data quality.
