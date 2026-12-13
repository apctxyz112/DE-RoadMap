# 13 · Data Lake / S3

**Ưu tiên 9/10** · Tổ chức dữ liệu theo lớp và phân vùng để truy vấn đúng ngày với ít tệp hơn.

## Tổ chức dữ liệu để đọc đúng và ít hơn

Data lake lưu dữ liệu ở nhiều mức xử lý, có thể dùng chung cho SQL, Spark và học máy. S3 là dịch vụ lưu đối tượng. Trong bucket S3 thông thường, `silver/orders/dt=2026-01-01/part-01.parquet` là một key. Dấu gạch chéo tạo cảm giác thư mục khi liệt kê theo prefix.

| Lớp | Nội dung | Cách phục hồi khi sai |
|---|---|---|
| Bronze hoặc raw | Bản nguồn theo ngày nhận và mã lô | Giữ bản gốc để đọc lại trong thời hạn cho phép |
| Silver | Dữ liệu đúng kiểu, đã khử trùng, có khóa và ngày nghiệp vụ | Tính lại từ các lô liên quan |
| Gold | Bảng tổng hợp theo nhu cầu người dùng | Dựng lại từ silver, đối soát rồi công bố |

**Chọn định dạng.** CSV dễ trao đổi nhưng cần quy ước kiểu, dấu phân tách và trích dẫn. JSON Lines thuận tiện cho sự kiện lồng nhau. Parquet lưu theo cột, có schema và thống kê giúp trình đọc phù hợp bỏ qua nhóm dòng. Nén giúp giảm lượng đọc, đổi lại có công giải nén. Danh mục dữ liệu (catalog) mô tả bảng, schema và vị trí để engine tìm được dữ liệu.

## Thực hành · Đếm tệp phải mở

Dùng Python 3, lưu `lake.py` trong thư mục trống rồi chạy `python3 lake.py`. CSV giúp quan sát trực tiếp việc chọn đường dẫn. Thư mục cục bộ mô phỏng cấu trúc key và được tự dọn sau khi chạy.

```python
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

def query(root, day, prune):
    pattern = f"dt={day}/*.csv" if prune else "dt=*/*.csv"
    paths = sorted(root.glob(pattern))
    total = 0
    for path in paths:
        with path.open(encoding="utf-8", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["day"] == day:
                    total += int(row["amount"])
    return len(paths), total

with TemporaryDirectory() as tmp:
    root = Path(tmp) / "silver" / "orders"
    for day, values in [("2026-01-01",[100,50]), ("2026-01-02",[80,20])]:
        folder = root / f"dt={day}"
        folder.mkdir(parents=True)
        for idx, amount in enumerate(values):
            file = folder / f"part-{idx}.csv"
            file.write_text(f"day,amount\n{day},{amount}\n", encoding="utf-8")
    full = query(root, "2026-01-02", False)
    pruned = query(root, "2026-01-02", True)
    print(full, pruned)
    assert full == (4, 100) and pruned == (2, 100)
```

Lần đầu mở **4 tệp**, lần sau mở **2 tệp**, cùng tổng **100**. Đây là partition pruning do code chủ động giới hạn đường dẫn. Trong hệ SQL, cần khai báo hoặc nhận diện đúng cột phân vùng để engine làm việc này.

## Chọn partition và xử lý sự cố

1. Nếu truy vấn chủ yếu theo ngày đặt hàng, ưu tiên ngày đặt. Một đơn đặt hôm qua nhưng nhận hôm nay vào raw hôm nay, silver hôm qua. Cần ghi lại đúng phân vùng bị ảnh hưởng.
2. Thử ghi dòng ngày 02 vào thư mục ngày 01. Lần quét đủ vẫn thấy dòng đó nhưng lần pruning có thể bỏ sót. Thêm kiểm tra `path.parent.name == "dt=" + row["day"]` lúc ghi.
3. Một partition mỗi mã đơn tạo quá nhiều tệp nhỏ. Gộp tệp (compaction) giúp giảm chi phí liệt kê và mở. Tránh đọc cả bản cũ và bản gộp cùng lúc.
4. Khi công bố một lô nhiều tệp, ghi vào vị trí riêng, kiểm tra số dòng và tổng, rồi công bố danh sách tệp hợp lệ hoặc dùng commit của định dạng bảng. Không giả định nhiều thao tác ghi đối tượng là một giao dịch chung.

**Tự kiểm tra.** Nếu lọc theo ngày nhưng chỉ chọn cột amount, phân vùng giúp bỏ ngày khác, định dạng cột giúp bỏ cột khác. Hãy giải thích vì sao chỉ chuyển CSV sang Parquet chưa tự sửa được dữ liệu nạp trùng.

[Prefix của Amazon S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-prefixes.html) · [Phân vùng trong Athena](https://docs.aws.amazon.com/athena/latest/ug/partitions.html)

---

[← Apache Spark / PySpark](./12-Apache-Spark-PySpark.md) · [Danh sách 20 bài](./) · [AWS →](./14-AWS.md)
