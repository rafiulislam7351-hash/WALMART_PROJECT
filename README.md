Fist of create a neon postgre database in neon then initialize it using vsCode CLi
when you do this make sure to give the project a name
The project name may already have a DB-> neonDB there 7 if you wan t you may create a new database there such as walmartDB like my self
run this command to make sure to connect to the neonDB before okay:
$env:DATABASE_URL = (Get-Content .env | Where-Object { $_ -match '^DATABASE_URL_UNPOOLED=' } | Select-Object -First 1).Split('=',2)[1].Trim('"').Trim("'")

psql "$env:DATABASE_URL"

after this create a DB that you want & switch to that data base
Run this commands for this:
1. CREATE DATABASE walmart_db;
2. \c walmart_db

verify the connection using this:
1. SELECT current_database();

Now that the setup is done for the database so lets go to the copilot Chat to play with this and start our project:

1. Prompt:
-- i want you to access my neon postgreSQL and log into my walmart_db and do the following actions:

First create a RAW schema
Then inside my RAW schema create tables using my @walmart_schema.sql script

output: as it asked me to allow many permission and i checked every single permission i got  and allowed them after that the six tables were created successfully

prompt 2:perfect you have created the six tables so good job;
Now do the following tasks:
- There are 6 csv files in this location walmart_dataset/data  folder
- Now map this csv files with the tables created before
- insert all the data inside the csv file into the tables inside the raw schema using '/copy' methos maybe

output: 
Loaded the six CSVs into their matching tables in raw using PostgreSQL COPY. The import completed in one transaction, and database row counts verified:

Table	Rows
customers	2,000
stores	25
products	500
employees	250
orders	10,000
order_items	30,021
Total	42,79

## extra Details: The game.py was created because i was bored at that time and was confused on how to proced further in my project so don't mind it

- Next we created a fork database from walmart_db so that anyone workking on this can only access this forked database which is also a kind of cloned database
- we donot want any modification to be done at our primary database

- next we logged in to Databricks for it's Spark capabilities, unity catalog, it's inclusiveness, SDP and lakehouse capabilities and many more

- got the neon_postgre_db connection string using : neonctl connection-string --database-name walmart_db

- used databricks CLi to create the secret scope for username & password
- Then used a Notebook to create script for connecting with the neonDB
- used jdbc format in The notebook.....for reference take a look at the secret notebook:https://dbc-9d228c3b-a78d.cloud.databricks.com/editor/notebooks/3728464351912337?o=7474649165283064

- proposed matadata driven load:
## Proposed Metadata Structure

| Column Name | Description | Example |
|---|---|---|
| Client_Name | Identifies the client or source entity being processed. | Walmart |
| Region | Specifies the client's geographical region. | Europe |
| Time_Zone | Client's local time zone, used for scheduling. | Europe/London |
| Execution_Frequency | Defines how often the client's pipeline should execute. | 4 hours |
| Status | Indicates whether the client is active for pipeline execution. | Active |

### Proposed Execution Logic

1. A single pipeline schedule runs hourly in UTC.
2. Retrieve all client metadata.
3. Convert the current UTC time into each client's local time zone.
4. Check whether the client's configured execution frequency is due.
5. Filter eligible clients based on their execution schedule and status.
6. Use a `ForEach` activity to execute ingestion for each eligible client.

### Scheduling Considerations

- Use UTC as the central scheduling reference.
- Account for Daylight Saving Time (DST) through time-zone conversion.
- Keep execution frequency configurable through metadata.
- Use Azure Monitor and Log Analytics for monitoring.
- Use Logic Apps for detailed failure notifications.

# Walmart Data Engineering – Bronze Ingestion & Validation

## 1. Data Source
- Used Neon PostgreSQL as the source database.
- Connected Databricks to Neon using JDBC.
- Extracted six tables from the `raw` schema:
  customers, employees, order_items, orders, products, stores.

## 2. Bronze Ingestion
- Implemented timestamp-based incremental ingestion using `updated_timestamp`.
- Performed an initial full load because no previous watermarks existed.
- Added a 5-minute lookback window to capture late-arriving updates.
- Added three ingestion metadata columns:
  - `ingestion_timestamp`: ingestion time.
  - `source_system`: source database identifier.
  - `batch_id`: unique ingestion batch identifier.
- Stored data as managed Delta tables in the `bronze` schema.
- Used Delta `MERGE` to insert new records and update existing records based on primary keys.
- Preserved inactive records using `is_active`.

## 3. Watermark Management
- Created `control.ingestion_watermarks` to track ingestion progress.
- Maintained a separate watermark for each source table.
- Stored the last successful watermark, batch ID, execution status, timestamp, and processed record count.
- Advanced the watermark only after a successful Bronze write or merge.

## 4. Data Validation
Validated all six Bronze tables against Neon PostgreSQL by checking:
- Source-to-Bronze record counts.
- Primary key uniqueness and duplicate records.
- Null primary keys.
- Null `updated_timestamp` values.
- Inactive record preservation.
- Ingestion metadata completeness.
- Watermark control-table entries and execution status.
- Batch ID distribution.

## 5. Architecture

Neon PostgreSQL → JDBC → Databricks Bronze Delta → Control Table

**Initial dataset:** 42,796 records across six tables.

**CDC classification:** Timestamp-based incremental ingestion (CDC-style), not transaction-log-based CDC. Hard deletes are not automatically captured.

## 6. Next Steps
- Validate incremental inserts and updates with a second execution.
- Build Silver transformations and data quality rules.
- Implement Gold business-ready tables.
- Introduce Airflow for orchestration.
- Transfer Gold datasets to Microsoft Fabric.