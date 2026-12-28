from airflow.sdk import dag, task


@dag(
    dag_id="branch_dags",
    schedule=None,
    catchup=False,
)
def branch_dags():
    @task.python
    def extract_task(**kwargs):
        ti = kwargs["ti"]
        extracted_data_dicts = {
            "api_extracted_data": [1, 2, 3, 4, 5],
            "db_extracted_data": [6, 7, 8, 9, 10],
            "s3_extracted_data": [11, 12, 13, 14, 15],
            "weekend_flag": False,
        }
        ti.xcom_push(key="extracted_data_dicts", value=extracted_data_dicts)
        print("Extracting data....")

    @task.python
    def transform_task_api(**kwargs):
        ti = kwargs["ti"]
        api_extracted_data = ti.xcom_pull(
            task_ids="extract_task", key="extracted_data_dicts"
        )["api_extracted_data"]
        transformed_api_data = [x * 2 for x in api_extracted_data]
        ti.xcom_push(key="transformed_api_data", value=transformed_api_data)
        print("Transforming API data....")

    @task.python
    def transform_task_db(**kwargs):
        ti = kwargs["ti"]
        db_extracted_data = ti.xcom_pull(
            task_ids="extract_task", key="extracted_data_dicts"
        )["db_extracted_data"]
        transformed_db_data = [x * 3 for x in db_extracted_data]
        ti.xcom_push(key="transformed_db_data", value=transformed_db_data)
        print("Transforming DB data....")

    @task.python
    def transform_task_s3(**kwargs):
        ti = kwargs["ti"]
        s3_extracted_data = ti.xcom_pull(
            task_ids="extract_task", key="extracted_data_dicts"
        )["s3_extracted_data"]
        transformed_s3_data = [x * 4 for x in s3_extracted_data]
        ti.xcom_push(key="transformed_s3_data", value=transformed_s3_data)
        print("Transforming S3 data....")

    # creating the decider node
    @task.branch
    def decide_load_task(**kwargs):
        ti = kwargs["ti"]
        weekend_flag = ti.xcom_pull(
            task_ids="extract_task", key="extracted_data_dicts"
        )["weekend_flag"]
        if weekend_flag:
            return "no_load_task"
        else:
            return "load_task"

    @task.python
    def load_task(**kwargs):
        ti = kwargs["ti"]
        transformed_api_data = ti.xcom_pull(
            task_ids="transform_task_api", key="transformed_api_data"
        )
        transformed_db_data = ti.xcom_pull(
            task_ids="transform_task_db", key="transformed_db_data"
        )
        transformed_s3_data = ti.xcom_pull(
            task_ids="transform_task_s3", key="transformed_s3_data"
        )
        print(
            f"Loading data: {transformed_api_data}, "
            f"{transformed_db_data}, {transformed_s3_data}"
        )

    @task.bash
    def no_load_task():
        print("No data to load today. It's the weekend!")
        return "echo 'No data to load today. It's the weekend!'"

    extracted = extract_task()
    transformed_api = transform_task_api()
    transformed_db = transform_task_db()
    transformed_s3 = transform_task_s3()
    loaded = load_task()
    no_load = no_load_task()

    (
        extracted
        >> [transformed_api, transformed_db, transformed_s3]
        >> decide_load_task()
        >> [loaded, no_load]
    )


branch_dags()
