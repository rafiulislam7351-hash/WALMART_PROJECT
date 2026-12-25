
- In dbt models we created 4 folders:
  - gold:
    - ephemeral:
      - eph_customers.sql
      - eph_stores.sql
      - eph_orders.sql
      - eph_products
      - eph_employees
    - fact:
      - fact_orders.sql
  silver_business:
    - silver_obt.sql--Created the cinfiguration and dynamic joins using jinja template
  silver_technical:
    - customer_technical.sql
    - oders_technical.sql
    - etc.
    - properties.yml -- here we also added the generic data tests as well
  src:
    - sources.yml -- a yml file containing the sources for our models
In test we created a sample test that tells us tthe primary key can not be null
In dbt-project.yml:
- we specified the schema and materialization
In macros we creted the dynamic custom_schema.sql