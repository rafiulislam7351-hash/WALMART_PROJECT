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
Now that the setup is done for the database so lets go to the copilot Chat to play with this and start outproject:

1. Prompt:
-- i want you to access my neon postgreSQL and log into my walmart_db and do the following actions:

First create a RAW schema
Then inside my RAW schema create tables using my @walmart_schema.sql script

as it asked me to allow many permission and i checked every single permission i got the six tables