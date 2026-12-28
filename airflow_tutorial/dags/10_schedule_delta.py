from datetime import timedelta
from airflow.sdk import dag, task
from more_itertools import first
from pendulum import datetime, duration
from airflow.timetables.trigger import DeltaTriggerTimetable


@dag(
    dag_id="delta_schedule_dag",
    start_date=datetime(year=2026, month=12, day=15, tz="UTC"),
    end_date=datetime(year=2026, month=12, day=31, tz="UTC"),
    schedule=DeltaTriggerTimetable(duration(days=1)),
    catchup=True,
)
def delta_schedule_dag():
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


delta_schedule_dag()
