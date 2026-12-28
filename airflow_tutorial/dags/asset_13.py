from airflow.sdk import dag, task, asset
from pendulum import datetime
import os


@asset(
    schedule="@daily",
    uri="/otp/airflow_tutorial/dags/asset_data.txt",
    name="fetch_asset_data",
)
def fetch_asset_data(self):
    os.makedirs(os.path.dirname(self.uri), exist_ok=True)
    with open(self.uri, "w") as f:
        f.write("This is a sample asset data file.\n")
        f.write("You can add more content here as needed.\n")

    print(f"Asset data written to {self.uri}")
