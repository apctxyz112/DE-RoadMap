from airflow.sdk import dag, task
from more_itertools import first


@dag(
    dag_id="first_dag",
)
def first_dag():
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


first_dag()
