# 10 · Apache Airflow

**Ưu tiên 9.5/10** · Viết DAG có phụ thuộc, truyền kết quả nhỏ qua XCom và kiểm tra một lần chạy theo ngày.

Mục tiêu là nhìn một DAG và trả lời được bốn câu hỏi. Khi nào nó chạy? Nó xử lý ngày dữ liệu nào? Bước nào đợi bước nào? Khi lỗi phải chạy lại phần nào để không nhân đôi dữ liệu?

Bài dùng **Airflow 2.10.5**, Python 3.11 và Docker. Ví dụ ban đầu chạy thử bằng CLI. Các bài sau chỉ rõ đoạn nào thay trong file DAG. Mỗi lần thử có thể quay về bản gốc. Những thao tác giao diện chỉ áp dụng khi có webserver và scheduler đang chạy.

## Mục lục

- [Nền tảng và ví dụ có hướng dẫn](#nền-tảng-và-ví-dụ-có-hướng-dẫn)
- [Bài tập theo chủ đề](#bài-tập-theo-chủ-đề)
- [Dự án cuối bài](#dự-án-cuối-bài)

1. [Parse time và run time](#1-parse-time-và-run-time)
2. [Đọc đồ thị và TaskFlow](#2-đọc-đồ-thị-và-taskflow)
3. [XCom, return_value và log](#3-xcom-return_value-và-log)
4. [Lịch cron và khoảng dữ liệu](#4-lịch-cron-và-khoảng-dữ-liệu)
5. [Tham số chạy và cấu hình](#5-tham-số-chạy-và-cấu-hình)
6. [Retry, timeout và lỗi vĩnh viễn](#6-retry-timeout-và-lỗi-vĩnh-viễn)
7. [Sensor và thời gian chờ](#7-sensor-và-thời-gian-chờ)
8. [Nhánh và trigger rule](#8-nhánh-và-trigger-rule)
9. [Dynamic task mapping](#9-dynamic-task-mapping)
10. [Pools và giới hạn đồng thời](#10-pools-và-giới-hạn-đồng-thời)
11. [Catchup, backfill và chạy lại có kiểm soát](#11-catchup-backfill-và-chạy-lại-có-kiểm-soát)
12. [Chẩn đoán DAG và scheduler](#12-chẩn-đoán-dag-và-scheduler)

## Nền tảng và ví dụ có hướng dẫn

### Từ DAG tới một lần chạy

DAG mô tả các bước và thứ tự phụ thuộc. DAG Run là một lần thực thi. Task là định nghĩa công việc, Task Instance là công việc gắn với một lần chạy cụ thể. Khi một DAG chạy ba ngày, cùng một task có thể thành công hai ngày và lỗi một ngày.

| Thành phần | Vai trò |
|---|---|
| Scheduler | Xác định lần chạy và task đủ điều kiện, gửi việc qua executor. |
| Executor và worker | Quyết định cách và nơi chạy task. LocalExecutor chạy các tiến trình cục bộ, CeleryExecutor phân phối qua hàng đợi. |
| Metadata DB | Giữ trạng thái chạy, lịch sử và XCom mặc định. Lưu dữ liệu nghiệp vụ ở kho riêng. |
| Web UI | Grid xem trạng thái theo lần chạy, Graph xem phụ thuộc, Logs xem từng lần thử. Tags giúp tìm và lọc DAG. |
| Operator, sensor, TaskFlow | Operator đóng gói thao tác, sensor chờ điều kiện, `@task` biến hàm Python thành tác vụ có thể liên kết. |

File DAG được phân tích nhiều lần. Đặt truy vấn, đọc tệp lớn và gọi API trong task. Lúc định nghĩa DAG, `extract()` trả tham chiếu kết quả tương lai. Truyền tham chiếu cho task sau tạo phụ thuộc dữ liệu. Nếu chỉ cần thứ tự, dùng `a >> b`.

### Thực hành · Kiểm tra đơn theo ngày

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

### Lịch chạy và điều tra lỗi

- Với lịch ngày UTC, khoảng đầu là `[01/01 00:00, 02/01 00:00)`. Scheduler thông thường tạo lần chạy theo lịch sau khi khoảng kết thúc, tức từ 07 giờ sáng 02/01 tại Việt Nam. Ngày logic giúp tái lập dữ liệu.
- `catchup=False` tránh tự tạo hàng loạt lần chạy cũ khi bật DAG. `max_active_runs=1` giới hạn lần chạy DAG đồng thời. `retries=1` cho phép thử lại một lần sau lần đầu thất bại.
- Thay 80 thành -80 và chạy lại. Lần thử phải báo lỗi tại validate, report không được xuất tổng. Sửa dữ liệu rồi chạy lại. Khi chạy bằng scheduler, xem từng lần thử trong Logs.
- Nếu DAG biến mất, kiểm tra đường dẫn gắn vào container và lỗi import. Nếu task queued lâu, xem executor, tài nguyên và pool. Nếu đã chạy mà kết quả trùng, kiểm tra thao tác ghi theo khóa hoặc phân vùng ngày.

**Tự làm.** Thêm task đếm số đơn dùng chung kết quả extract. Gán `batch = extract()` một lần rồi truyền cho cả count và validate. Graph cần hai nhánh sau extract, không có quan hệ bắt buộc giữa count và validate.

[CLI Airflow 2.10.5](https://airflow.apache.org/docs/apache-airflow/2.10.5/cli-and-env-variables-ref.html) · [DAG Runs](https://airflow.apache.org/docs/apache-airflow/2.10.5/core-concepts/dag-run.html)

## Bài tập theo chủ đề

### 1. Parse time và run time

Khi nạp module, Python thực thi code cấp cao nhất và gọi hàm dựng DAG. Decorator @task bọc hàm thành một task. Việc gọi hàm đã bọc trong lúc dựng đồ thị tạo đối tượng liên kết. Thân xử lý chạy khi task instance thực thi.

**Bài 1 · Đơn giản**

Thêm print ở ngoài DAG và trong extract. Dự đoán dòng nào có thể lặp khi chỉ quét thư mục.

<details>
<summary>Xem cách làm và kết quả</summary>

Đặt `print("PARSE review_orders")` ngay sau import và `print("RUN extract")` trong thân extract. Dùng lại lệnh test ở trên, tìm hai chuỗi trong log.

PARSE có thể xuất hiện nhiều lần ngay cả khi chưa chạy một lô. RUN chỉ thuộc lần thực thi task. Gọi API ngay lúc import sẽ gây tải và lỗi parse khi mạng chậm.

</details>

### 2. Đọc đồ thị và TaskFlow

Một cạnh thể hiện ràng buộc phụ thuộc. Truyền XComArg từ task trước tạo cạnh và cho phép lấy dữ liệu. Dùng toán tử >> nếu chỉ cần thứ tự. Các task không liên quan có thể chạy đồng thời khi executor và tài nguyên cho phép.

**Bài 2 · Đơn giản**

Trong hàm orders thay dòng report(validate(extract())) bằng đoạn tạo thêm task đếm. Dùng chung một lần extract.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
@task
def count_rows(batch):
    print("ROWS", len(batch["amounts"]))

batch = extract()
count_rows(batch)
report(validate(batch))
```

Thụt toàn bộ khối vào trong hàm orders. Graph có 4 task. extract đi tới count_rows và validate, validate đi tới report. count_rows không bắt buộc hoàn tất trước report.

</details>

### 3. XCom, return_value và log

TaskFlow tự đưa giá trị trả về phù hợp vào XCom. print chỉ gửi log. XCom có phạm vi theo lần chạy và task. Với hệ thống phân tán, đường dẫn cục bộ của worker A có thể vô nghĩa ở worker B.

**Bài 3 · Đơn giản**

Trong bản gốc hãy dự đoán XCom của validate. Phân biệt xem giá trị qua giao diện và qua phép kiểm tra trong report.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
def check_summary(summary):
    assert summary["total"] == 180
    print(type(summary).__name__, sorted(summary.keys()))
```

Gọi check_summary(summary) trong report sau khi đặt hàm kiểm tra ở cấp module. Nhận dict có day và total. Ở UI 2.10 xem Task Instance, phần XCom hoặc Admin → XComs, lọc DAG, task và run. Tìm key return_value. Container CLI tự xóa sau chạy nên không còn UI để tra.

</details>

### 4. Lịch cron và khoảng dữ liệu

start_date là mốc bắt đầu tính lịch. Với timetable theo khoảng, scheduler thường đợi kết thúc khoảng rồi mới tạo lần chạy. Ngày logic không phải giờ bắt đầu tiến trình. Cron 0 10 * * * nghĩa là mỗi ngày lúc 10 giờ theo múi giờ DAG.

**Bài 4 · Đơn giản**

DAG UTC có cron 0 10 * * *. Lần theo lịch ở mốc 10 giờ UTC ngày 03/01 thường bao phủ khoảng nào và tương ứng giờ Việt Nam nào?

<details>
<summary>Xem cách làm và kết quả</summary>

Khoảng từ 10 giờ UTC ngày 02 đến trước 10 giờ UTC ngày 03. Biên cuối tương ứng 17 giờ Việt Nam ngày 03. Trong task in cả `data_interval_start` và `data_interval_end` để kiểm tra thay vì suy từ thời gian mở giao diện.

Nếu muốn đúng một ngày Việt Nam, dùng start_date với Asia/Ho_Chi_Minh và lịch nửa đêm địa phương, rồi đổi biên về cùng múi giờ khi truy vấn nguồn.

</details>

### 5. Tham số chạy và cấu hình

Param dùng JSON Schema để mô tả tham số có thể nhận khi trigger. Variable phù hợp cấu hình dùng chung đơn giản. Connection quản lý thông tin kết nối. Tránh đưa bí mật vào params, XCom và log.

**Bài 5 · Đơn giản**

Thêm tham số channel có hai lựa chọn rồi lấy giá trị trong task extract.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
from airflow.models.param import Param
channel_params = {"channel": Param("web", type="string", enum=["web","app"])}
```

Đặt đoạn trên trước @dag. Thêm params=channel_params vào @dag và in get_current_context()["params"]["channel"] trong extract. Mặc định web. Với CLI có thể thay phần cuối bằng `airflow dags test -c '{"channel":"app"}' review_orders 2026-01-01`. Kết quả mong đợi app.

</details>

### 6. Retry, timeout và lỗi vĩnh viễn

retries tính số lần thử thêm. retry_delay là thời gian chờ giữa hai lần. execution_timeout giới hạn thời gian cho một lần chạy task. Lỗi mạng có thể hết khi thử lại. Sai schema cố định cần sửa dữ liệu hoặc code.

**Bài 6 · Trung bình**

Đặt retry 2 lần, chờ 30 giây và giới hạn mỗi lần 3 phút. Tính tổng thời gian lý tưởng nếu lần nào cũng timeout.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
from datetime import timedelta
retry_config = dict(retries=2, retry_delay=timedelta(seconds=30),
                    execution_timeout=timedelta(minutes=3))
```

Gắn qua @task(**retry_config) ở bước gọi API. Tối đa 3 lần thực thi và 2 lần chờ, tổng 10 phút nếu không có chờ hàng đợi hoặc backoff. dags test không thay thế kiểm thử lịch retry thật của scheduler.

</details>

### 7. Sensor và thời gian chờ

Sensor đợi một điều kiện trước khi cho bước sau chạy. poke thường giữ worker slot khi ngủ. reschedule trả slot giữa các lần kiểm tra. Deferrable operator chuyển phần chờ sang triggerer nếu operator và môi trường hỗ trợ.

**Bài 7 · Trung bình**

Nguồn đến sau tối đa 2 giờ, chỉ cần kiểm tra 5 phút một lần. Chọn mode và tham số. Khi nào dừng?

<details>
<summary>Xem cách làm và kết quả</summary>

Dùng sensor phù hợp với nguồn, mode="reschedule", poke_interval=300, timeout=7200. Đặt sensor trước extract và xử lý trường hợp quá hạn theo cam kết nguồn. Khoảng chờ 2 giờ tương đương khoảng 24 chu kỳ 5 phút.

Đợi một cờ hoàn thành đáng tin cậy hoặc manifest thay vì chỉ thấy một file đầu tiên. Với kho đối tượng, cần đúng provider và connection.

</details>

### 8. Nhánh và trigger rule

Branch chọn task downstream chạy, nhánh còn lại thường bị skipped. all_success yêu cầu mọi upstream thành công nên điểm hợp nhánh dễ bị bỏ qua. none_failed_min_one_success cần ít nhất một thành công và không có thất bại.

**Bài 8 · Trung bình**

Có hai nhánh load và empty, chỉ một được chọn mỗi lần. Chọn trigger rule cho task tổng kết và giải thích khi load lỗi.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
from airflow.operators.empty import EmptyOperator
from airflow.utils.trigger_rule import TriggerRule
def join_task():
    return EmptyOperator(task_id="join",trigger_rule=TriggerRule.NONE_FAILED_MIN_ONE_SUCCESS)
```

Trong DAG, tạo join = join_task() rồi nối [load_task,empty_task] >> join. Một thành công và một skipped cho phép chạy. Một failed chặn join. Cẩn trọng nếu task lá duy nhất dùng all_done vì có thể làm trạng thái DAG che lỗi phía trước.

</details>

### 9. Dynamic task mapping

expand tạo số task theo danh sách đầu vào lúc chạy. Đây là cách xử lý danh sách tệp chỉ biết sau bước liệt kê. Mỗi phần tử có map_index riêng. Dữ liệu lớn nên truyền tên tệp và mã lô thay cho toàn bộ nội dung.

**Bài 9 · Trung bình**

Tách tổng của hai phân vùng 100 và 80, cộng kết quả trong một task cuối. Thay phần nối DAG ban đầu bằng các định nghĩa và lệnh gọi sau trong hàm orders.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
@task
def read_part(value):
    return value

@task
def combine(parts):
    print("SUM", sum(parts))

combine(read_part.expand(value=[100,80]))
```

Hai instance của read_part, một combine, tổng 180. Tránh tạo hàng triệu task cho từng bản ghi. Khi danh sách rỗng, task mapped có thể bị skipped, cần thiết kế nhánh không dữ liệu.

</details>

### 10. Pools và giới hạn đồng thời

max_active_runs giới hạn số DAG Run hoạt động. max_active_tasks giới hạn số task chạy đồng thời của DAG qua các run. Pool bảo vệ tài nguyên dùng chung như API. Executor và cấu hình parallelism có thể giới hạn thêm.

**Bài 10 · Trung bình**

Có 8 task độc lập, pool 4 slot, mỗi task chiếm 2 slot, executor đủ chỗ. Mỗi task mất 1 phút. Tính thời gian nhanh nhất.

<details>
<summary>Xem cách làm và kết quả</summary>

Pool cho phép 2 task đồng thời, cần 4 lượt, tối thiểu 4 phút chưa tính overhead. Sau khi tạo pool tên vendor_api trong Admin → Pools, dùng `@task(pool="vendor_api",pool_slots=2)` cho các bước liên quan.

Tăng worker không cải thiện khi pool đã đầy. Kiểm tra queued, scheduled, pool slots và queue của worker trước khi thay đổi tài nguyên.

</details>

### 11. Catchup, backfill và chạy lại có kiểm soát

Catchup quyết định scheduler có tự lên các khoảng cũ chưa chạy hay không. Backfill thực thi lịch sử có chủ đích. Clear task instance cho phép chạy lại task trong run đã chọn. Mark success chỉ đổi trạng thái, không thực thi code để tái tạo dữ liệu.

**Bài 11 · Trung bình**

Nếu một ngày mất tệp và chỉ thiếu bước ghi báo cáo, chọn phạm vi xử lý lại. Cần làm gì khi sửa logic tính tiền 7 ngày?

<details>
<summary>Xem cách làm và kết quả</summary>

Với một ngày, kiểm tra đầu vào còn tồn tại rồi clear task ghi và các downstream phụ thuộc đúng run. Với 7 ngày, xác định từng data interval, dựng lại từng phân vùng và tính cả ngày tương lai có chỉ số trượt chịu ảnh hưởng. Dùng `airflow dags backfill --help` trong môi trường 2.10.5 để xem tùy chọn.

Tên đích phải lấy theo data interval. Nếu dùng datetime.now cho ngày đích, các lần lịch sử có thể cùng ghi vào hôm nay. Giới hạn đồng thời khi nạp bù để không chèn ép lịch hiện tại.

</details>

### 12. Chẩn đoán DAG và scheduler

DAG không xuất hiện có thể do mount, lỗi import, dag_id trùng hoặc đối tượng DAG không được tạo. DAG có mặt nhưng chưa chạy có thể do paused, chưa tới biên, thiếu slot hay scheduler không gửi heartbeat. Phân biệt trạng thái container với sức khỏe tiến trình.

**Bài 12 · Trung bình**

Dùng CLI bên trong môi trường Airflow đã khởi tạo. Với lab Docker, đặt từng lệnh trước lệnh dags test trong chuỗi -c sau bước db migrate. Lệnh kiểm tra scheduler dành cho môi trường thật có scheduler đang chạy.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
airflow config get-value core dags_folder
airflow dags list-import-errors
airflow dags list
airflow tasks list review_orders --tree
```

Đường dẫn phải chứa review_orders.py, danh sách lỗi rỗng và cây có ba task gốc. Với Docker Compose có scheduler, xem docker compose ps, logs và healthcheck của đúng service. Trong scheduler chạy `airflow jobs check --job-type SchedulerJob --local` để đối chiếu heartbeat. CLI test đơn lẻ không chạy scheduler thường trực.

</details>

## Dự án cuối bài

### DAG xử lý tệp theo vùng và kiểm tra trước khi xuất

Tạo thư mục trống và lưu `sales_map.py`. DAG theo ngày, có hai đầu vào giả lập HN, DN. Mỗi vùng phải có ít nhất một số tiền và không có số âm. Bước cuối xác nhận không trùng vùng, in tổng theo ngày. Thử tự viết ba task trước khi mở đáp án.

<details>
<summary>DAG hoàn chỉnh cho Airflow 2.10.5</summary>

```python
import pendulum
from airflow.decorators import dag, task
from airflow.operators.python import get_current_context
from airflow.exceptions import AirflowFailException

@dag(dag_id="sales_map",schedule="@daily",catchup=False,
     start_date=pendulum.datetime(2026,1,1,tz="UTC"),
     max_active_runs=1,tags=["review","mapping"])
def pipeline():
    @task
    def discover():
        return [{"city":"HN","values":[100,50]},{"city":"DN","values":[80]}]

    @task
    def compute(part):
        xs = part["values"]
        if not xs or min(xs)<0:
            raise AirflowFailException("Sai dữ liệu vùng " + part["city"])
        return [part["city"],len(xs),sum(xs)]

    @task
    def publish(parts):
        rows = list(parts)
        if len(rows)!=2 or {r[0] for r in rows}!={"HN","DN"}:
            raise AirflowFailException("Thiếu hoặc trùng vùng")
        d = get_current_context()["data_interval_start"].to_date_string()
        print("PUBLISH",d,sum(r[1] for r in rows),sum(r[2] for r in rows))

    publish(compute.expand(part=discover()))

sales = pipeline()
```

```bash
docker run --rm --entrypoint bash \
  -e AIRFLOW__CORE__LOAD_EXAMPLES=False \
  -v "$PWD/sales_map.py:/opt/airflow/dags/sales_map.py:ro" \
  apache/airflow:2.10.5-python3.11 \
  -c 'airflow db migrate && airflow dags test sales_map 2026-01-01'
```

| Thay đổi | Quan sát |
|---|---|
| Giữ nguyên | PUBLISH 2026-01-01 3 230 |
| Thay 80 bằng -80 | compute của DN thất bại, không in PUBLISH |
| Đổi DN thành HN | compute từng phần thành công nhưng publish chặn hai vùng trùng |
| Chạy lại ngày 02 | Tổng như cũ, ngày dữ liệu thay đổi |

Phần publish chỉ in kết quả. Khi nối kho thật, thay bằng giao dịch ghi theo ngày và dùng đường dẫn tệp dùng chung cho discover. Không dùng XCom chứa hàng triệu giao dịch.

</details>

**Tự đánh giá.** Vẽ Graph trước khi mở UI. Giải thích vì sao có 3 task định nghĩa nhưng 4 task instance thực thi ở lần chạy bình thường. Chỉ rõ bước nào cần chạy lại khi một vùng được sửa.

[↑ Mục lục](#mục-lục)

---

[← Docker](./09-Docker.md) · [Danh sách 20 bài](./) · [dbt →](./11-dbt.md)
