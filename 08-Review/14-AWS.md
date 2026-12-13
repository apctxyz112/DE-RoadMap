# 14 · AWS

**Ưu tiên 9/10** · Thiết kế luồng dữ liệu trên AWS và kiểm tra phạm vi thao tác trước khi sao chép.

## Ghép dịch vụ từ một yêu cầu thực tế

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

## Thực hành không cần tài khoản · Lập danh sách đối tượng sẽ gửi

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

## Tùy chọn · Đối chiếu bằng AWS CLI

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

## Tự thiết kế

- Role nạp chỉ cần thao tác trên vùng nhận được giao. Role biến đổi đọc raw, ghi silver. Người phân tích đọc bảng được phép và cần quyền cho vị trí kết quả Athena. Giữ thông tin xác thực ngoài mã nguồn.
- Với Athena tính theo dữ liệu quét, so sánh thống kê trước và sau khi lọc phân vùng, chọn cột cần và dùng Parquet. Cấu hình giới hạn quét và cảnh báo ngân sách. Đừng coi cảnh báo là cơ chế tự ngắt mọi chi phí.
- Nếu doanh thu trống, kiểm tra key thực tế, ngày phân vùng trong catalog, log job rồi mới kiểm tra SQL báo cáo.

[AWS CLI sync](https://docs.aws.amazon.com/cli/latest/reference/s3/sync.html) · [STS get-caller-identity](https://docs.aws.amazon.com/cli/latest/reference/sts/get-caller-identity.html)

---

[← Data Lake / S3](./13-Data-Lake-S3.md) · [Danh sách 20 bài](./) · [Apache Kafka →](./15-Apache-Kafka.md)
