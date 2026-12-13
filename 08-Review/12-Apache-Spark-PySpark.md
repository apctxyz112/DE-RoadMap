# 12 · Apache Spark / PySpark

**Ưu tiên 9.5/10** · Đọc schema, lọc, nối, tổng hợp và tìm nơi Spark phải phân phối lại dữ liệu.

## Mô hình thực thi

Driver xây dựng kế hoạch. Executor ở các nút xử lý từng phần dữ liệu (partition). Một action có thể kích hoạt nhiều job. Spark chia công việc thành các stage, mỗi stage có nhiều task, thường mỗi task xử lý một partition của stage đó. Trong chế độ local, các thành phần chạy trên cùng máy.

| Nhóm | Ví dụ | Tác động |
|---|---|---|
| Transformation | `select`, `filter`, `withColumn` | Tạo DataFrame mới, thường chỉ xây kế hoạch đến khi cần kết quả. |
| Action | `show`, `count`, `write.parquet` | Kích hoạt tính toán. `collect` đưa toàn bộ kết quả về driver, chỉ dùng cho tập nhỏ. |
| Narrow | Lọc hoặc chọn cột | Mỗi phần có thể xử lý độc lập, thường không cần chuyển dữ liệu giữa nút. |
| Wide | Gom theo khóa, sắp xếp toàn cục, nhiều kiểu join | Có thể gây shuffle, tức chuyển dữ liệu để gom khóa về đúng nơi. |
| Broadcast join | Phát bảng nhỏ tới executor | Tránh phân phối lại bảng lớn cho phép nối đó. Bảng nhỏ phải vừa bộ nhớ. |

Partition tính toán là đơn vị chia việc. `partitionBy("day")` khi ghi phân chia thư mục vật lý theo giá trị ngày. Hai khái niệm này phục vụ hai mục đích khác nhau.

## Thực hành · Tổng hợp theo khu vực

Dùng Bash, Python 3.11, JDK 17. Kiểm tra `java -version`. Trong thư mục trống chạy các lệnh sau rồi lưu mã Python vào `sales.py`.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pyspark==3.5.6
```

```python
from pyspark.sql import SparkSession, functions as F

spark = (SparkSession.builder.master("local[2]").appName("review-sales")
         .config("spark.sql.shuffle.partitions", "2").getOrCreate())
spark.sparkContext.setLogLevel("WARN")
orders = spark.createDataFrame([
    (1, 10, "paid", 100), (2, 20, "paid", 80),
    (3, 10, "cancelled", 40), (4, 10, "paid", 50),
    (5, 99, "paid", 20)
], "id long, customer_id long, status string, amount long")
customers = spark.createDataFrame([(10, "HN"), (20, "DN")],
                                  "customer_id long, city string")
orders.printSchema()
paid = orders.filter(F.col("status") == "paid").select("customer_id", "amount")
joined = paid.join(F.broadcast(customers), "customer_id", "left")
summary = (joined.fillna({"city": "UNKNOWN"}).groupBy("city")
           .agg(F.sum("amount").alias("revenue"), F.count("*").alias("n")))
summary.explain("formatted")
summary.orderBy("city").show()
summary.write.mode("overwrite").parquet("review_sales_output")
saved = spark.read.parquet("review_sales_output")
assert saved.agg(F.sum("revenue")).first()[0] == 250
spark.stop()
```

Chạy `python sales.py`. Đường dẫn đầu ra dành riêng cho bài, mỗi lần chạy ghi lại thư mục này.

| city | revenue | n |
|---|---:|---:|
| DN | 80 | 1 |
| HN | 150 | 2 |
| UNKNOWN | 20 | 1 |

## Đọc kế hoạch từ dưới lên

1. Tìm Scan và Filter để xem phần nào đọc dữ liệu và bỏ đơn hủy. Với nguồn Parquet, xem ReadSchema và bộ lọc được đẩy xuống bước đọc.
2. Tìm BroadcastExchange và BroadcastHashJoin cho bảng khách. Sau tổng hợp cục bộ, tìm Exchange theo city trước bước tổng hợp cuối. Dạng hiển thị phụ thuộc tối ưu hóa thích ứng (AQE).
3. Thay left thành inner. Tổng còn **230**, assert thất bại do mất khách 99. Thử thêm một dòng khách 10 nữa. Doanh thu HN tăng gấp đôi, cần kiểm tra khóa bảng chiều trước khi nối.

## Khi job chậm hoặc thiếu bộ nhớ

- Một task lâu hơn hẳn các task khác có thể do lệch khóa (skew). Đếm theo khóa, tìm nhóm quá lớn và xem lượng shuffle ở Spark UI khi ứng dụng đang chạy.
- `repartition` thường gây shuffle để phân phối lại. `coalesce` thường dùng giảm số partition với ít di chuyển hơn, giảm quá mạnh dễ dồn việc vào ít task.
- Ưu tiên hàm tích hợp để Spark tối ưu. Cache khi cùng tập đắt đỏ được dùng nhiều lần và còn đủ bộ nhớ, sau đó `unpersist()`. Không đưa dữ liệu lớn về Python bằng `toPandas()`.

[Cài PySpark 3.5.6](https://spark.apache.org/docs/3.5.6/api/python/getting_started/install.html) · [Tối ưu Spark SQL](https://spark.apache.org/docs/3.5.6/sql-performance-tuning.html)

---

[← dbt](./11-dbt.md) · [Danh sách 20 bài](./) · [Data Lake / S3 →](./13-Data-Lake-S3.md)
