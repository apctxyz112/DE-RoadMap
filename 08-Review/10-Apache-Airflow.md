# 10 · Apache Airflow

**Ưu tiên 9.5/10** · Viết DAG có phụ thuộc, truyền kết quả nhỏ qua XCom và kiểm tra một lần chạy theo ngày.

## Từ DAG tới một lần chạy

DAG mô tả các bước và thứ tự phụ thuộc. DAG Run là một lần thực thi. Task là định nghĩa công việc, Task Instance là công việc gắn với một lần chạy cụ thể. Khi một DAG chạy ba ngày, cùng một task có thể thành công hai ngày và lỗi một ngày.

| Thành phần | Vai trò |
|---|---|
| Scheduler | Xác định lần chạy và task đủ điều kiện, gửi việc qua executor. |
| Executor và worker | Quyết định cách và nơi chạy task. LocalExecutor chạy các tiến trình cục bộ, CeleryExecutor phân phối qua hàng đợi. |
| Metadata DB | Giữ trạng thái chạy, lịch sử và XCom mặc định. Lưu dữ liệu nghiệp vụ ở kho riêng. |
| Web UI | Grid xem trạng thái theo lần chạy, Graph xem phụ thuộc, Logs xem từng lần thử. Tags giúp tìm và lọc DAG. |
| Operator, sensor, TaskFlow | Operator đóng gói thao tác, sensor chờ điều kiện, `@task` biến hàm Python thành tác vụ có thể liên kết. |

File DAG được phân tích nhiều lần. Đặt truy vấn, đọc tệp lớn và gọi API trong task. Lúc định nghĩa DAG, `extract()` trả tham chiếu kết quả tương lai. Truyền tham chiếu cho task sau tạo phụ thuộc dữ liệu. Nếu chỉ cần thứ tự, dùng `a >> b`.

## Thực hành · Kiểm tra đơn theo ngày

Dùng Docker trên Bash trong thư mục trống. Bài cố định **Airflow 2.10.5** để thống nhất import và CLI. Lưu thành `review_orders.py`.

```python
from datetime import timedelta
import pendulum
from airflow.decorators import dag, task
from airflow.operators.python import get_current_context

@dag(
    dag_id="review_orders",
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    schedule="@daily",
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": timedelta(seconds=5)},
    tags=["review", "sales"],
)
def orders():
    @task
    def extract():
        day = get_current_context()["data_interval_start"].to_date_string()
        return {"day": day, "amounts": [100, 80, 0]}

    @task
    def validate(batch):
        if any(x < 0 for x in batch["amounts"]):
            raise ValueError("Có số tiền âm")
        return {"day": batch["day"], "total": sum(batch["amounts"])}

    @task
    def report(summary):
        print("REVIEW", summary["day"], summary["total"])

    report(validate(extract()))

review = orders()
```

```bash
docker run --rm --entrypoint bash \
  -e AIRFLOW__CORE__LOAD_EXAMPLES=False \
  -v "$PWD/review_orders.py:/opt/airflow/dags/review_orders.py:ro" \
  apache/airflow:2.10.5-python3.11 \
  -c 'airflow db migrate && airflow dags list-import-errors && airflow dags test review_orders 2026-01-01'
```

Tìm **REVIEW 2026-01-01 180** trong log task report. Đây là chạy thử trong container tạm. Lệnh không mở giao diện hay duy trì scheduler. XCom ở đây chỉ chứa vài số. Với tệp lớn, ghi vào kho dùng chung rồi trả đường dẫn, số dòng và mã lô.

## Lịch chạy và điều tra lỗi

- Với lịch ngày UTC, khoảng đầu là `[01/01 00:00, 02/01 00:00)`. Scheduler thông thường tạo lần chạy theo lịch sau khi khoảng kết thúc, tức từ 07 giờ sáng 02/01 tại Việt Nam. Ngày logic giúp tái lập dữ liệu.
- `catchup=False` tránh tự tạo hàng loạt lần chạy cũ khi bật DAG. `max_active_runs=1` giới hạn lần chạy DAG đồng thời. `retries=1` cho phép thử lại một lần sau lần đầu thất bại.
- Thay 80 thành -80 và chạy lại. Lần thử phải báo lỗi tại validate, report không được xuất tổng. Sửa dữ liệu rồi chạy lại. Khi chạy bằng scheduler, xem từng lần thử trong Logs.
- Nếu DAG biến mất, kiểm tra đường dẫn gắn vào container và lỗi import. Nếu task queued lâu, xem executor, tài nguyên và pool. Nếu đã chạy mà kết quả trùng, kiểm tra thao tác ghi theo khóa hoặc phân vùng ngày.

**Tự làm.** Thêm task đếm số đơn dùng chung kết quả extract. Gán `batch = extract()` một lần rồi truyền cho cả count và validate. Graph cần hai nhánh sau extract, không có quan hệ bắt buộc giữa count và validate.

[CLI Airflow 2.10.5](https://airflow.apache.org/docs/apache-airflow/2.10.5/cli-and-env-variables-ref.html) · [DAG Runs](https://airflow.apache.org/docs/apache-airflow/2.10.5/core-concepts/dag-run.html)

---

[← Docker](./09-Docker.md) · [Danh sách 20 bài](./) · [dbt →](./11-dbt.md)
