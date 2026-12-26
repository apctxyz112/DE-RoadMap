from airflow.sdk import dag, task
from more_itertools import first


@dag(
    dag_id="version_dag",
)
def version_dag():
    @task.python
    def first_task():
        print("Hello World!")

    @task.python
    def second_task():
        print("Hello World 2!")

    @task.python
    def third_task():
        print("Hello World 3!")

    @task.python
    def fourth_task():
        print("Hello dag 4! VERSION 2")

    first = first_task()
    second = second_task()
    third = third_task()
    fourth = fourth_task()

    first >> second >> third >> fourth


version_dag()
