from airflow.sdk import dag, task
from more_itertools import first
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator


@dag(
    dag_id="xcoms_dag_auto",
)
def xcoms_dag_auto():
    @task.python
    def first_task():
        print("Extracting data... this is the first task!")
        fetched_data = {"data": [1, 2, 3, 4, 5]}
        return fetched_data

    @task.python
    def second_task(data: dict):
        fetched_data = data["data"]
        transformed_data = [x * 2 for x in fetched_data]
        transformed_data_dicts = {"trans_data": transformed_data}
        return transformed_data_dicts

    @task.python
    def third_task(data: dict):
        load_data = data["trans_data"]
        return f"Loaded data: {load_data}"

    first = first_task()
    second = second_task(first)
    third = third_task(second)

    first >> second >> third


xcoms_dag_auto()
