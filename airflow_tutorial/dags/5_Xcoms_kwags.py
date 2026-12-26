from airflow.sdk import dag, task
from more_itertools import first
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator


@dag(
    dag_id="xcoms_kwags_manual",
)
def xcoms_kwags_manual():
    @task.python
    def first_task(**kwargs):
        # extracting ti from kwargs to push xcoms manually
        ti = kwargs["ti"]
        print("Extracting data... this is the first task!")
        fetched_data = {"data": [1, 2, 3, 4, 5]}
        ti.xcom_push(key="fetched_data", value=fetched_data)

    @task.python
    def second_task(**kwargs):
        ti = kwargs["ti"]
        fetched_data = ti.xcom_pull(task_ids="first_task", key="fetched_data")["data"]
        transformed_data = [x * 2 for x in fetched_data]
        transformed_data_dicts = {"trans_data": transformed_data}
        ti.xcom_push(key="trans_data", value=transformed_data_dicts)

    @task.python
    def third_task(**kwargs):
        ti = kwargs["ti"]
        transformed_data = ti.xcom_pull(task_ids="second_task", key="trans_data")
        return f"Loaded data: {transformed_data}"

    first = first_task()
    second = second_task()
    third = third_task()

    first >> second >> third


xcoms_kwags_manual()
