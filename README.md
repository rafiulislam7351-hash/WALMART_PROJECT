# Walmart Data Engineering Platform

An end-to-end data engineering project built around **Neon PostgreSQL,
Databricks, dbt, Apache Airflow, Docker, and Azure DevOps**. The
platform ingests Walmart transactional data from PostgreSQL into a
Databricks lakehouse, applies incremental processing and data-quality
checks, transforms the data into a business-ready star schema with dbt,
and orchestrates the workflow with Airflow.

> **Project status:** Completed\
> **Initial dataset:** 42,796 records across 6 source tables

------------------------------------------------------------------------

## Table of Contents

-   [Project Overview](#project-overview)
-   [Architecture](#architecture)
-   [Technology Stack](#technology-stack)
-   [Source Data](#source-data)
-   [Data Ingestion: Neon PostgreSQL to
    Bronze](#data-ingestion-neon-postgresql-to-bronze)
-   [Transformation: Silver and Gold](#transformation-silver-and-gold)
-   [Orchestration with Airflow](#orchestration-with-airflow)
-   [Docker and CI/CD](#docker-and-cicd)
-   [Data Validation](#data-validation)
-   [Project Structure](#project-structure)
-   [Implementation Notes](#implementation-notes)
-   [Acknowledgements](#acknowledgements)

------------------------------------------------------------------------

## Project Overview

The project uses a layered lakehouse approach:

1.  **Source:** Walmart CSV files are loaded into tables in the `raw`
    schema of Neon PostgreSQL.
2.  **Database isolation:** A Neon fork is used as the working copy so
    development and ingestion work can be isolated from the primary
    database.
3.  **Bronze:** Databricks connects to PostgreSQL through JDBC and
    incrementally ingests the six source tables into managed Delta
    tables.
4.  **Control:** A control table stores per-table watermarks and
    ingestion execution metadata.
5.  **Silver:** dbt technical models apply the required transformations,
    followed by a business-oriented One Big Table (OBT).
6.  **Gold:** dbt models produce the fact model and the final
    star-schema layer.
7.  **Orchestration:** Airflow runs in Docker and coordinates the
    Databricks ingestion job and dbt commands.
8.  **CI/CD:** Azure DevOps is used to connect the development workflow
    to deployment.

## Architecture

### 1. End-to-end platform architecture

``` mermaid
flowchart TB
    subgraph SOURCE["1. SOURCE SYSTEM"]
        CSV["Walmart CSV Dataset<br/>6 CSV files"]
        NEON["Neon PostgreSQL<br/>Walmart project"]
        RAW["raw schema<br/>6 source tables<br/>42,796 initial records"]
        FORK["Neon fork database<br/>Isolated working copy"]

        CSV --> NEON
        NEON --> RAW
        RAW --> FORK
    end

    subgraph PLATFORM["2. DATABRICKS LAKEHOUSE"]
        JDBC["JDBC connection<br/>Credentials in Databricks secret scope"]
        INGEST["Databricks ingestion job"]
        BRONZE["Bronze schema<br/>Managed Delta tables"]
        CONTROL["Control schema<br/>Ingestion watermarks"]
        VALIDATE["Source-to-Bronze validation"]

        FORK --> JDBC --> INGEST
        INGEST --> BRONZE
        INGEST --> CONTROL
        BRONZE --> VALIDATE
    end

    subgraph TRANSFORM["3. DBT TRANSFORMATION"]
        TECH["Silver technical models"]
        OBT["Silver business model<br/>One Big Table"]
        EPHEMERAL["Gold ephemeral models<br/>Customers, products, stores,<br/>employees and orders"]
        FACT["Gold fact model<br/>fact_orders"]
        STAR["Gold star schema"]

        BRONZE --> TECH --> OBT
        OBT --> EPHEMERAL --> FACT --> STAR
    end

    subgraph ORCHESTRATE["4. ORCHESTRATION"]
        DOCKER["Docker container<br/>Airflow and dbt project"]
        AIRFLOW["Apache Airflow DAG"]
        SDK["Databricks SDK<br/>Trigger ingestion job"]
        BASH["Bash execution<br/>dbt commands"]

        DOCKER --> AIRFLOW
        AIRFLOW --> SDK
        AIRFLOW --> BASH
        SDK -. triggers .-> INGEST
        BASH -. runs .-> TECH
    end

    subgraph CICD["5. CI/CD"]
        DEVOPS["Azure DevOps"]
        PIPELINE["CI/CD pipeline"]
        DEPLOY["Deployment workflow"]

        DEVOPS --> PIPELINE --> DEPLOY
        DEPLOY -.-> DOCKER
    end

    STAR --> OUTPUT["Business-ready data<br/>Databricks Walmart catalog"]
```

### 2. Data transformation architecture

``` mermaid
flowchart TB
    SOURCE["Neon PostgreSQL<br/>raw schema"]
    JDBC["Databricks JDBC ingestion"]
    BRONZE["Bronze Delta tables"]
    TECH["Silver technical dbt models"]
    OBT["Silver business OBT"]

    subgraph GOLD["Gold layer"]
        C["eph_customers"]
        P["eph_products"]
        S["eph_stores"]
        E["eph_employees"]
        O["eph_orders"]
        F["fact_orders"]
    end

    STAR["Final star schema<br/>Databricks Walmart catalog"]

    SOURCE --> JDBC --> BRONZE --> TECH --> OBT
    OBT --> C
    OBT --> P
    OBT --> S
    OBT --> E
    OBT --> O

    C --> F
    P --> F
    S --> F
    E --> F
    O --> F
    F --> STAR
```

### 3. Orchestration architecture

``` mermaid
flowchart TB
    DEVOPS["Azure DevOps<br/>CI/CD"]
    DOCKER["Docker container"]
    AIRFLOW["Apache Airflow"]
    SCHEDULE["Daily scheduled DAG"]

    SDK["Python task<br/>Databricks SDK"]
    JOB["Trigger Databricks ingestion job"]

    BASH["Bash task"]
    FRESHNESS["dbt source freshness"]
    BUILD["dbt build"]

    RESULT["Updated Databricks lakehouse tables"]

    DEVOPS --> DOCKER --> AIRFLOW --> SCHEDULE
    SCHEDULE --> SDK --> JOB
    SCHEDULE --> BASH --> FRESHNESS --> BUILD
    JOB --> RESULT
    BUILD --> RESULT
```

------------------------------------------------------------------------

## Technology Stack

  -----------------------------------------------------------------------
  Area                    Technology              Purpose
  ----------------------- ----------------------- -----------------------
  Source database         Neon PostgreSQL         Stores the Walmart
                                                  source data

  Database isolation      Neon fork               Provides an isolated
                                                  working database

  Connectivity            JDBC                    Connects Databricks to
                                                  PostgreSQL

  Data platform           Databricks              Lakehouse and Spark
                                                  processing

  Storage format          Delta Lake              Reliable Bronze data
                                                  storage

  Transformation          dbt-databricks          SQL-based
                                                  transformations in
                                                  Databricks

  Templating              Jinja                   Dynamic model
                                                  configuration and joins

  Orchestration           Apache Airflow          Coordinates ingestion
                                                  and transformation

  Containerization        Docker / Docker Compose Runs the Airflow
                                                  environment

  CI/CD                   Azure DevOps            Supports the deployment
                                                  workflow

  Programming             Python and SQL          Ingestion,
                                                  orchestration and
                                                  transformation
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## Source Data

The initial dataset contains six CSV files, loaded into six matching
tables in the Neon PostgreSQL `raw` schema.

  Source table      Initial rows
  --------------- --------------
  `customers`              2,000
  `stores`                    25
  `products`                 500
  `employees`                250
  `orders`                10,000
  `order_items`           30,021
  **Total**           **42,796**

The CSV files were loaded using PostgreSQL `COPY`. The import was
performed in a transaction, and the resulting table counts were checked.

### Database isolation

A Neon fork was created from the primary `walmart_db` database. The fork
was used as the working source for the data pipeline to reduce the risk
of development or ingestion operations changing the primary database.

------------------------------------------------------------------------

## Data Ingestion: Neon PostgreSQL to Bronze

Databricks connects to the Neon PostgreSQL working database through
JDBC.

### Connection and credentials

-   Retrieved the Neon PostgreSQL connection string using the Neon CLI.
-   Stored the database username and password in a Databricks secret
    scope.
-   Used the secret values from a Databricks notebook to configure the
    JDBC connection.
-   Read the six tables from the PostgreSQL `raw` schema.

### Bronze ingestion design

The Bronze ingestion process includes:

-   An initial full load when no previous watermark exists.
-   Timestamp-based incremental ingestion using `updated_timestamp`.
-   A five-minute lookback window to help capture late-arriving updates.
-   Three ingestion metadata columns:
    -   `ingestion_timestamp`: when the record was ingested.
    -   `source_system`: identifies the source database.
    -   `batch_id`: identifies the ingestion batch.
-   Managed Delta tables in the Databricks `bronze` schema.
-   Delta `MERGE` operations using source primary keys to insert new
    records and update existing records.
-   Preservation of inactive records through the `is_active` field.

### Watermark management

A control table, `control.ingestion_watermarks`, tracks ingestion
progress separately for each source table.

The metadata includes:

-   Source table and last successful watermark.
-   Batch ID.
-   Execution status and timestamp.
-   Processed record count.

The watermark is advanced only after the corresponding Bronze write or
merge succeeds.

### Ingestion flow

``` mermaid
flowchart LR
    A["Neon PostgreSQL<br/>raw tables"] --> B["JDBC read"]
    B --> C["Incremental filter<br/>updated_timestamp"]
    C --> D["Five-minute lookback"]
    D --> E["Add ingestion metadata"]
    E --> F["Delta MERGE"]
    F --> G["Bronze Delta tables"]
    F --> H["Update control watermark"]
```

------------------------------------------------------------------------

## Transformation: Silver and Gold

The Silver and Gold transformations are implemented with **dbt using the
`dbt-databricks` adapter**.

The dbt project is configured with the Databricks connection details,
including the host, HTTP path and access token. A custom schema
configuration macro is used to control model schema placement.

### dbt model organization

The models are organized by purpose:

``` text
models/
├── src/
│   └── sources.yml
│
├── silver_technical/
│   ├── customer_technical.sql
│   ├── orders_technical.sql
│   ├── ...
│   └── properties.yml
│
├── silver_business/
│   └── silver_obt.sql
│
└── gold/
    ├── ephemeral/
    │   ├── eph_customers.sql
    │   ├── eph_stores.sql
    │   ├── eph_orders.sql
    │   ├── eph_products.sql
    │   └── eph_employees.sql
    │
    └── fact/
        └── fact_orders.sql

macros/
└── custom_schema.sql

tests/
└── ...
```

### Silver layer

**Silver technical models**

-   Transform and standardize the Bronze source data.
-   Separate technical transformations by source entity.
-   Use dbt generic data tests through the model properties YAML file.
-   Include primary-key quality checks, including not-null validation.

**Silver business model**

-   Builds a business-oriented One Big Table (OBT).
-   Uses Jinja-based configuration and dynamic joins.
-   Provides a consolidated model for downstream Gold transformations.

### Gold layer

-   Uses ephemeral dbt models for customers, stores, orders, products
    and employees.
-   Builds the `fact_orders` model.
-   Uses the transformed entities to produce the final star schema.
-   Verifies the resulting models in the Databricks Walmart catalog.

------------------------------------------------------------------------

## Orchestration with Airflow

Apache Airflow orchestrates the data pipeline through a DAG. Airflow and
the dbt project are included in the Docker-based execution environment.

The DAG coordinates two main activities:

1.  **Databricks ingestion job**
    -   Uses Python code and the Databricks SDK.
    -   Calls the Databricks API to trigger the ingestion job.
2.  **dbt execution**
    -   Uses Airflow Bash execution to run dbt commands from the project
        directory.
    -   Runs source freshness checks and the dbt build.

Example commands used in the workflow:

``` bash
cd /opt/airflow/walmart
dbt source freshness
dbt build
```

The DAG was synchronized with Airflow and manually triggered to verify
that the tasks completed successfully. It was then configured for a
daily schedule.

------------------------------------------------------------------------

## Docker and CI/CD

### Docker

Docker Compose is used to build and start the Airflow environment.

``` bash
docker compose up -d
```

Airflow is then accessed through the local web interface exposed by the
Docker Compose configuration.

The container environment includes the Airflow setup and the mounted dbt
project, allowing Airflow to execute the dbt commands.

### Azure DevOps

Azure DevOps was used to connect the Docker-based development
environment to the CI/CD workflow for code deployment.

------------------------------------------------------------------------

## Data Validation

The Bronze ingestion process was validated against the Neon PostgreSQL
source.

Validation checks included:

-   Source-to-Bronze record counts.
-   Primary-key uniqueness.
-   Duplicate-record checks.
-   Null primary-key checks.
-   Null `updated_timestamp` checks.
-   Inactive-record preservation.
-   Ingestion metadata completeness.
-   Watermark entries and execution status.
-   Batch ID distribution.

The initial source dataset contained **42,796 records across six
tables**.

### CDC classification

The project uses timestamp-based incremental ingestion, which is
**CDC-style processing**, not transaction-log-based CDC.

Hard deletes are not automatically captured by this approach.

------------------------------------------------------------------------

## Project Structure

A simplified representation of the project organization:

``` text
WALMART_PROJECT/
│
├── dags/
│   └── walmart_pipeline_dag.py
│
├── models/
│   ├── src/
│   │   └── sources.yml
│   ├── silver_technical/
│   ├── silver_business/
│   └── gold/
│       ├── ephemeral/
│       └── fact/
│
├── macros/
│   └── custom_schema.sql
│
├── tests/
│
├── walmart_dataset/
│   └── data/
│       ├── customers.csv
│       ├── stores.csv
│       ├── products.csv
│       ├── employees.csv
│       ├── orders.csv
│       └── order_items.csv
│
├── docker-compose.yml
├── dbt_project.yml
└── README.md
```

> This is a documentation-level overview. Actual filenames and
> directories may differ in the completed repository.

------------------------------------------------------------------------

## Implementation Notes

-   The initial Neon database was named `walmart_db`.
-   The six CSV files were loaded into the PostgreSQL `raw` schema.
-   A Neon fork was used as the isolated working database.
-   Databricks accessed PostgreSQL through JDBC.
-   Bronze ingestion used timestamp-based incremental processing and
    Delta `MERGE`.
-   Watermarks were tracked per source table.
-   dbt handled Silver and Gold transformations.
-   Airflow coordinated the Databricks job and dbt execution.
-   Docker provided the Airflow execution environment.
-   Azure DevOps supported the CI/CD workflow.

### Important distinction

The proposed metadata-driven multi-client scheduling design (client,
region, time zone, execution frequency and status) was a design
proposal. The implemented orchestration described here is the Airflow
DAG with a daily schedule. The metadata-driven multi-client scheduling
capability should not be considered implemented unless it is added and
tested separately.

------------------------------------------------------------------------

## Acknowledgements

Special thanks to **Ansh Lamba** for the Walmart project tutorial that
provided a learning reference during this implementation.

This project involved hands-on work across database setup, data
ingestion, incremental processing, data modeling, orchestration,
containerization and deployment. It was an exciting opportunity to work
through practical data engineering challenges and build an end-to-end
pipeline.

------------------------------------------------------------------------

**Built as a Data Engineering portfolio project.**
