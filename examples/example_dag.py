"""
Example DAG demonstrating a scaffolded Airflow provider.

This DAG shows how to use the generated hook, operator, and sensor
from a scaffolded provider package. Replace the placeholder logic
with actual service interactions.

To run this example:
    1. Scaffold a provider: python scripts/scaffold_provider.py --name example_api --display-name "Example API"
    2. Configure a connection in the Airflow UI with conn_id 'example_api_default'
    3. Place this DAG in your Airflow DAGs folder
"""

from __future__ import annotations

from datetime import datetime, timedelta

from airflow.sdk.definitions.dag import DAG

# These imports assume you have installed the scaffolded provider package.
# Adjust the import paths to match your provider name.
#
# from airflow.providers.example_api.operators.example_api import ExampleApiOperator
# from airflow.providers.example_api.sensors.example_api import ExampleApiSensor

default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="example_provider_usage",
    default_args=default_args,
    description="Example DAG using a scaffolded provider",
    schedule=timedelta(days=1),
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=["example", "provider"],
) as dag:
    # Example operator task
    # run_action = ExampleApiOperator(
    #     task_id="run_action",
    #     conn_id="example_api_default",
    #     action="process",
    #     parameters={"key": "value"},
    # )

    # Example sensor task
    # wait_for_result = ExampleApiSensor(
    #     task_id="wait_for_result",
    #     conn_id="example_api_default",
    #     resource_id="my-resource",
    #     expected_status="ready",
    #     poke_interval=30,
    #     timeout=600,
    #     mode="reschedule",
    # )

    # Define task dependencies
    # run_action >> wait_for_result
    pass
