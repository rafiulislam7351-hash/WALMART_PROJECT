import time
from airflow.sdk import dag, task
from airflow.operators.bash import BashOperator
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.jobs import RunLifeCycleState, RunResultState

@dag
def orchestrate():
    
    @task
    # API calliing to my databricks job to ingest the CDC data from the source to the lakehouse
    def ingest_cdc():
        ws = WorkspaceClient(
        host="enter your host key here",
        token="your databricks token here"
        )

        job_trigger = ws.jobs.run_now(job_id="your databricks job id here")

        while True:

            job_run = ws.jobs.get_run(job_trigger.run_id)

            if job_run.state.life_cycle_state in [RunLifeCycleState.TERMINATED, RunLifeCycleState.SKIPPED, RunLifeCycleState.INTERNAL_ERROR]:
                if job_run.state.result_state == RunResultState.SUCCESS:
                    print("Job completed successfully!")
                    break 
                else:
                    raise Exception(f"Job failed with state: {job_run.state.result_state}")
                    
            time.sleep(5)  # Wait for 5 seconds before checking the job status again
        
        return "CDC Ingestion Completed"
    
    @task.bash
    def dbt_source_freshness():
        # manually setting the working directory to avoid issues with dbt commands
        return "rm -rf /opt/airflow/walmart/target && cd /opt/airflow/walmart && dbt source freshness"
    
    # silver task for dbt run command to execute the silver_technical model
    silver_technical = BashOperator(
        task_id='silver_technical',
        # cwd='cd /opt/airflow/walmart',
        bash_command='cd /opt/airflow/walmart && dbt run --select silver_technical',
    )
    # silver task for dbt test command to execute the silver_technical model tests
    silver_technical_test = BashOperator(
            task_id='silver_technical_test',
            # cwd='cd /opt/airflow/walmart',
            bash_command='cd /opt/airflow/walmart && dbt test --select silver_technical',
        )
    
    # silver task for dbt run command to execute the silver_business model
    silver_business = BashOperator(
                task_id='silver_business',
                # cwd='cd /opt/airflow/walmart',
                bash_command='cd /opt/airflow/walmart && dbt run --select silver_business',
            )
    
    # silver task for dbt test command to execute the silver_business model tests
    silver_business_test = BashOperator(
                task_id='silver_business_test',
                # cwd='cd /opt/airflow/walmart',
                bash_command='cd /opt/airflow/walmart && dbt test --select silver_business',
            )
    
    # gold task for dbt run command to execute the gold_ephimeral model
    gold_ephimeral = BashOperator(
                task_id='gold_ephimeral',
                # cwd='cd /opt/airflow/walmart',
                bash_command='cd /opt/airflow/walmart && dbt run --select gold/ephimeral',
            )
    
    # gold task for dbt snapshot command to execute the gold_fact model
    gold_snapshot = BashOperator(
                    task_id='gold_snapshot',
                    # cwd='cd /opt/airflow/walmart',
                    bash_command='cd /opt/airflow/walmart && dbt snapshot',
                )
    
    gold_fact = BashOperator(
                        task_id='gold_fact',
                        # cwd='cd /opt/airflow/walmart',
                        bash_command='cd /opt/airflow/walmart && dbt run --select gold/fact',
                    )
    # creating task variable for better control of the task dependencies
    ingest_task = ingest_cdc()
    dbt_task= dbt_source_freshness()
    
    ingest_task >> dbt_task >> silver_technical >> silver_technical_test >> silver_business >> silver_business_test >> gold_ephimeral >> gold_snapshot >> gold_fact

# orchestrate_dag is the DAG object that Airflow uses to schedule and run the tasks defined in the orchestrate function.
orchestrate_dag = orchestrate()