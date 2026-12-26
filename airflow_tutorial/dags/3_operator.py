from airflow.sdk import dag, task
from more_itertools import first
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator


@dag(
    dag_id="operator_dag",
)
def operator_dag():
    @task.python
    def first_task():
        print("Hello World!")

    @task.python
    def second_task():
        print("Hello World 2!")

    @task.python
    def third_task():
        print("Hello World 3!")

    @task.bash
    def bash_task_modern() -> str:
        return "echo https://airflow.apache.org/"

    bash_task_old = BashOperator(
        task_id="bash_task_old",
        bash_command="echo https://airflow.apache.org/",
    )

    first = first_task()
    second = second_task()
    run_bash_task_modern = bash_task_modern()
    run_after_old = bash_task_old

    first >> second >> run_bash_task_modern >> run_after_old


operator_dag()
