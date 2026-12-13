# 12 · Apache Spark / PySpark

**Ưu tiên 9.5/10** · Đọc schema, lọc, nối, tổng hợp và tìm nơi Spark phải phân phối lại dữ liệu.

Một phép groupBy có thể chạy rất nhanh trên vài nghìn dòng rồi chậm bất thường khi dữ liệu tăng. Muốn tìm nguyên nhân, cần liên hệ câu lệnh DataFrame với cách Spark chia việc, di chuyển dữ liệu và ghi ra đĩa.

Dùng phiên bản 3.5.6 như hướng dẫn dưới. Để làm bài 1–12, sao chép phần khởi tạo trong sales.py đến hết dòng tạo customers vào file `practice.py`, dán các đoạn thực hành bên dưới rồi thêm `spark.stop()` một lần ở cuối. Các bài có thể chạy riêng nếu giữ phần khởi tạo gồm spark, F, orders và customers.

## Mục lục

- [Nền tảng và ví dụ có hướng dẫn](#nền-tảng-và-ví-dụ-có-hướng-dẫn)
- [Bài tập theo chủ đề](#bài-tập-theo-chủ-đề)
- [Dự án cuối bài](#dự-án-cuối-bài)

1. [Schema và kiểu dữ liệu](#1-schema-và-kiểu-dữ-liệu)
2. [Biểu thức cột và điều kiện](#2-biểu-thức-cột-và-điều-kiện)
3. [Lazy evaluation và action](#3-lazy-evaluation-và-action)
4. [Tổng hợp và NULL](#4-tổng-hợp-và-null)
5. [Cách chọn join](#5-cách-chọn-join)
6. [Window và khử trùng xác định](#6-window-và-khử-trùng-xác-định)
7. [Shuffle và số partition](#7-shuffle-và-số-partition)
8. [Skew và phân bổ lại](#8-skew-và-phân-bổ-lại)
9. [Cache và quản lý bộ nhớ](#9-cache-và-quản-lý-bộ-nhớ)
10. [Parquet và partition pruning](#10-parquet-và-partition-pruning)
11. [Schema thay đổi và ghép lô](#11-schema-thay-đổi-và-ghép-lô)
12. [Ghi đích và tái xử lý](#12-ghi-đích-và-tái-xử-lý)

## Nền tảng và ví dụ có hướng dẫn

### Mô hình thực thi

Driver xây dựng kế hoạch. Executor ở các nút xử lý từng phần dữ liệu (partition). Một action có thể kích hoạt nhiều job. Spark chia công việc thành các stage, mỗi stage có nhiều task, thường mỗi task xử lý một partition của stage đó. Trong chế độ local, các thành phần chạy trên cùng máy.

| Nhóm | Ví dụ | Tác động |
|---|---|---|
| Transformation | `select`, `filter`, `withColumn` | Tạo DataFrame mới, thường chỉ xây kế hoạch đến khi cần kết quả. |
| Action | `show`, `count`, `write.parquet` | Kích hoạt tính toán. `collect` đưa toàn bộ kết quả về driver, chỉ dùng cho tập nhỏ. |
| Narrow | Lọc hoặc chọn cột | Mỗi phần có thể xử lý độc lập, thường không cần chuyển dữ liệu giữa nút. |
| Wide | Gom theo khóa, sắp xếp toàn cục, nhiều kiểu join | Có thể gây shuffle, tức chuyển dữ liệu để gom khóa về đúng nơi. |
| Broadcast join | Phát bảng nhỏ tới executor | Tránh phân phối lại bảng lớn cho phép nối đó. Bảng nhỏ phải vừa bộ nhớ. |

Partition tính toán là đơn vị chia việc. `partitionBy("day")` khi ghi phân chia thư mục vật lý theo giá trị ngày. Hai khái niệm này phục vụ hai mục đích khác nhau.

### Thực hành · Tổng hợp theo khu vực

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

### Đọc kế hoạch từ dưới lên

1. Tìm Scan và Filter để xem phần nào đọc dữ liệu và bỏ đơn hủy. Với nguồn Parquet, xem ReadSchema và bộ lọc được đẩy xuống bước đọc.
2. Tìm BroadcastExchange và BroadcastHashJoin cho bảng khách. Sau tổng hợp cục bộ, tìm Exchange theo city trước bước tổng hợp cuối. Dạng hiển thị phụ thuộc tối ưu hóa thích ứng (AQE).
3. Thay left thành inner. Tổng còn **230**, assert thất bại do mất khách 99. Thử thêm một dòng khách 10 nữa. Doanh thu HN tăng gấp đôi, cần kiểm tra khóa bảng chiều trước khi nối.

### Khi job chậm hoặc thiếu bộ nhớ

- Một task lâu hơn hẳn các task khác có thể do lệch khóa (skew). Đếm theo khóa, tìm nhóm quá lớn và xem lượng shuffle ở Spark UI khi ứng dụng đang chạy.
- `repartition` thường gây shuffle để phân phối lại. `coalesce` thường dùng giảm số partition với ít di chuyển hơn, giảm quá mạnh dễ dồn việc vào ít task.
- Ưu tiên hàm tích hợp để Spark tối ưu. Cache khi cùng tập đắt đỏ được dùng nhiều lần và còn đủ bộ nhớ, sau đó `unpersist()`. Không đưa dữ liệu lớn về Python bằng `toPandas()`.

[Cài PySpark 3.5.6](https://spark.apache.org/docs/3.5.6/api/python/getting_started/install.html) · [Tối ưu Spark SQL](https://spark.apache.org/docs/3.5.6/sql-performance-tuning.html)

## Bài tập theo chủ đề

### 1. Schema và kiểu dữ liệu

Schema xác định tên, kiểu và khả năng NULL của từng cột. Tự suy luận từ CSV có thể đọc dữ liệu thêm lần nữa và làm mất số 0 đầu của mã. Với nguồn ổn định, đặt schema rõ ràng và giữ cột thô để điều tra ép kiểu thất bại.

**Bài 1 · Đơn giản**

Ép tiền từ chuỗi, tìm các dòng có dữ liệu gốc nhưng không chuyển được sang số.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
raw = spark.createDataFrame([("001","100"),("002","bad"),("003",None)],"code string, raw string")
typed = raw.withColumn("amount",F.expr("try_cast(raw as bigint)"))
typed.filter(F.col("raw").isNotNull() & F.col("amount").isNull()).show()
```

Chỉ 002. Mã 003 thiếu ngay từ đầu. Gộp hai trường hợp thành một lỗi chung sẽ làm mất thông tin nguồn.

</details>

### 2. Biểu thức cột và điều kiện

F.col trả biểu thức dùng để dựng kế hoạch. Dùng &, | và ~ cho logic cột, đặt ngoặc quanh từng điều kiện. Các toán tử and hoặc or Python yêu cầu giá trị boolean ngay tại driver.

**Bài 2 · Đơn giản**

Lọc đơn paid từ 80 trở lên, thêm cột mức tiền lớn nếu từ 100.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
chosen = orders.filter((F.col("status")=="paid") & (F.col("amount")>=80))
chosen.select("id",F.when(F.col("amount")>=100,"large").otherwise("regular").alias("tier")).orderBy("id").show()
```

Đơn 1 large, đơn 2 regular. Chuỗi trong when là giá trị, còn F.col("amount") là tham chiếu cột.

</details>

### 3. Lazy evaluation và action

select, filter tạo kế hoạch mới mà không sửa DataFrame cũ. Khi gọi action, Spark tối ưu kế hoạch rồi mới chạy. Một DataFrame gán vào biến Python chưa chắc được tính và giữ trong RAM.

**Bài 3 · Đơn giản**

Dự đoán số dòng trước và sau lọc. Quan sát kế hoạch trước lệnh count.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
p = orders.where("status = 'paid'")
p.explain("simple")
print(orders.count(),p.count())
```

Có 5 và 4 dòng. Hai action có thể cần tính toán riêng. Không dùng count liên tục chỉ để in log trên nguồn lớn nếu có thể gom các phép đo.

</details>

### 4. Tổng hợp và NULL

COUNT(*) tính số dòng, COUNT(col) bỏ NULL. countDistinct đếm giá trị khác nhau. Đếm khách trên bảng đã nối cần phân biệt khách có giao dịch với khách tra cứu được.

**Bài 4 · Đơn giản**

Tính số đơn, số khách khác nhau và tổng tiền theo trạng thái.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
orders.groupBy("status").agg(F.count("*").alias("n"),
    F.countDistinct("customer_id").alias("buyers"),
    F.sum("amount").alias("total")).orderBy("status").show()
```

cancelled có 1 đơn, 1 khách, 40. paid có 4 đơn, 3 khách, 250. Khách 10 có hai đơn nhưng chỉ góp một vào buyers.

</details>

### 5. Cách chọn join

Inner chỉ giữ khóa khớp. Left giữ mọi dòng trái. Left semi kiểm tra có khớp mà không lấy cột phải. Left anti tìm khóa thiếu. Broadcast chỉ thay chiến lược thực thi, không thay nghĩa logic của phép nối.

**Bài 5 · Đơn giản**

Tách đơn paid có khách hợp lệ và đơn cần điều tra, không để bảng chiều nhân giao dịch.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
p = orders.where("status='paid'")
valid = p.join(customers,"customer_id","left_semi")
missing = p.join(customers,"customer_id","left_anti")
print(valid.count())
missing.select("id","customer_id","amount").show()
```

3 đơn hợp lệ. Đơn 5 mã 99 thiếu khách, tiền 20. Trước khi chuyển sang left join bổ sung thành phố, kiểm tra khóa bảng chiều có duy nhất hay không.

</details>

### 6. Window và khử trùng xác định

dropDuplicates theo id giữ một đại diện nhưng không cam kết bản mới nhất. Dùng Window.partitionBy và thứ tự phiên bản cùng mã nhận để xử lý có thể tái lập.

**Bài 6 · Trung bình**

Với ba thay đổi một mã, lấy phiên bản 2 dù phiên bản 1 đến cuối.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
from pyspark.sql import Window
events = spark.createDataFrame([(1,1,10,100),(1,2,11,120),(1,1,12,100)],"id int, rev int, seq int, amt int")
w = Window.partitionBy("id").orderBy(F.desc("rev"),F.desc("seq"))
events.withColumn("rn",F.row_number().over(w)).filter("rn=1").drop("rn").show()
```

Dòng giữ có rev 2, seq 11 và amt 120. Nếu cùng rev khác giá, cần quy tắc nguồn rõ ràng trước khi dùng seq để phân xử.

</details>

### 7. Shuffle và số partition

Các dòng cùng khóa thường cần về cùng nhóm để tính tổng cuối. Exchange trong kế hoạch vật lý biểu diễn trao đổi dữ liệu. Số partition ảnh hưởng mức song song và chi phí lập lịch. AQE có thể hợp nhất các partition nhỏ khi chạy.

**Bài 7 · Trung bình**

Chia rõ bốn partition theo customer_id rồi xem số dòng từng partition đang có dữ liệu.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
sp = orders.repartition(4,"customer_id")
print(sp.rdd.getNumPartitions())
sp.select(F.spark_partition_id().alias("part")).groupBy("part").count().show()
sp.explain("formatted")
```

Tổng 5 dòng trên tối đa 4 nhóm hiện ra. Có thể có partition rỗng và nhiều khóa vào cùng partition. ID cụ thể phụ thuộc hàm băm.

</details>

### 8. Skew và phân bổ lại

Nếu một khóa chiếm phần lớn dữ liệu, tăng số partition vẫn có thể dồn khóa nóng về một task. Với phép tổng hợp cộng được, có thể tách khóa thành nhóm con rồi cộng lại. Cách này tốn thêm một bước nên cần đo.

**Bài 8 · Trung bình**

Tạo 1000 dòng với 900 thuộc khóa hot. Tính lại tần suất bằng hai tầng.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
skew = spark.range(1000).withColumn("k", F.when(F.col("id")<900,"hot").otherwise("other"))
partial = skew.withColumn("salt",F.col("id")%4).groupBy("k","salt").count()
partial.groupBy("k").agg(F.sum("count").alias("n")).show()
```

hot 900, other 100. Với AVG, phải cộng cả tổng và số lượng từng phần rồi chia. Với COUNT DISTINCT, cùng một giá trị có thể nằm ở nhiều nhóm con.

</details>

### 9. Cache và quản lý bộ nhớ

cache đánh dấu dữ liệu để lưu khi được tính lần đầu. persist cho phép chọn mức lưu. Nếu chỉ dùng một lần, chi phí ghi và giữ cache có thể lớn hơn phần tiết kiệm. Cache mất có thể tính lại nhờ lineage.

**Bài 9 · Trung bình**

Giữ tập paid cho hai action rồi giải phóng. Xem InMemoryTableScan trong kế hoạch khi có.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
recent = orders.filter("status='paid'").cache()
try:
    print(recent.count())
    recent.groupBy("customer_id").sum("amount").explain()
    recent.groupBy("customer_id").sum("amount").show()
finally:
    recent.unpersist()
```

Kết quả khách 10 có 150, 20 có 80, 99 có 20. Spark UI mục Storage giúp xem cache khi ứng dụng còn chạy. Các số liệu lab nhỏ không dùng để kết luận hiệu năng sản xuất.

</details>

### 10. Parquet và partition pruning

Parquet lưu theo cột. Khi partitionBy status, giá trị trạng thái còn được biểu diễn trong đường dẫn. Spark có thể bỏ qua thư mục không phù hợp, và chỉ đọc cột cần trong file. Tránh partition vật lý theo khóa có quá nhiều giá trị.

**Bài 10 · Trung bình**

Ghi ra thư mục tạm, đọc riêng paid và xem kế hoạch.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
from tempfile import TemporaryDirectory
with TemporaryDirectory() as tmp:
    path = tmp+"/orders"
    orders.write.partitionBy("status").parquet(path)
    scan = spark.read.parquet(path).where("status='paid'").select("amount")
    scan.explain("formatted")
    scan.agg(F.sum("amount")).show()
```

Tổng 250. Tìm PartitionFilters và ReadSchema. Phải thực thi action trước khi thoát with vì thư mục sau đó bị dọn. Ví dụ local không phù hợp đường dẫn tạm của driver ở cluster nhiều máy.

</details>

### 11. Schema thay đổi và ghép lô

union ghép theo vị trí, unionByName ghép theo tên. allowMissingColumns=True điền NULL cho cột thiếu. Nếu hai nguồn đổi đơn vị tiền hoặc cùng tên nhưng khác nghĩa, ghép theo tên vẫn sai.

**Bài 11 · Trung bình**

Lô cũ có id và amount. Lô mới đổi thứ tự và bổ sung currency. Gộp mà giữ đúng giá trị.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
left = spark.createDataFrame([(1,100)],"id int, amount int")
right = spark.createDataFrame([(80,2,"VND")],"amount int, id int, currency string")
left.unionByName(right,allowMissingColumns=True).orderBy("id").show()
```

Dòng 1 có amount 100 và currency NULL. Dòng 2 có amount 80 VND. Chỉ điền VND cho dòng cũ khi có cam kết rõ ràng về đơn vị.

</details>

### 12. Ghi đích và tái xử lý

append ghi thêm tệp. overwrite thay phạm vi theo định dạng, cấu hình và API. Tên thư mục theo lô không tự chống phát lại. Dùng phân vùng có phạm vi biết trước, bảng hỗ trợ giao dịch hoặc bước công bố sau kiểm tra.

**Bài 12 · Trung bình**

Trong đường dẫn tạm, ghi cùng dữ liệu hai lần rồi đối chiếu số dòng và khóa riêng.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
import tempfile
with tempfile.TemporaryDirectory() as tmp:
    path = tmp+"/test"
    orders.write.mode("append").parquet(path)
    orders.write.mode("append").parquet(path)
    df = spark.read.parquet(path)
    df.agg(F.count("*"),F.countDistinct("id")).show()
```

10 dòng nhưng chỉ 5 khóa. Nếu chỉ kiểm COUNT DISTINCT, phát lại bị che. Trước khi dùng overwrite phải biết chính xác sẽ thay toàn bảng hay vài partition.

</details>

## Dự án cuối bài

### Xây báo cáo có bản sửa và khách chưa biết

Chạy sau đoạn tạo spark và customers của phần đầu. Có bốn mã đơn. Đơn 1 được sửa tiền. Đơn 2 bị hủy sau khi đã trả. Đơn 3 thiếu khách. Đơn 4 có tiền âm. Cần tách lỗi, giữ phiên bản mới nhất, gán UNKNOWN cho khách thiếu và đối soát tổng.

<details>
<summary>Đoạn chương trình và kết quả cần thấy</summary>

```python
from pyspark.sql import Window
source = spark.createDataFrame([
 (1,1,10,100,"paid"),(1,2,10,120,"paid"),
 (2,1,20,80,"paid"),(2,2,20,80,"cancelled"),
 (3,1,99,50,"paid"),(4,1,20,-10,"paid")
],"id int,rev int,customer_id long,amount long,status string")
w = Window.partitionBy("id").orderBy(F.desc("rev"))
latest = source.withColumn("rn",F.row_number().over(w)).filter("rn=1")
bad = latest.filter("amount IS NULL OR amount < 0")
good = latest.filter("amount >= 0 AND status='paid'")
assert customers.groupBy("customer_id").count().filter("count>1").count()==0
result = (good.join(F.broadcast(customers),"customer_id","left")
          .fillna({"city":"UNKNOWN"}).groupBy("city")
          .agg(F.sum("amount").alias("revenue")))
result.orderBy("city").show()
assert bad.count()==1
assert result.agg(F.sum("revenue")).first()[0]==170
spark.stop()
```

HN có 120, UNKNOWN có 50. Lọc paid trước khi đánh số phiên bản sẽ hồi sinh đơn 2 và đẩy tổng thành 250. Inner join khiến tổng giảm còn 120. Nếu thêm bản cùng mã và phiên bản, kiểm tra xung đột trước khi chọn vì ví dụ giả định mỗi cặp duy nhất.

</details>

**Tự đánh giá.** Mở explain, chỉ ra nơi phải sắp xếp theo khóa, nơi broadcast và nơi tổng hợp. Phân biệt số dòng đầu vào 6, số mã hiện hành 4, số lỗi 1 và số đơn paid hợp lệ 2.

[↑ Mục lục](#mục-lục)

---

[← dbt](./11-dbt.md) · [Danh sách 20 bài](./) · [Data Lake / S3 →](./13-Data-Lake-S3.md)
