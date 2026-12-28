from airflow.sdk import dag, task
from more_itertools import first
from pendulum import datetime


@dag(
    dag_id="first_schedule_dag",
    start_date=datetime(year=2026, month=12, day=1, tz="UTC"),
    schedule="*/1 * * * *",
    catchup=False,
)
def first_schedule_dag():
    @task.python
    def first_task():
        print("Hello World!")

    @task.python
    def second_task():
        print("Hello World 2!")

    @task.python
    def third_task():
        print("Hello World 3!")

    first = first_task()
    second = second_task()
    third = third_task()

    first >> second >> third


first_schedule_dag()
