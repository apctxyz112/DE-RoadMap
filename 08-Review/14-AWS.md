# 14 · AWS

**Ưu tiên 9/10** · Thiết kế luồng dữ liệu trên AWS và kiểm tra phạm vi thao tác trước khi sao chép.

Tình huống xuyên suốt là nhận file đơn hàng, chuẩn hóa và cho phép nhóm phân tích đọc bằng SQL. Mỗi quyết định cần trả lời được dữ liệu ở đâu, danh tính nào được truy cập, làm sao biết job lỗi và chi phí phát sinh từ thao tác nào.

Phần Python chạy ngoại tuyến với thư viện chuẩn. Lệnh AWS CLI ở phần đầu là tùy chọn. Các phép tính chi phí dùng số giả định để học cách tính, không phải báo giá AWS. Không cần nhập khóa hoặc tạo tài nguyên cho phần bài tập.

## Mục lục

- [Nền tảng và ví dụ có hướng dẫn](#nền-tảng-và-ví-dụ-có-hướng-dẫn)
- [Bài tập theo chủ đề](#bài-tập-theo-chủ-đề)
- [Dự án cuối bài](#dự-án-cuối-bài)

1. [Account, Region và Availability Zone](#1-account-region-và-availability-zone)
2. [IAM principal, role và policy](#2-iam-principal-role-và-policy)
3. [Bucket ARN và object ARN](#3-bucket-arn-và-object-arn)
4. [Mạng và đường đi dữ liệu](#4-mạng-và-đường-đi-dữ-liệu)
5. [Sự kiện S3 và hàng đợi](#5-sự-kiện-s3-và-hàng-đợi)
6. [Giải mã thông báo và tránh tự kích hoạt](#6-giải-mã-thông-báo-và-tránh-tự-kích-hoạt)
7. [Glue Data Catalog và crawler](#7-glue-data-catalog-và-crawler)
8. [Athena và lượng dữ liệu quét](#8-athena-và-lượng-dữ-liệu-quét)
9. [Chọn Lambda, Glue, EMR và Redshift](#9-chọn-lambda-glue-emr-và-redshift)
10. [Điều phối, thử lại và phạm vi lỗi](#10-điều-phối-thử-lại-và-phạm-vi-lỗi)
11. [CloudWatch và vận hành theo cam kết](#11-cloudwatch-và-vận-hành-theo-cam-kết)
12. [Ước tính chi phí và thu hồi tài nguyên](#12-ước-tính-chi-phí-và-thu-hồi-tài-nguyên)

## Nền tảng và ví dụ có hướng dẫn

### Ghép dịch vụ từ một yêu cầu thực tế

Mỗi sáng nhận CSV, chuẩn hóa thành Parquet và cho nhóm phân tích truy vấn SQL theo ngày. Hãy chọn ít dịch vụ đủ cho nhu cầu, sau đó mới bổ sung xử lý khi dữ liệu tăng.

| Nhu cầu | Dịch vụ | Quyết định cần làm |
|---|---|---|
| Lưu tệp và kết quả | S3 | Bucket, prefix, Region, mã hóa, thời hạn lưu và nơi ghi kết quả truy vấn |
| Mô tả bảng | Glue Data Catalog | Tên cột, kiểu, vị trí, cột phân vùng. Crawler có thể suy luận sai, cần kiểm tra. |
| Biến đổi | Glue ETL hoặc EMR | Glue chạy job được quản lý, EMR phù hợp khi muốn tùy chỉnh môi trường Spark nhiều hơn. |
| Phân tích | Athena hoặc Redshift | Athena truy vấn tệp qua SQL, Redshift là kho dữ liệu cho các mô hình và tải phân tích. |
| Điều phối và quan sát | EventBridge, Step Functions, CloudWatch | Kích hoạt theo lịch, quản lý trạng thái và thử lại, xem log và cảnh báo. |
| Cấp quyền | IAM và STS | Dùng role theo công việc và thông tin xác thực tạm thời. |

Region là khu vực triển khai. Availability Zone là vùng hạ tầng tách biệt trong một Region. Chọn Region phù hợp vị trí dữ liệu và dịch vụ. Khi thiết kế luồng mạng riêng, kiểm tra đường từ job tới nguồn, endpoint dịch vụ và chi phí truyền dữ liệu.

### Thực hành không cần tài khoản · Lập danh sách đối tượng sẽ gửi

Lưu `plan.py` và chạy `python3 plan.py`. Đây là kiểm tra ánh xạ đường dẫn, chưa gọi AWS và chưa đánh giá chính sách IAM.

```python
from pathlib import Path
from tempfile import TemporaryDirectory

def plan(root, bucket, day):
    source = root / f"dt={day}"
    return [(p.name, f"s3://{bucket}/raw/orders/dt={day}/{p.name}")
            for p in sorted(source.glob("*.csv")) if p.is_file()]

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    for name in ["dt=2026-01-01/a.csv", "dt=2026-01-02/b.csv",
                 "dt=2026-01-02/debug.log"]:
        p = root / name
        p.parent.mkdir(exist_ok=True)
        p.write_text("id,amount\n1,80\n", encoding="utf-8")
    result = plan(root, "example-review-bucket", "2026-01-02")
    print(result)
    assert result == [("b.csv", "s3://example-review-bucket/raw/orders/dt=2026-01-02/b.csv")]
```

Chỉ b.csv được chọn. Thử đổi ngày sang 03. Kết quả rỗng cần được phân biệt giữa “ngày không phát sinh” và “nguồn chưa giao tệp” dựa vào lịch giao và thông báo của nguồn.

### Tùy chọn · Đối chiếu bằng AWS CLI

Chỉ dùng khi đã có AWS CLI v2, phiên đăng nhập và bucket thử được phép truy cập. Chạy trong thư mục trống, thay giá trị BUCKET bằng tên thật. Các lệnh đọc danh tính và liệt kê có thể gọi dịch vụ thật, có thể phát sinh phí yêu cầu. `--dryrun` không tải tệp lên.

```bash
export BUCKET="ten-bucket-thu-cua-ban"
aws sts get-caller-identity
aws configure get region
mkdir -p sample
printf 'id,amount\n1,80\n' > sample/b.csv
printf 'test\n' > sample/debug.log
aws s3 sync sample/ "s3://$BUCKET/raw/orders/dt=2026-01-02/" \
  --exclude "*" --include "*.csv" --dryrun
```

Nếu đích trống, dự kiến một dòng upload cho b.csv. Nếu tệp đã đồng bộ, có thể không có thao tác. Dry run không chứng minh có quyền ghi. Khi gặp AccessDenied, kiểm tra tài khoản, role, bucket policy, quyền liệt kê trên bucket, quyền đối tượng theo prefix và quyền KMS nếu áp dụng.

### Tự thiết kế

- Role nạp chỉ cần thao tác trên vùng nhận được giao. Role biến đổi đọc raw, ghi silver. Người phân tích đọc bảng được phép và cần quyền cho vị trí kết quả Athena. Giữ thông tin xác thực ngoài mã nguồn.
- Với Athena tính theo dữ liệu quét, so sánh thống kê trước và sau khi lọc phân vùng, chọn cột cần và dùng Parquet. Cấu hình giới hạn quét và cảnh báo ngân sách. Đừng coi cảnh báo là cơ chế tự ngắt mọi chi phí.
- Nếu doanh thu trống, kiểm tra key thực tế, ngày phân vùng trong catalog, log job rồi mới kiểm tra SQL báo cáo.

[AWS CLI sync](https://docs.aws.amazon.com/cli/latest/reference/s3/sync.html) · [STS get-caller-identity](https://docs.aws.amazon.com/cli/latest/reference/sts/get-caller-identity.html)

## Bài tập theo chủ đề

### 1. Account, Region và Availability Zone

Account là ranh giới quản lý tài nguyên, quyền và chi phí. Nhiều dịch vụ gắn với Region. Một Region có nhiều Availability Zone độc lập tương đối về hạ tầng. Một số dịch vụ như IAM có phạm vi toàn cục. Luôn kiểm tra account và Region trước khi đọc hay ghi.

**Bài 1 · Đơn giản**

Pipeline dev đang trỏ sang bucket prod do tên giống nhau. Thiết kế phép kiểm tra trước khi chạy mà không gọi cloud.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
expected=("111111111111","ap-southeast-1","review-dev")
actual=("111111111111","ap-southeast-1","review-prod")
print("RUN" if actual==expected else "BLOCK")
```

BLOCK. Trong môi trường thật lấy thông tin danh tính từ STS, xác minh Region của dịch vụ và tài nguyên đích. Tên profile do người dùng đặt không tự bảo đảm đúng tài khoản.

</details>

### 2. IAM principal, role và policy

Principal là danh tính đưa ra yêu cầu. Role được một danh tính hoặc dịch vụ đảm nhận để nhận thông tin xác thực tạm thời. Trust policy quy định ai được đảm nhận role, permissions policy quy định được làm gì. Đánh giá quyền còn phụ thuộc resource policy và các giới hạn khác.

**Bài 2 · Đơn giản**

Thiết kế ba role cho bước nhận, biến đổi và phân tích. Ghi rõ ai cần đọc raw và ai được ghi silver.

<details>
<summary>Xem cách làm và kết quả</summary>

Ingest ghi vào raw/orders. Transform đọc raw/orders và ghi silver/orders. Analyst chỉ truy vấn dữ liệu được duyệt, dùng catalog và vị trí kết quả riêng. Nếu dùng KMS do khách hàng quản lý, xét quyền khóa tương ứng.

Không cần cấp quyền xóa toàn bucket cho job đọc. Tránh lưu access key trong DAG, Dockerfile hoặc source control. Xác minh quyền bằng role thực thi thật.

</details>

### 3. Bucket ARN và object ARN

ListBucket tác động tới bucket, có thể giới hạn prefix bằng điều kiện. GetObject và PutObject tác động tới ARN đối tượng. Cấp quyền đọc file không nhất thiết có quyền liệt kê. Explicit deny áp dụng có thể chặn dù đã có allow.

**Bài 3 · Đơn giản**

Sinh hai ARN minh họa cho bucket và prefix được đọc. Dự đoán thao tác nào dùng ARN nào.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
bucket="review-demo"
arn=f"arn:aws:s3:::{bucket}"
print(arn, arn+"/silver/orders/*",sep="\n")
```

ARN đầu dùng cho ListBucket với điều kiện prefix phù hợp. ARN sau cho GetObject trong phạm vi đó. Đây chỉ là biểu diễn tài nguyên, chưa cấp bất kỳ quyền nào.

</details>

### 4. Mạng và đường đi dữ liệu

VPC chứa các subnet theo AZ. Route table xác định đường đi. Security group kiểm soát lưu lượng cho tài nguyên áp dụng. Khi một job trong subnet riêng cần S3, có thể dùng endpoint phù hợp. Quyền mạng và IAM được kiểm tra ở những lớp khác nhau.

**Bài 4 · Đơn giản**

Job đọc thành công bằng CLI trên laptop nhưng trong môi trường chạy lại timeout. Trường hợp khác trả AccessDenied. Kiểm tra theo thứ tự nào?

<details>
<summary>Xem cách làm và kết quả</summary>

Với timeout kiểm tra DNS, Region endpoint, route, egress và endpoint từ chính môi trường chạy. Với AccessDenied kiểm tra principal thực tế, action, resource, policy bucket, endpoint policy và KMS nếu dùng.

Laptop có thể dùng role và tuyến khác. Ghi request ID, dịch vụ và bước thất bại. Không in khóa truy cập hoặc toàn bộ biến môi trường vào log.

</details>

### 5. Sự kiện S3 và hàng đợi

Thông báo đối tượng có thể đến lặp hoặc không đúng thứ tự. Hàng đợi SQS giúp tách tốc độ nhận và xử lý. Khi consumer nhận bản tin, visibility timeout tạm ẩn nó. Chỉ xác nhận sau khi đã ghi thành công. Tách hàng lỗi để điều tra những lần thất bại lặp lại.

**Bài 5 · Đơn giản**

Hai thông báo cho v1 và một cho v2 cùng key. Tính số phiên bản cần xử lý nếu bucket bật versioning.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
events=[("b","a.csv","v1"),("b","a.csv","v1"),("b","a.csv","v2")]
print(len(events),len(set(events)))
```

3 lần nhận, 2 định danh. Dùng kho trạng thái bền vững với điều kiện ghi thay vì set trong RAM khi có nhiều worker. Khi không có versionId cần quy ước bất biến hoặc định danh sự kiện đáng tin cậy khác.

</details>

### 6. Giải mã thông báo và tránh tự kích hoạt

Key trong thông báo S3 có thể được mã hóa URL. Tên file có dấu cách và dấu cộng thật phải được giải mã đúng. Nếu output nằm trong cùng prefix kích hoạt, job có thể tự tạo sự kiện cho chính mình.

**Bài 6 · Trung bình**

Giải mã tên tệp và chỉ giữ đối tượng CSV đầu vào, loại output.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
from urllib.parse import unquote_plus
keys=["raw/orders/my+file%2B1.csv","silver/orders/out.parquet","raw/orders/_DONE"]
print([unquote_plus(k) for k in keys if k.startswith("raw/orders/") and k.endswith(".csv")])
```

Nhận raw/orders/my file+1.csv. Trong cấu hình thật tách prefix hoặc bucket đầu ra. Phân biệt thông báo trực tiếp và sự kiện được bọc trong SQS hoặc EventBridge khi đọc JSON.

</details>

### 7. Glue Data Catalog và crawler

Catalog lưu database, bảng, schema, định dạng và location. Crawler có thể khám phá metadata từ file. Glue ETL mới thực hiện biến đổi dữ liệu. Một bảng có thể khai báo thành công nhưng query sai do location hoặc kiểu file không đúng.

**Bài 7 · Trung bình**

Ba ngày đã có trong S3 nhưng catalog chỉ biết hai ngày. Tìm partition chưa đăng ký đối với bảng dùng partition khai báo.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
storage={"2026-01-01","2026-01-02","2026-01-03"}
catalog={"2026-01-01","2026-01-02"}
print(storage-catalog, catalog-storage)
```

Thiếu 03 trong catalog, không có partition thừa. Với mô hình đăng ký thủ công cần cập nhật metadata. Với partition projection hoặc định dạng bảng có metadata riêng, quy trình phát hiện partition khác.

</details>

### 8. Athena và lượng dữ liệu quét

Athena dùng SQL để truy vấn nguồn như S3. Đường dẫn kết quả, quyền catalog và quyền đọc file đầu vào đều có thể gây lỗi độc lập. Workgroup cho phép áp quy tắc và theo dõi lượng quét.

**Bài 8 · Trung bình**

Ước lượng lượng quét khi dữ liệu 600 GB chia đều 30 ngày, 10 cột bằng nhau. Chỉ đọc 2 ngày và 3 cột Parquet. So với đọc hết.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
full=600
filtered=full*2/30*3/10
print(filtered,round(100*(1-filtered/full),1))
```

12 GB và giảm 98% theo giả định. Kiểm tra số byte thực trên query statistics. Workgroup có thể có giới hạn mỗi truy vấn, còn cảnh báo tổng hợp không tự dừng mọi dịch vụ.

</details>

### 9. Chọn Lambda, Glue, EMR và Redshift

Lambda hợp bước ngắn theo sự kiện. Glue hợp biến đổi theo lô được quản lý. EMR cho phép vận hành hoặc tùy chỉnh nhiều workload Spark. Redshift phục vụ kho phân tích và truy vấn lặp. Xem cả thời gian khởi động, độ dài job, lưu lượng và công vận hành.

**Bài 9 · Trung bình**

Chọn dịch vụ cho ba nhu cầu gồm xác minh tên object mới, xử lý nhiều file lớn với Spark, dashboard SQL có người dùng đồng thời.

<details>
<summary>Xem cách làm và kết quả</summary>

Lambda hoặc bước xác minh nhẹ cho metadata. Glue Spark hoặc EMR cho khối lượng lớn. Đo tải dashboard trên Athena với bảng tổng hợp, đánh giá Redshift khi cần đáp ứng truy vấn lặp và đồng thời ổn định.

Không mặc định dùng toàn bộ dịch vụ cho một job nhỏ. Với một tệp CSV vài MB mỗi ngày, một job nhỏ và bảng truy vấn có thể đủ.

</details>

### 10. Điều phối, thử lại và phạm vi lỗi

EventBridge Scheduler kích hoạt theo lịch. Step Functions điều phối bước và điều kiện. Airflow có thể đảm nhiệm điều phối nếu đã có hệ thống. Mỗi dịch vụ thử lại độc lập có thể khuếch đại số lần gọi xuống nguồn.

**Bài 10 · Trung bình**

Một orchestration gọi tối đa ba lần, mỗi lần client lại thử tối đa bốn lần. Tính giới hạn cuộc gọi khi lỗi kéo dài, phân loại hai lỗi.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
outer,inner=3,4
print(outer*inner)
for err in ["Throttling","InvalidSchema"]:
    print(err,"retry" if err=="Throttling" else "quarantine")
```

Tối đa 12 lần nếu mọi lớp đều thử đủ. Dùng backoff, jitter và giới hạn chung. Lỗi schema cần sửa hoặc cách ly, không tự thử mãi.

</details>

### 11. CloudWatch và vận hành theo cam kết

Logs ghi chi tiết từng lần chạy. Metrics là chuỗi số theo thời gian. Alarm đánh giá điều kiện. Một job không chạy có thể không phát ra bản ghi lỗi nào, nên cần kiểm tra tuổi của lần thành công cuối.

**Bài 11 · Trung bình**

Giờ hiện tại 09 giờ UTC, lần thành công gần nhất 07 giờ 20. Yêu cầu mới trong vòng 90 phút. Tính độ trễ và tình trạng.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
from datetime import datetime
now=datetime.fromisoformat("2026-01-02T09:00:00+00:00")
last=datetime.fromisoformat("2026-01-02T07:20:00+00:00")
age=(now-last).total_seconds()/60
print(age,age>90)
```

100 phút và cần cảnh báo. Nếu chưa từng có lần thành công, quy định cách xử lý dữ liệu metric thiếu. Thêm mã lô, số dòng, lượng ghi và thời gian để điều tra.

</details>

### 12. Ước tính chi phí và thu hồi tài nguyên

Tổng chi phí có thể gồm lưu trữ, số yêu cầu, dữ liệu quét, tính toán, truyền mạng, log và tài nguyên chạy liên tục. Gắn tag theo dự án và môi trường. Chỉ xóa tài nguyên đã xác định chủ sở hữu và nhu cầu lưu giữ.

**Bài 12 · Trung bình**

Bài tính giả định 100 GB tính 0,02 đơn vị mỗi GB mỗi tháng, 30 truy vấn quét 0,1 TB mỗi lần với giá 5 đơn vị mỗi TB. Nếu giảm lượng quét 80% thì sao?

<details>
<summary>Xem cách làm và kết quả</summary>

```python
storage=100*0.02
scan=30*0.1*5
print(storage+scan,round(storage+scan*0.2,2))
```

Giả định ban đầu 17, sau tối ưu 5, chưa tính khoản khác. Không dùng con số giả định làm giá thật. Với môi trường học, kiểm tra các tài nguyên còn chạy và thiết lập cảnh báo phù hợp.

</details>

## Dự án cuối bài

### Thiết kế luồng nhận file có xác nhận hoàn thành

Mỗi ngày có ba file part-1, part-2 và part-3. Một thông báo bị lặp. Một file đến muộn. Chỉ công bố khi đủ đúng danh sách và tổng 230. Chạy bằng Python 3 không cần AWS.

<details>
<summary>Mô phỏng điều kiện công bố theo ngày</summary>

```python
expected={"part-1","part-2","part-3"}
events=[("part-1",100),("part-2",80),("part-2",80),
        ("_TEMP",500),("part-3",50),("part-3",50)]
received={}
published=False
for name,value in events:
    if name not in expected:
        continue
    if name in received and received[name]!=value:
        raise ValueError("Cùng tên khác bản")
    received[name]=value
    if set(received)==expected and not published:
        total=sum(received.values())
        if total!=230:
            raise ValueError("Sai tổng đối soát")
        print("READY",len(received),total)
        published=True
assert published
```

Kết quả chỉ một dòng READY 3 230. Bỏ part-3 sẽ không có thông báo thành công. Đổi lần nhận thứ hai của part-2 thành 90 để kiểm chứng nhánh lỗi.

| Mô phỏng | Khi thiết kế AWS |
|---|---|
| events | S3 notification qua SQS hoặc EventBridge |
| expected | Manifest do nguồn gửi cùng mã ngày và mã lô |
| received | Bảng trạng thái bền vững theo lô và phiên bản file, có ghi điều kiện |
| Kiểm tra | Job Glue hoặc truy vấn Athena với phạm vi xác định |
| published | Bản ghi công bố có kiểm soát đồng thời, đầu ra chống ghi lặp |
| Thiếu tệp, lỗi | Cảnh báo CloudWatch, hàng đợi lỗi và quy trình phát lại |

Nếu tiến trình chết giữa ghi báo cáo và cập nhật published, biến Python không bảo vệ được. Thiết kế thao tác cuối idempotent và đối soát khi khởi động lại. Phân tích này quan trọng hơn việc thuộc tên dịch vụ.

</details>

[Thông báo S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/notification-content-structure.html) · [Giới hạn dữ liệu quét của Athena](https://docs.aws.amazon.com/athena/latest/ug/workgroups-setting-control-limits-cloudwatch.html)

[↑ Mục lục](#mục-lục)

---

[← Data Lake / S3](./13-Data-Lake-S3.md) · [Danh sách 20 bài](./) · [Apache Kafka →](./15-Apache-Kafka.md)
