from airflow.sdk import dag, task, asset
from pendulum import datetime
import os
from asset_13 import fetch_asset_data


@asset(
    schedule=fetch_asset_data,
    uri="/otp/airflow_tutorial/dags/asset_process.txt",
    name="process_data",
)
def process_data(self):
    os.makedirs(os.path.dirname(self.uri), exist_ok=True)
    with open(self.uri, "w") as f:
        f.write("This is a sample asset process file.\n")
        f.write("You can add more content here as needed.\n")

    print(f"Asset process written to {self.uri}")
