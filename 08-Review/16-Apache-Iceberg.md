# 16 · Apache Iceberg

**Ưu tiên 8.5/10** · Cập nhật bảng, xem snapshot và đọc lại dữ liệu trước khi thay đổi.

## Vì sao có định dạng bảng?

Một thư mục Parquet cho biết dữ liệu trong từng tệp. Để biết tập tệp nào cùng tạo thành một phiên bản bảng khi nhiều job đang ghi, cần thêm metadata và cơ chế commit. Iceberg cung cấp định dạng bảng cho các engine tương thích như Spark.

| Thành phần | Vai trò khi đọc |
|---|---|
| Catalog | Tra bảng theo tên và tìm metadata hiện hành. |
| Metadata file | Lưu schema, cách phân vùng, lịch sử và snapshot hiện hành. |
| Snapshot | Phiên bản nhất quán của bảng, tham chiếu danh sách manifest. |
| Manifest list và manifest | Mô tả các manifest và tệp dữ liệu, tệp xóa cùng thống kê để bỏ qua phần không liên quan. |
| Data file và delete file | Chứa dữ liệu hoặc chỉ dẫn loại dòng khi đọc, tùy chế độ ghi. |

Writer chuẩn bị tệp mới rồi thử commit metadata. Nếu có thay đổi đồng thời, writer phải kiểm tra xung đột và có thể cần thử lại. Reader đang dùng snapshot cũ vẫn đọc được phiên bản đó khi các tệp còn được giữ.

## Thực hành · So doanh thu trước và sau một lần sửa

Cần Bash, JDK 17, Python 3.11 và mạng tải gói Python cùng thư viện Maven. Trong thư mục trống, chạy `python3 -m venv .venv`, `source .venv/bin/activate` và `python -m pip install pyspark==3.5.6`. Lưu mã dưới thành `history.py` rồi chạy `python history.py`. Mỗi lần chạy tạo một kho tạm riêng trên đĩa.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from pyspark.sql import SparkSession

with TemporaryDirectory() as tmp:
    spark = (SparkSession.builder.master("local[2]").appName("review-iceberg")
        .config("spark.jars.packages",
                "org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.8.1")
        .config("spark.sql.extensions",
                "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions")
        .config("spark.sql.catalog.lab", "org.apache.iceberg.spark.SparkCatalog")
        .config("spark.sql.catalog.lab.type", "hadoop")
        .config("spark.sql.catalog.lab.warehouse", Path(tmp).as_uri())
        .config("spark.sql.shuffle.partitions", "2").getOrCreate())
    sql = spark.sql
    try:
        sql("CREATE NAMESPACE IF NOT EXISTS lab.shop")
        sql("CREATE TABLE lab.shop.orders (id INT, amount INT) USING iceberg")
        sql("INSERT INTO lab.shop.orders VALUES (1,100),(2,80)")
        old_id = sql("""SELECT snapshot_id FROM lab.shop.orders.snapshots
                        ORDER BY committed_at DESC LIMIT 1""").first()[0]
        sql("UPDATE lab.shop.orders SET amount=120 WHERE id=1")
        sql("""SELECT snapshot_id, operation, committed_at
               FROM lab.shop.orders.snapshots ORDER BY committed_at""").show()
        now = sql("SELECT SUM(amount) FROM lab.shop.orders").first()[0]
        then = sql(f"""SELECT SUM(amount) FROM lab.shop.orders
                       VERSION AS OF {old_id}""").first()[0]
        print("Trước và sau:", then, now)
        assert (then, now) == (180, 200)
    finally:
        spark.stop()
```

Bạn phải thấy **180** ở snapshot sau INSERT và **200** ở phiên bản hiện hành. Snapshot ID do hệ thống sinh. Time travel chỉ đọc một bản cũ, rollback làm thay đổi phiên bản hiện hành. Không dùng MAX(snapshot_id) để suy ra phiên bản mới nhất.

## Các thao tác cần hiểu

- **Schema evolution.** Iceberg nhận diện cột theo ID. Trước dòng tính now, thử `sql("ALTER TABLE lab.shop.orders ADD COLUMN channel STRING")` rồi `sql("SELECT * FROM lab.shop.orders").show()`. Hai dòng cũ có channel là NULL.
- **Partition evolution.** Có thể thay cách phân vùng cho dữ liệu mới, ví dụ chuyển từ tháng sang ngày. Tệp cũ vẫn theo đặc tả cũ. Hidden partitioning cho phép lọc theo cột nguồn như thời gian đặt.
- **Copy-on-write** viết lại các tệp chịu ảnh hưởng. **Merge-on-read** có thể ghi thêm thông tin xóa và hợp nhất khi đọc. Chọn theo tỷ lệ cập nhật, yêu cầu đọc và hỗ trợ của engine.
- **Bảo trì.** Compaction gộp tệp nhỏ. Hết hạn snapshot giới hạn lịch sử truy vấn. Tránh xóa tệp trực tiếp ở kho lưu trữ vì snapshot khác có thể còn dùng.

**Chẩn đoán.** Lỗi không tìm thấy SparkCatalog thường liên quan tải JAR hoặc sai cặp Spark 3.5 và Scala 2.12. Nếu UPDATE không được hỗ trợ, kiểm tra extensions và khởi động phiên Spark mới.

[Cấu hình Spark](https://iceberg.apache.org/docs/latest/spark-configuration/) · [Time travel](https://iceberg.apache.org/docs/latest/spark-queries/)

---

[← Apache Kafka](./15-Apache-Kafka.md) · [Danh sách 20 bài](./) · [Data Quality →](./17-Data-Quality.md)
