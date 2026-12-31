from airflow.sdk import dag, task
from pendulum import datetime
from airflow.timetables.events import eventa


special_date = [
    datetime(year=2026, month=12, day=25, tz="UTC"),
    datetime(year=2026, month=12, day=31, tz="UTC")
    
]