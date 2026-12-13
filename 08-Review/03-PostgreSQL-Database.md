# 03 · PostgreSQL & Database

**Ưu tiên 10/10** · Dùng ràng buộc bảo vệ dữ liệu, nạp lại an toàn và đọc kế hoạch truy vấn.

Một lô CSV 10.000 dòng có hai mã trùng và một ngày sai. Nếu nạp thẳng vào bảng chính, bạn khó biết phần nào đã được chấp nhận. Chuyên đề này đi từ cách PostgreSQL tổ chức lưu trữ đến một quy trình nhận lô có kiểm soát.

Dùng PostgreSQL 16. Phần hướng dẫn ban đầu có sẵn lệnh mở psql. Khi sang phần bài tập, mở **phiên mới** trước khi dừng container. Chạy các bài theo thứ tự trong phiên mới đó. Bảng tạm trong các bài không phụ thuộc bảng orders ban đầu.

## Mục lục

- [Nền tảng và ví dụ có hướng dẫn](#nền-tảng-và-ví-dụ-có-hướng-dẫn)
- [Bài tập theo chủ đề](#bài-tập-theo-chủ-đề)
- [Dự án cuối bài](#dự-án-cuối-bài)

1. [Server, database và schema](#1-server-database-và-schema)
2. [Kiểu dữ liệu và độ chính xác](#2-kiểu-dữ-liệu-và-độ-chính-xác)
3. [Khóa và toàn vẹn tham chiếu](#3-khóa-và-toàn-vẹn-tham-chiếu)
4. [Quan hệ một nhiều và hành vi khi xóa](#4-quan-hệ-một-nhiều-và-hành-vi-khi-xóa)
5. [View và materialized view](#5-view-và-materialized-view)
6. [COPY và bảng tiếp nhận dữ liệu](#6-copy-và-bảng-tiếp-nhận-dữ-liệu)
7. [MVCC và mức cô lập](#7-mvcc-và-mức-cô-lập)
8. [Khóa và phát hiện phiên chờ](#8-khóa-và-phát-hiện-phiên-chờ)
9. [Bộ lập kế hoạch và thống kê](#9-bộ-lập-kế-hoạch-và-thống-kê)
10. [Phân vùng theo thời gian](#10-phân-vùng-theo-thời-gian)
11. [WAL, sao lưu và phục hồi](#11-wal-sao-lưu-và-phục-hồi)
12. [Quyền, kết nối và vận hành](#12-quyền-kết-nối-và-vận-hành)

## Nền tảng và ví dụ có hướng dẫn

### Từ bảng tới giao dịch

Một PostgreSQL server chứa nhiều database. Trong mỗi database, schema nhóm các đối tượng như bảng, view và hàm. Dùng tên đầy đủ như `sales.orders` khi có nhiều schema.

| Thành phần | Khi thiết kế pipeline |
|---|---|
| Khóa chính, khóa ngoại | PRIMARY KEY định danh duy nhất và cấm NULL. FOREIGN KEY kiểm tra tham chiếu. Thêm NOT NULL nếu bắt buộc có cha. |
| Kiểu và ràng buộc | NUMERIC cho tiền chính xác, TIMESTAMPTZ cho thời điểm, DATE cho ngày nghiệp vụ. CHECK có thể cho qua NULL nên kết hợp NOT NULL. |
| Transaction | BEGIN mở giao dịch, COMMIT công bố, ROLLBACK hủy thay đổi. ACID gồm nguyên tử, nhất quán, cô lập và bền vững. |
| MVCC và khóa | Ở Read Committed, hai SELECT liên tiếp có thể thấy dữ liệu khác nhau sau khi phiên khác commit. Hai phiên sửa cùng dòng có thể phải chờ. |
| Index | B-tree phù hợp so sánh bằng, khoảng và sắp xếp. Mỗi index tốn dung lượng và công cập nhật. Ưu tiên theo mẫu truy vấn. |

### Thực hành · Nạp một đơn qua nhiều phiên bản

Cần Docker và Bash. Nếu có PostgreSQL 16 và psql, dùng một database thực hành riêng và bỏ qua khối Docker. Các bảng TEMP chỉ sống trong phiên hiện tại.

```bash
docker run -d --rm --name review-pg16 -e POSTGRES_PASSWORD=lab_only postgres:16
until docker exec review-pg16 pg_isready -h 127.0.0.1 -U postgres; do sleep 2; done
docker exec -it review-pg16 psql -U postgres
```

Trong cùng cửa sổ psql, chạy lần lượt.

```sql
CREATE TEMP TABLE buyers(id int PRIMARY KEY);
INSERT INTO buyers VALUES (1),(2);
CREATE TEMP TABLE orders(
  id bigint PRIMARY KEY,
  buyer_id int NOT NULL REFERENCES buyers(id),
  amount numeric(12,2) NOT NULL CHECK (amount >= 0),
  rev int NOT NULL
);
INSERT INTO orders VALUES (101,1,100,1);
BEGIN;
UPDATE orders SET amount = 999 WHERE id = 101;
SELECT amount FROM orders;
ROLLBACK;
SELECT amount FROM orders;
```

Bạn thấy 999 rồi 100. Tiếp theo chạy khối dưới **hai lần**.

```sql
INSERT INTO orders AS old (id,buyer_id,amount,rev)
VALUES (101,1,120,2),(102,2,80,1)
ON CONFLICT (id) DO UPDATE
SET amount = EXCLUDED.amount, buyer_id = EXCLUDED.buyer_id, rev = EXCLUDED.rev
WHERE EXCLUDED.rev > old.rev;
SELECT COUNT(*), SUM(amount) FROM orders;
```

Cả hai lần có 2 đơn, tổng 200. `EXCLUDED` là dòng đề xuất ghi. Đổi riêng đơn 101 thành giá 90, phiên bản 1 rồi chạy lại. Điều kiện phiên bản chặn dữ liệu cũ. Nếu cùng mã xuất hiện nhiều lần trong **một** lệnh upsert, hãy chọn một bản mới nhất mỗi mã ở staging trước.

### Đọc kế hoạch truy vấn

```sql
INSERT INTO orders
SELECT n, CASE WHEN n % 100 = 0 THEN 2 ELSE 1 END, 10, 1
FROM generate_series(1000,50999) AS t(n);
ANALYZE orders;
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM orders WHERE buyer_id = 2 AND id >= 50000;
CREATE INDEX ON orders(buyer_id, id);
ANALYZE orders;
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM orders WHERE buyer_id = 2 AND id >= 50000;
```

Cả hai truy vấn trả **10 dòng**. So sánh loại scan, số dòng ước tính và thực, dòng bị loại và số block truy cập. Index ghép cho phép giới hạn theo khách trước rồi theo khoảng mã. Có thể PostgreSQL đã dùng khóa chính ở lần đầu. Không kết luận chỉ từ thời gian một lần chạy do cache. EXPLAIN ANALYZE thực sự chạy câu lệnh.

**Thử gây lỗi.** Chèn `(103,99,20,1)` để thấy lỗi khóa ngoại, sau đó thử `(103,1,-20,1)` để thấy lỗi CHECK. Trong giao dịch bị lỗi, cần ROLLBACK trước khi tiếp tục.

Thoát bằng `\q` rồi chạy `docker stop review-pg16` nếu dùng container trên. Với lô lớn, có thể dùng `\copy` từ máy chạy psql vào staging, kiểm tra rồi upsert theo giao dịch. VACUUM giúp tái sử dụng chỗ của phiên bản cũ, ANALYZE cập nhật thống kê cho bộ lập kế hoạch.

[INSERT và ON CONFLICT](https://www.postgresql.org/docs/16/sql-insert.html) · [Đọc EXPLAIN](https://www.postgresql.org/docs/16/using-explain.html)

## Bài tập theo chủ đề

### 1. Server, database và schema

Một tiến trình server phục vụ nhiều kết nối. Một kết nối thường làm việc với một database. Bên trong database, schema cho phép nhiều bảng cùng tên. Khi không ghi schema, search_path quyết định nơi tìm đối tượng. Bảng tạm của phiên có thể che tên bảng thường.

**Bài 1 · Đơn giản**

Xác định database, vai trò hiện hành, phiên bản và đường tìm schema trước khi nạp.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
SELECT current_database(),current_user,current_schema(),version();
SHOW search_path;
SELECT pg_backend_pid();
```

Trong container mẫu thường có database postgres và user postgres. Hai cửa sổ kết nối riêng có PID khác nhau. Khi job ghi nhầm bảng, đối chiếu các thông tin này với phiên truy vấn báo cáo.

</details>

### 2. Kiểu dữ liệu và độ chính xác

bigint dùng cho mã số lớn, text giữ mã có số 0 đầu, numeric(p,s) giới hạn tổng chữ số p và chữ số thập phân s. timestamptz lưu thời điểm, date lưu ngày nghiệp vụ. JSONB lưu cấu trúc biến đổi nhưng thuộc tính hay lọc cần kiểu rõ ràng.

**Bài 2 · Đơn giản**

Kiểm chứng việc làm tròn numeric và khác biệt giữa trích xuất JSON và văn bản.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
SELECT '001'::text AS code, 12.345::numeric(8,2) AS price,
       '{"qty":3}'::jsonb -> 'qty' AS json_value,
       pg_typeof('{"qty":3}'::jsonb ->> 'qty') AS extracted;
```

Nhận mã 001, giá 12.35, giá trị JSON 3 và kiểu text. Dùng toán tử ->> rồi ép kiểu sau khi kiểm tra cấu trúc nếu cần tính tổng.

</details>

### 3. Khóa và toàn vẹn tham chiếu

Khóa tự sinh tiện để nối, nhưng cùng mã đơn có thể xuất hiện ở nhiều hệ nguồn. Khóa tự sinh không tự chặn nạp lại cùng đơn. Đặt UNIQUE theo đúng khóa nghiệp vụ. Mặc định UNIQUE có thể chấp nhận nhiều NULL.

**Bài 3 · Đơn giản**

Tạo bảng đơn có khóa tự sinh và cặp mã nguồn duy nhất. Cho hai hệ cùng dùng mã A.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
CREATE TEMP TABLE sales3(
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 src text NOT NULL, code text NOT NULL,
 amount numeric(12,2) NOT NULL CHECK(amount>=0),
 UNIQUE(src,code)
);
INSERT INTO sales3(src,code,amount) VALUES ('shop','A',100),('app','A',90);
SELECT src,code,amount FROM sales3 ORDER BY src;
```

Có hai dòng hợp lệ. Thử thêm shop,A lần nữa sẽ bị chặn bởi UNIQUE. Giá trị identity có thể có khoảng trống sau lần ghi lỗi hoặc rollback, không dùng sự liên tiếp của id để kiểm tra đủ dữ liệu.

</details>

### 4. Quan hệ một nhiều và hành vi khi xóa

Khóa ngoại kiểm tra bản ghi cha. ON DELETE RESTRICT chặn xóa khi còn con, CASCADE xóa cả con, SET NULL cần cột cho phép NULL. PostgreSQL không tự tạo index ở phía cột tham chiếu chỉ vì khai báo FK.

**Bài 4 · Đơn giản**

Gắn một dòng chi tiết cho đơn shop A và kiểm tra không còn chi tiết mồ côi.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
CREATE TEMP TABLE lines3(
 sale_id bigint NOT NULL REFERENCES sales3(id) ON DELETE RESTRICT,
 line_no int,qty int NOT NULL CHECK(qty>0),PRIMARY KEY(sale_id,line_no)
);
INSERT INTO lines3 SELECT id,1,2 FROM sales3 WHERE src='shop' AND code='A';
SELECT COUNT(*) FROM lines3 l LEFT JOIN sales3 s ON s.id=l.sale_id WHERE s.id IS NULL;
```

Kết quả 0. Khóa chính ghép đã có sale_id ở đầu nên việc tìm chi tiết theo mã cha có thể dùng index này. Với dữ liệu tài chính, đánh dấu hủy thường dễ truy vết hơn xóa dây chuyền.

</details>

### 5. View và materialized view

View thường lưu câu truy vấn. Materialized view lưu kết quả vật lý và cần refresh. Bảng TEMP chỉ thuộc phiên. Dữ liệu staging cần phục hồi qua kết nối mới phải dùng nơi lưu phù hợp.

**Bài 5 · Đơn giản**

Tạo view theo nguồn rồi thử thêm một đơn trong giao dịch. Đọc trước và sau rollback.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
CREATE TEMP VIEW totals3 AS SELECT src,SUM(amount) AS total FROM sales3 GROUP BY src;
BEGIN;
INSERT INTO sales3(src,code,amount) VALUES ('shop','B',50);
SELECT total FROM totals3 WHERE src='shop';
ROLLBACK;
SELECT total FROM totals3 WHERE src='shop';
```

Nhận 150 rồi 100. Khi dùng materialized view cho báo cáo, lưu lần refresh cuối và so với mốc nguồn đã nạp để tránh nhầm báo cáo cũ.

</details>

### 6. COPY và bảng tiếp nhận dữ liệu

COPY FROM đường dẫn được PostgreSQL server đọc. Lệnh psql \copy đọc từ máy chạy psql. Trong docker exec, psql ở trong container. Nạp thô vào cột text giúp kiểm tra lỗi nghiệp vụ trước khi ép kiểu. CSV hỏng cấu trúc vẫn có thể làm COPY thất bại.

**Bài 6 · Trung bình**

Trong psql, dán cả khối để nạp ba dòng từ stdin và chọn dòng không phải tiền nguyên.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
CREATE TEMP TABLE raw3(code text, money_text text);
COPY raw3 FROM STDIN WITH (FORMAT csv,HEADER true);
code,money_text
B,40
C,abc
D,80
\.
SELECT code FROM raw3 WHERE money_text IS NULL OR NOT (money_text ~ '^[0-9]+$');
```

Chỉ C. Dòng gạch chéo ngược kèm dấu chấm kết thúc dữ liệu psql. Nên đặt mã lô và số dòng nếu cần truy ngược lỗi tới tệp.

</details>

### 7. MVCC và mức cô lập

Mỗi lần UPDATE tạo phiên bản dòng mới. Snapshot quyết định phiên bản nào được đọc. Read Committed lấy snapshot theo lệnh. Repeatable Read giữ snapshot ổn định từ lần truy cập dữ liệu đầu tiên. Serializable có thể hủy một giao dịch để bảo toàn kết quả tuần tự.

**Bài 7 · Trung bình**

Đọc mức cô lập bên trong và bên ngoài giao dịch đặt riêng Repeatable Read.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
SHOW transaction_isolation;
BEGIN ISOLATION LEVEL REPEATABLE READ;
SHOW transaction_isolation;
SELECT COUNT(*) FROM sales3;
COMMIT;
SHOW transaction_isolation;
```

Phiên mặc định thường trả read committed, repeatable read, rồi read committed. Để kiểm chứng đồng thời cần bảng thường dùng chung. Không dùng bảng TEMP cho phép thử hai phiên.

</details>

### 8. Khóa và phát hiện phiên chờ

Hai UPDATE cùng dòng có thể phải chờ nhau. Deadlock là vòng chờ, khác với một giao dịch chậm đơn thuần. Giữ giao dịch ngắn, thu khóa cùng thứ tự và tránh chờ API bên trong transaction.

**Bài 8 · Trung bình**

Tìm phiên bị chặn trong database hiện tại và liệt kê các PID gây chặn.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
SELECT pid,state,wait_event_type,wait_event,pg_blocking_pids(pid) AS blockers
FROM pg_stat_activity
WHERE datname=current_database() AND cardinality(pg_blocking_pids(pid))>0;
```

Phòng lab rảnh thường trả 0 dòng. Một session idle in transaction vẫn có thể giữ khóa. Kiểm tra chủ sở hữu và công việc trước khi can thiệp.

</details>

### 9. Bộ lập kế hoạch và thống kê

Planner ước tính số dòng từ thống kê. Khi mới nạp lượng lớn, ANALYZE cung cấp phân bố mới. VACUUM giúp tái sử dụng chỗ từ phiên bản đã chết khi không còn snapshot cần chúng. Autovacuum không chăm sóc bảng TEMP của phiên như bảng thường.

**Bài 9 · Trung bình**

Xem độ chọn lọc của src và lý do có thể xuất hiện Seq Scan trên bảng có UNIQUE.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
ANALYZE sales3;
EXPLAIN (ANALYZE,BUFFERS) SELECT amount FROM sales3 WHERE src='shop' AND code='A';
SELECT pg_size_pretty(pg_total_relation_size('sales3')) AS total_size;
```

Một dòng trả về. Với hai dòng, đọc tuần tự có thể rẻ hơn đi qua index. Chi phí ước tính trong plan không phải mili giây đo được.

</details>

### 10. Phân vùng theo thời gian

Phân vùng tách vật lý dữ liệu của một bảng logic. Khoảng RANGE gồm đầu và loại cuối. Điều kiện trên cột phân vùng giúp loại phân vùng. Khóa duy nhất ở bảng cha phân vùng cần bao gồm cột phân vùng.

**Bài 10 · Trung bình**

Tạo hai phân vùng tháng và kiểm tra ngày 01 tháng 2 thuộc bảng con nào.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
CREATE TEMP TABLE fact3(d date,code text,PRIMARY KEY(d,code)) PARTITION BY RANGE(d);
CREATE TEMP TABLE f_jan3 PARTITION OF fact3 FOR VALUES FROM ('2026-01-01') TO ('2026-02-01');
CREATE TEMP TABLE f_feb3 PARTITION OF fact3 FOR VALUES FROM ('2026-02-01') TO ('2026-03-01');
INSERT INTO fact3 VALUES ('2026-01-31','A'),('2026-02-01','B');
SELECT d,tableoid::regclass FROM fact3 ORDER BY d;
```

A vào f_jan3 và B vào f_feb3. Dòng tháng 3 sẽ lỗi nếu chưa có phân vùng phù hợp. Hãy lập lịch tạo phân vùng trước ngày chuyển tháng.

</details>

### 11. WAL, sao lưu và phục hồi

WAL ghi thay đổi để phục hồi khi lỗi và phục vụ replication. Replica có thể nhận cả thao tác xóa nhầm. Bản sao lưu logic từ pg_dump phù hợp phục hồi đối tượng, còn phục hồi tới thời điểm cần chiến lược base backup và lưu WAL liên tục.

**Bài 11 · Trung bình**

Trong terminal Bash, tạo bản dump định dạng custom của database lab rồi đọc danh mục mà không phục hồi đè.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
docker exec review-pg16 pg_dump -U postgres -Fc postgres > review3.dump
docker exec -i review-pg16 pg_restore -l < review3.dump
```

Các bảng TEMP của phiên khác không có trong bản dump. Để thử khôi phục thật cần dữ liệu thường và database đích riêng. Đo thời gian phục hồi thực tế, đối chiếu RTO và giới hạn mất dữ liệu RPO.

</details>

### 12. Quyền, kết nối và vận hành

Role đăng nhập cần kết nối database, quyền USAGE trên schema và quyền trên bảng. Quyền mặc định của đối tượng tạo sau phụ thuộc role tạo chúng. Mỗi kết nối tốn tài nguyên, dùng pool và đặt giới hạn thay vì mở một kết nối trên mỗi dòng.

**Bài 12 · Trung bình**

Kiểm tra quyền đọc và ghi của phiên hiện tại đối với bảng thử.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
SELECT current_user,has_table_privilege(current_user,'sales3','SELECT') AS can_read,
       has_table_privilege(current_user,'sales3','INSERT') AS can_load;
SHOW max_connections;
```

Chủ bảng có cả hai quyền. Role báo cáo thường chỉ cần đọc view được duyệt. Khi phát hành kiểm tra bằng chính role chạy job, vì thử bằng quản trị viên có thể che lỗi thiếu quyền.

</details>

## Dự án cuối bài

### Nạp tệp có bản sai và bản sửa muộn

Chạy trong phiên PostgreSQL mới. Nguồn có mã đơn, phiên bản, tiền dạng chuỗi. Hãy phân loại dòng lỗi, lấy bản mới nhất hợp lệ và nạp lại mà không thay đổi kết quả. Quy ước cùng mã và phiên bản trong lô phải có cùng nội dung.

```sql
CREATE TEMP TABLE inbound3(seq int PRIMARY KEY,code text,rev int,val text);
INSERT INTO inbound3 VALUES
 (1,'A',1,'100'),(2,'B',1,'abc'),(3,'A',2,'120'),
 (4,'C',1,'80'),(5,'A',1,'100'),(6,'B',2,'50');
CREATE TEMP TABLE target3(code text PRIMARY KEY,rev int NOT NULL,amount int NOT NULL);
```

<details>
<summary>Đáp án có giao dịch và phép thử</summary>

```sql
CREATE TEMP VIEW checked3 AS
SELECT seq,code,rev,
       CASE WHEN val ~ '^[0-9]{1,9}$' THEN val::integer END AS amount
FROM inbound3;
SELECT seq,code FROM checked3 WHERE amount IS NULL;
SELECT code,rev FROM checked3 WHERE amount IS NOT NULL
GROUP BY code,rev HAVING COUNT(DISTINCT amount)>1;
```

Dòng 2 bị loại. Truy vấn kiểm tra xung đột phải rỗng trước khi tiếp tục. Trong job tự động, đặt điều kiện dừng khi phát hiện xung đột.

```sql
BEGIN;
WITH recent AS (
 SELECT DISTINCT ON (code) code,rev,amount FROM checked3
 WHERE amount IS NOT NULL ORDER BY code,rev DESC,seq DESC
)
INSERT INTO target3 AS t SELECT code,rev,amount FROM recent
ON CONFLICT(code) DO UPDATE SET rev=EXCLUDED.rev,amount=EXCLUDED.amount
WHERE t.rev<EXCLUDED.rev;
SELECT COUNT(*),SUM(amount) FROM target3;
COMMIT;
```

DISTINCT ON là cú pháp PostgreSQL chọn dòng đầu theo ORDER BY trong từng nhóm. Chạy lại đoạn BEGIN tới COMMIT. Cả hai lần có 3 đơn tổng 250. A là 120, B là 50 và C là 80. Thêm bản C phiên bản 2 giá 90 sẽ nâng tổng thành 260.

</details>

**Tự đánh giá.** Nêu được khác biệt giữa khóa tự sinh và khóa chống trùng, giữa COPY và lệnh của psql, giữa ANALYZE và VACUUM. Thử giải thích cho đồng nghiệp vì sao chỉ có replica chưa đủ để phục hồi sau khi xóa nhầm.

[PostgreSQL 16 về nạp hàng loạt](https://www.postgresql.org/docs/16/populate.html) · [Phân vùng](https://www.postgresql.org/docs/16/ddl-partitioning.html) · [Phục hồi](https://www.postgresql.org/docs/16/backup.html)

[↑ Mục lục](#mục-lục)

---

[← Python](./02-Python.md) · [Danh sách 20 bài](./) · [Data Modeling →](./04-Data-Modeling.md)
