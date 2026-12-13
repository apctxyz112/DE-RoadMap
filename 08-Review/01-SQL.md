# 01 · SQL cho Data Engineer

**Ưu tiên 10/10** · PostgreSQL 16 · 18 chuyên đề, bài tập từ đơn giản đến trung bình và một dự án cuối bài.

Bạn nhận được hai báo cáo. Báo cáo bán hàng ghi **450 nghìn đồng**, báo cáo theo sản phẩm ghi **550 nghìn đồng**. Cả hai câu SQL chạy thành công. Làm thế nào xác định báo cáo nào sai, sai ở bước nào và làm sao ngăn lỗi tái diễn? Đây là câu hỏi xuyên suốt tài liệu.

## Mục lục

- [Chuẩn bị môi trường và dữ liệu](#chuẩn-bị-môi-trường-và-dữ-liệu)
- [Nền tảng trước khi học SQL nâng cao](#nền-tảng-trước-khi-học-sql-nâng-cao)

1. [CTE và Recursive CTE](#1-cte-và-recursive-cte)
2. [Window Functions và khung cửa sổ](#2-window-functions-và-khung-cửa-sổ)
3. [ROW_NUMBER, RANK, DENSE_RANK và NTILE](#3-row_number-rank-dense_rank-và-ntile)
4. [LAG, LEAD và so sánh các kỳ](#4-lag-lead-và-so-sánh-các-kỳ)
5. [Tổng lũy kế và trung bình trượt](#5-tổng-lũy-kế-và-trung-bình-trượt)
6. [ROLLUP, CUBE và GROUPING SETS](#6-rollup-cube-và-grouping-sets)
7. [Chọn subquery, CTE hay JOIN](#7-chọn-subquery-cte-hay-join)
8. [EXISTS, IN và cách tìm dữ liệu thiếu](#8-exists-in-và-cách-tìm-dữ-liệu-thiếu)
9. [MERGE, UPSERT và nạp tăng dần](#9-merge-upsert-và-nạp-tăng-dần)
10. [Khử trùng và chọn phiên bản đúng](#10-khử-trùng-và-chọn-phiên-bản-đúng)
11. [NULL và logic ba giá trị](#11-null-và-logic-ba-giá-trị)
12. [Ngày, giờ và múi giờ](#12-ngày-giờ-và-múi-giờ)
13. [CDC và phát hiện thay đổi](#13-cdc-và-phát-hiện-thay-đổi)
14. [Lưu lịch sử với SCD](#14-lưu-lịch-sử-với-scd)
15. [Xây pipeline ETL và ELT bằng SQL](#15-xây-pipeline-etl-và-elt-bằng-sql)
16. [Tối ưu truy vấn](#16-tối-ưu-truy-vấn)
17. [Index và cách đọc execution plan](#17-index-và-cách-đọc-execution-plan)
18. [Transaction, lock và isolation level](#18-transaction-lock-và-isolation-level)

- [Dự án cuối bài](#dự-án-cuối-bài)
- [Tự đánh giá](#tự-đánh-giá)

**Cách học.** Chạy phần chuẩn bị một lần. Đọc ví dụ, che kết quả, tự viết câu trả lời rồi mới mở gợi ý. Nếu kết quả sai, kiểm tra số dòng và khóa sau mỗi phép nối. Bạn có thể chia làm bốn buổi theo các nhóm 1–5, 6–9, 10–14 và 15–18. Mỗi buổi mới hãy tạo lại dữ liệu mẫu.

## Chuẩn bị môi trường và dữ liệu

### Chạy ngay trong Codespaces hoặc Bash

Nếu đã có PostgreSQL 16, mở một phiên SQL riêng trong database thực hành. Nếu chưa có, cần Docker. Dán lệnh sau trong terminal. Không cần tải tệp dữ liệu hay chạy dự án khác.

```bash
docker run --name review-sql16 --rm -d -e POSTGRES_PASSWORD=lab_only postgres:16
docker exec review-sql16 pg_isready -h 127.0.0.1 -U postgres
```

Chờ kết quả `accepting connections`, chạy lại lệnh pg_isready nếu cần. Kết nối bằng lệnh dưới. Không cần mở cổng trên Windows.

```bash
docker exec -it review-sql16 psql -X -U postgres -d postgres
```

Dán các khối SQL trong **cùng một phiên**. Các bảng TEMP biến mất khi ngắt kết nối. Nếu muốn làm lại từ đầu, thoát psql bằng `\q`, kết nối lại rồi chạy khối khởi tạo. Nếu một giao dịch lỗi, chạy `ROLLBACK;` trước khi tiếp tục. Kết thúc buổi học, thoát psql và chạy `docker stop review-sql16` nếu dùng container này.

### Mô hình cửa hàng

| Bảng | Một dòng đại diện cho | Khóa | Điều dễ nhầm |
|---|---|---|---|
| customers | Một khách hàng | customer_id | Khách có thể chưa có đơn |
| orders | Một đơn ở trạng thái hiện tại | order_id | Số tiền là của cả đơn |
| items | Một dòng hàng | order_id, line_no | Một đơn có nhiều dòng |
| arrivals | Một lần nhận bản cập nhật | event_id | Cùng đơn có thể được gửi nhiều lần |
| calendar_days | Một ngày báo cáo | d | Có cả ngày không bán hàng |

Quy ước tiền tính theo **nghìn đồng**, ngày đặt là ngày địa phương. Doanh thu là tiền của đơn hiện đang `paid`, tính theo ngày đặt. Đơn hủy có giá niêm yết để phân tích nhưng đóng góp 0 vào doanh thu. Không có hoàn tiền một phần trong dữ liệu này.

```sql
CREATE TEMP TABLE customers (
  customer_id integer PRIMARY KEY,
  name text NOT NULL,
  region text NOT NULL,
  referrer_id integer REFERENCES customers(customer_id)
);
INSERT INTO customers VALUES
 (1,'An','Bắc',NULL), (2,'Bình','Nam',1),
 (3,'Chi','Bắc',1), (4,'Dũng','Nam',2), (5,'Hà','Trung',NULL);

CREATE TEMP TABLE orders (
  order_id integer PRIMARY KEY,
  customer_id integer NOT NULL REFERENCES customers(customer_id),
  d date NOT NULL,
  channel text NOT NULL,
  status text NOT NULL CHECK (status IN ('paid','cancelled')),
  amount integer NOT NULL CHECK (amount >= 0)
);
INSERT INTO orders VALUES
 (101,1,'2026-01-01','web','paid',100),
 (102,2,'2026-01-01','app','paid',80),
 (103,1,'2026-01-02','app','paid',50),
 (104,3,'2026-01-02','web','cancelled',70),
 (105,3,'2026-01-04','app','paid',80),
 (106,1,'2026-01-04','web','paid',100),
 (107,2,'2026-01-05','web','paid',40),
 (108,4,'2026-01-05','app','cancelled',90),
 (109,1,'2026-01-06','web','cancelled',120);

CREATE TEMP TABLE items (
  order_id integer REFERENCES orders(order_id),
  line_no integer,
  product text NOT NULL,
  qty integer NOT NULL CHECK (qty > 0),
  price integer NOT NULL CHECK (price >= 0),
  PRIMARY KEY(order_id,line_no)
);
INSERT INTO items VALUES
 (101,1,'Bút',2,20),(101,2,'Sổ',1,60),(102,1,'Sổ',1,80),
 (103,1,'Bút',5,10),(104,1,'Sổ',1,70),(105,1,'Sổ',1,80),
 (106,1,'Cặp',1,100),(107,1,'Bút',2,20),(108,1,'Sổ',1,90),
 (109,1,'Cặp',1,120);

CREATE TEMP TABLE arrivals (
  event_id integer PRIMARY KEY, order_id integer NOT NULL,
  rev integer NOT NULL, amount integer, status text
);
INSERT INTO arrivals VALUES
 (1,101,1,100,'paid'), (2,102,1,80,'paid'),
 (3,101,2,120,'paid'), (4,101,2,120,'paid'),
 (5,102,2,80,'cancelled'), (6,103,1,50,'paid'),
 (7,101,1,100,'paid');

CREATE TEMP TABLE calendar_days (d date PRIMARY KEY);
INSERT INTO calendar_days VALUES
 ('2026-01-01'),('2026-01-02'),('2026-01-03'),
 ('2026-01-04'),('2026-01-05'),('2026-01-06');

CREATE TEMP VIEW paid AS
SELECT order_id,customer_id,d,channel,amount FROM orders WHERE status='paid';

CREATE TEMP VIEW daily AS
SELECT c.d, COUNT(p.order_id) AS n, COALESCE(SUM(p.amount),0) AS revenue
FROM calendar_days c LEFT JOIN paid p ON p.d=c.d GROUP BY c.d;

SELECT d,n,revenue FROM daily ORDER BY d;
```

| Ngày tháng 1 | Số đơn paid | Doanh thu |
|---|---:|---:|
| 01 | 2 | 180 |
| 02 | 1 | 50 |
| 03 | 0 | 0 |
| 04 | 2 | 180 |
| 05 | 1 | 40 |
| 06 | 0 | 0 |
| **Tổng** | **6** | **450** |

`paid` và `daily` là view thường. Khi gọi view, hệ quản trị thực thi định nghĩa trên dữ liệu hiện hành. `arrivals` là luồng giả lập độc lập để học cập nhật, chưa áp vào orders. Trong luồng này event_id tăng theo thứ tự nhận còn rev tăng theo phiên bản tại nguồn. Một bản cũ có thể đến sau.

## Nền tảng trước khi học SQL nâng cao

### Đọc một truy vấn theo thứ tự logic

```sql
SELECT customer_id, COUNT(*) AS n, SUM(amount) AS revenue
FROM orders
WHERE status='paid'
GROUP BY customer_id
HAVING SUM(amount) >= 100
ORDER BY revenue DESC, customer_id
LIMIT 2;
```

| Bước | Việc xảy ra | Còn lại |
|---|---|---|
| FROM, JOIN, ON | Lấy tập nguồn, ghép các dòng khớp nếu có | 9 đơn |
| WHERE | Giữ từng dòng đã thanh toán | 6 đơn |
| GROUP BY | Gom theo khách | 3 nhóm |
| HAVING | Bỏ nhóm dưới 100 | 2 nhóm |
| SELECT | Tính các cột đầu ra | An có 3 đơn, Bình có 2 |
| ORDER BY, LIMIT | Sắp xếp rồi lấy tối đa 2 | (1,3,250), (2,2,120) |

Đây là thứ tự để suy luận kết quả. Bộ tối ưu có thể thực thi khác nếu vẫn đảm bảo ý nghĩa. Alias `revenue` dùng được ở ORDER BY. Muốn lọc trên kết quả hàm cửa sổ ở PostgreSQL 16, đưa kết quả đó vào truy vấn con rồi lọc bên ngoài.

### Những lệnh cần dùng thành thạo

| Nhu cầu | Cú pháp hoặc quyết định |
|---|---|
| Tạo và sửa cấu trúc | CREATE TABLE, ALTER TABLE, DROP TABLE. Kiểm tra đúng database, schema và phạm vi trước khi thay đổi. |
| Ghi dữ liệu | INSERT thêm dòng. UPDATE thay giá trị. DELETE bỏ dòng. Kiểm thử WHERE bằng SELECT trước khi sửa. |
| Kiểu dữ liệu | integer/bigint cho số nguyên, numeric cho số thập phân chính xác, date cho ngày, timestamptz cho thời điểm. CAST chuyển kiểu. |
| Lọc và phân loại | AND được xét trước OR. Dùng ngoặc khi kết hợp. BETWEEN gồm hai đầu. LIKE dùng % cho chuỗi bất kỳ và _ cho một ký tự. |
| Ghép dọc | UNION ALL giữ mọi dòng. UNION khử dòng trùng trên tất cả cột đầu ra. Hai phía cần cùng số cột, kiểu tương thích. |
| So sánh hai tập | INTERSECT lấy phần chung. EXCEPT lấy các dòng bên trái không có bên phải. Mặc định loại bản sao. |
| Phân quyền | GRANT và REVOKE quản lý quyền. Tách role chỉ đọc báo cáo và role nạp dữ liệu. |

### Phép nối và sai số 100

| Loại nối | Với customers bên trái, orders bên phải |
|---|---|
| INNER JOIN | 9 dòng có cả đơn và khách |
| LEFT JOIN | 10 dòng vì còn giữ Hà chưa mua |
| RIGHT JOIN | 9 dòng vì giữ tất cả đơn và mọi khóa khách đều hợp lệ |
| FULL OUTER JOIN | 10 dòng vì giữ cả hai phía |
| CROSS JOIN | 5 × 9 = 45 cặp, thích hợp khi thật sự cần mọi tổ hợp |
| SELF JOIN | Nối customers với chính nó để tìm người giới thiệu |

```sql
SELECT COUNT(*) AS joined_rows, SUM(p.amount) AS wrong_total,
       SUM(DISTINCT p.amount) AS also_wrong,
       SUM(i.qty*i.price) AS correct_total
FROM paid p JOIN items i ON i.order_id=p.order_id;
```

Kết quả là **7 dòng, 550, 270, 450**. Đơn 101 có hai sản phẩm, khiến 100 bị cộng hai lần. SUM DISTINCT chỉ cộng 100, 80, 50 và 40 mỗi giá trị một lần, làm mất hai giao dịch hợp lệ. Muốn đối chiếu từng đơn, gom chi tiết về cùng độ chi tiết với orders.

```sql
WITH by_order AS (
  SELECT order_id,SUM(qty*price) AS line_total
  FROM items GROUP BY order_id
)
SELECT p.order_id,p.amount,b.line_total
FROM paid p LEFT JOIN by_order b ON b.order_id=p.order_id
WHERE b.line_total IS NULL OR p.amount<>b.line_total;
```

Kỳ vọng 0 dòng sai lệch. Nếu thiếu toàn bộ chi tiết, LEFT JOIN và nhánh IS NULL giúp giữ lại lỗi.

### Khởi động · Khách chưa thanh toán

Viết báo cáo **mỗi khách một dòng** gồm số đơn paid, doanh thu và giá trị trung bình. Giữ cả khách chỉ có đơn hủy và khách chưa hề mua.

<details>
<summary>Lời giải và kết quả</summary>

```sql
SELECT c.customer_id,c.name,COUNT(o.order_id) AS n,
       COALESCE(SUM(o.amount),0) AS revenue,
       ROUND(AVG(o.amount),2) AS avg_paid
FROM customers c LEFT JOIN orders o
  ON o.customer_id=c.customer_id AND o.status='paid'
GROUP BY c.customer_id,c.name ORDER BY c.customer_id;
```

| Khách | Đơn | Tiền | Trung bình |
|---|---:|---:|---:|
| An | 3 | 250 | 83,33 |
| Bình | 2 | 120 | 60 |
| Chi | 1 | 80 | 80 |
| Dũng | 0 | 0 | NULL |
| Hà | 0 | 0 | NULL |

COUNT(*) sẽ đếm cả dòng trống do LEFT JOIN tạo. Chuyển điều kiện paid xuống WHERE làm Dũng và Hà biến mất. Với khách chưa có giao dịch, trung bình chưa xác định nên giữ NULL.

</details>

## 1. CTE và Recursive CTE

### Tách bài toán thành các bước có tên

Common Table Expression (CTE) là kết quả trung gian đặt tên bằng WITH, có phạm vi trong một câu lệnh. CTE sau có thể dùng CTE trước. Ví dụ, muốn tìm khách có tổng tiền cao hơn trung bình **các khách đã trả tiền**, phải tính tổng từng khách rồi mới tính trung bình các tổng.

```sql
WITH spend AS (
  SELECT customer_id,SUM(amount) AS total FROM paid GROUP BY customer_id
), benchmark AS (
  SELECT AVG(total) AS avg_total FROM spend
)
SELECT s.customer_id,s.total,b.avg_total
FROM spend s CROSS JOIN benchmark b WHERE s.total>b.avg_total;
```

Ba tổng là 250, 120, 80. Ngưỡng là 150. Chỉ khách 1 vượt ngưỡng. CROSS JOIN an toàn vì benchmark có đúng một dòng. Nếu dùng AVG(amount) trực tiếp thì ngưỡng thành 75, đang đo giá trị trung bình mỗi đơn.

| Công cụ | Phạm vi | Khi chọn |
|---|---|---|
| Truy vấn con | Vị trí biểu thức trong câu SQL | Một điều kiện ngắn |
| CTE | Một câu lệnh | Nhiều bước cần gọi tên hoặc đệ quy |
| Bảng tạm | Phiên hoặc giao dịch tùy khai báo | Dùng lại qua nhiều lệnh, có thể thêm index |
| View | Định nghĩa có tên trong schema | Nhiều báo cáo dùng chung một quy tắc |

PostgreSQL có thể gộp CTE đọc thuần vào truy vấn cha hoặc tạo kết quả trung gian. Kiểm tra kế hoạch khi cần tối ưu. Đừng suy ra số lần quét chỉ từ cách viết WITH.

### Đệ quy có điểm dừng

```sql
WITH RECURSIVE numbers(n) AS (
  SELECT 1
  UNION ALL
  SELECT n+1 FROM numbers WHERE n<5
)
SELECT n FROM numbers ORDER BY n;
```

Phần neo sinh 1. Phần đệ quy nhận tập của vòng trước, sinh tiếp 2 đến 5. Khi n bằng 5 không có dòng tiếp theo. Trong cây giới thiệu khách, mỗi vòng đi từ người giới thiệu tới người được giới thiệu.

### Bài 1 · Trung bình

Từ An, tìm cả An và tất cả người do An trực tiếp hoặc gián tiếp giới thiệu. Hiển thị cấp, bắt đầu từ 0.

<details>
<summary>Gợi ý</summary>

Nối referrer_id của khách mới với customer_id của cấp hiện tại. Giới hạn độ sâu để thử trên tập mẫu.

</details>

<details>
<summary>Lời giải và cách kiểm tra</summary>

```sql
WITH RECURSIVE tree(id,name,depth) AS (
  SELECT customer_id,name,0 FROM customers WHERE customer_id=1
  UNION ALL
  SELECT c.customer_id,c.name,t.depth+1
  FROM tree t JOIN customers c ON c.referrer_id=t.id
  WHERE t.depth<10
)
SELECT id,name,depth FROM tree ORDER BY depth,id;
```

Cấp 0 có An, cấp 1 có Bình và Chi, cấp 2 có Dũng. Hà không nằm trong cây. Giới hạn 10 chỉ để chặn truy vấn thử. Với đồ thị có chu trình, theo dõi đường đã đi hoặc dùng CYCLE của PostgreSQL để nhận biết vòng lặp.

</details>

[↑ Mục lục](#mục-lục)

## 2. Window Functions và khung cửa sổ

### Cùng tổng tiền, khác số dòng

GROUP BY biến 6 đơn thành 3 nhóm khách đã mua. SUM OVER cho phép giữ 6 dòng và gắn tổng mỗi khách bên cạnh từng đơn.

```sql
SELECT order_id,customer_id,amount,
       SUM(amount) OVER () AS all_sales,
       SUM(amount) OVER (PARTITION BY customer_id) AS buyer_sales,
       SUM(amount) OVER (PARTITION BY customer_id ORDER BY d,order_id
         ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS to_date
FROM paid ORDER BY customer_id,d,order_id;
```

| Đơn | Khách | Tiền | Toàn bộ | Của khách | Đến đơn này |
|---|---:|---:|---:|---:|---:|
| 101 | 1 | 100 | 450 | 250 | 100 |
| 103 | 1 | 50 | 450 | 250 | 150 |
| 106 | 1 | 100 | 450 | 250 | 250 |
| 102 | 2 | 80 | 450 | 120 | 80 |
| 107 | 2 | 40 | 450 | 120 | 120 |
| 105 | 3 | 80 | 450 | 80 | 80 |

**Đọc OVER từ trong ra ngoài.** PARTITION BY chia nhóm, ORDER BY bên trong xác định trình tự tính, khung cửa sổ xác định các dòng đóng góp vào ô hiện tại. ORDER BY cuối cùng chỉ sắp thứ tự hiển thị.

- ROWS đếm dòng theo thứ tự đã cho. Muốn tái lập kết quả khi bằng ngày, thêm khóa đơn.
- RANGE tính theo giá trị sắp xếp. Với ORDER BY d và khung mặc định của SUM, hai đơn ngày 01 cùng nhìn thấy tổng 180.
- GROUPS đếm nhóm đồng hạng. `CURRENT ROW` trong RANGE hoặc GROUPS có thể bao gồm nhiều dòng bằng giá trị sắp xếp.
- LAST_VALUE với khung mặc định dễ trả giá trị dòng hiện tại. Để lấy giá trị cuối nhóm, mở khung đến UNBOUNDED FOLLOWING.

### Bài 2 · Đơn giản

Giữ một dòng mỗi đơn paid. Tính tỷ lệ phần trăm của đơn trong tổng khách, làm tròn một chữ số.

<details>
<summary>Gợi ý</summary>

Nhân 100.0 để tránh chia nguyên, dùng NULLIF ở mẫu số.

</details>

<details>
<summary>Lời giải và cách kiểm tra</summary>

```sql
SELECT order_id,customer_id,
       ROUND(100.0*amount / NULLIF(SUM(amount) OVER (PARTITION BY customer_id),0),1) AS pct
FROM paid ORDER BY customer_id,order_id;
```

An có 40%, 20%, 40%. Bình có 66,7% và 33,3%. Chi có 100%. Cộng từng khách xấp xỉ 100%, có thể chênh do làm tròn.

</details>

[↑ Mục lục](#mục-lục)

## 3. ROW_NUMBER, RANK, DENSE_RANK và NTILE

### Phải định nghĩa thế nào là top 2

```sql
SELECT order_id,amount,
 ROW_NUMBER() OVER (ORDER BY amount DESC,order_id) AS rn,
 RANK() OVER (ORDER BY amount DESC) AS r,
 DENSE_RANK() OVER (ORDER BY amount DESC) AS dr,
 NTILE(3) OVER (ORDER BY amount DESC,order_id) AS bucket
FROM paid ORDER BY amount DESC,order_id;
```

| Đơn | Tiền | ROW_NUMBER | RANK | DENSE_RANK | NTILE(3) |
|---|---:|---:|---:|---:|---:|
| 101 | 100 | 1 | 1 | 1 | 1 |
| 106 | 100 | 2 | 1 | 1 | 1 |
| 102 | 80 | 3 | 3 | 2 | 2 |
| 105 | 80 | 4 | 3 | 2 | 2 |
| 103 | 50 | 5 | 5 | 3 | 3 |
| 107 | 40 | 6 | 6 | 4 | 3 |

ROW_NUMBER phù hợp lấy đúng số dòng. RANK dành chỗ cho từng người đồng hạng nên nhảy từ 1 tới 3. DENSE_RANK đếm mức giá khác nhau. NTILE chia số dòng thành các nhóm gần bằng nhau và có thể tách các giá trị bằng nhau. Với 7 dòng và 3 nhóm, số dòng là 3, 2, 2.

**Bẫy.** Thêm order_id vào ORDER BY của RANK sẽ phá đồng hạng theo tiền vì cặp tiền và mã đơn là duy nhất. Chỉ thêm khóa phụ khi thực sự cần phân thắng thua.

### Bài 3 · Đơn giản

Lấy hai mức tiền cao nhất mỗi kênh, gồm mọi đơn đồng hạng. Sau đó đổi yêu cầu thành tối đa hai đơn mỗi kênh.

<details>
<summary>Gợi ý</summary>

Xếp hạng trong CTE rồi lọc ở truy vấn ngoài.

</details>

<details>
<summary>Lời giải và cách kiểm tra</summary>

```sql
WITH ranked AS (
 SELECT channel,order_id,amount,
        DENSE_RANK() OVER (PARTITION BY channel ORDER BY amount DESC) AS dr,
        ROW_NUMBER() OVER (PARTITION BY channel ORDER BY amount DESC,order_id) AS rn
 FROM paid
)
SELECT channel,order_id,amount FROM ranked WHERE dr<=2
ORDER BY channel,amount DESC,order_id;
```

Có 6 dòng vì mỗi kênh chỉ có 2 mức giá. Đổi điều kiện thành rn<=2 sẽ giữ app 102, 105 và web 101, 106.

</details>

[↑ Mục lục](#mục-lục)

## 4. LAG, LEAD và so sánh các kỳ

### Ghép thông tin của bản ghi trước hoặc sau

LAG(cột, số bước, mặc định) nhìn về trước trong thứ tự đã chọn, LEAD nhìn về sau. Số bước mặc định là 1. Giá trị mặc định chỉ thay khi không tồn tại dòng cần lấy. Nếu dòng đó tồn tại và cột là NULL thì vẫn nhận NULL.

```sql
WITH pairs AS (
 SELECT d,revenue,LAG(revenue) OVER (ORDER BY d) AS prev,
        LEAD(revenue) OVER (ORDER BY d) AS next_value
 FROM daily
)
SELECT d,revenue,prev,next_value,revenue-prev AS delta,
       ROUND(100.0*(revenue-prev)/NULLIF(prev,0),1) AS growth_pct
FROM pairs ORDER BY d;
```

| Ngày | Tiền | Trước | Sau | Chênh | Tăng trưởng % |
|---|---:|---:|---:|---:|---:|
| 01 | 180 | NULL | 50 | NULL | NULL |
| 02 | 50 | 180 | 0 | -130 | -72,2 |
| 03 | 0 | 50 | 180 | -50 | -100 |
| 04 | 180 | 0 | 40 | 180 | NULL |
| 05 | 40 | 180 | 0 | -140 | -77,8 |
| 06 | 0 | 40 | NULL | -40 | -100 |

Ngày 04 tăng 180 nhưng tỷ lệ tăng trưởng so với 0 không xác định. Bảng lịch giữ ngày 03. Nếu chỉ tổng hợp từ paid, LAG ngày 04 sẽ nhìn về ngày 02 và cho câu trả lời khác.

### Bài 4 · Trung bình

Tìm những lần khách quay lại mua sau ít nhất hai ngày, chỉ xét đơn paid.

<details>
<summary>Gợi ý</summary>

PostgreSQL trừ hai DATE cho số ngày. Lấy ngày trước theo khách rồi lọc.

</details>

<details>
<summary>Lời giải và cách kiểm tra</summary>

```sql
WITH visits AS (
 SELECT customer_id,order_id,d,
        LAG(d) OVER (PARTITION BY customer_id ORDER BY d,order_id) AS prev_d
 FROM paid
)
SELECT customer_id,order_id,d-prev_d AS gap_days
FROM visits WHERE d-prev_d>=2 ORDER BY customer_id;
```

An quay lại ở đơn 106 sau 2 ngày. Bình ở đơn 107 sau 4 ngày. Đơn đầu tiên không có ngày trước nên không vượt điều kiện.

</details>

[↑ Mục lục](#mục-lục)

## 5. Tổng lũy kế và trung bình trượt

### Lũy kế giữ toàn bộ quá khứ, cửa sổ trượt bỏ dần dòng cũ

```sql
SELECT d,revenue,
 SUM(revenue) OVER w AS cumulative,
 SUM(revenue) OVER m AS sum_3,
 ROUND(AVG(revenue) OVER m,2) AS avg_3,
 ROUND(100.0*SUM(revenue) OVER w/NULLIF(SUM(revenue) OVER (),0),1) AS pct
FROM daily
WINDOW w AS (ORDER BY d ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW),
       m AS (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)
ORDER BY d;
```

| Ngày | Tiền | Lũy kế | Tổng 3 ngày | TB 3 ngày | % lũy kế |
|---|---:|---:|---:|---:|---:|
| 01 | 180 | 180 | 180 | 180 | 40 |
| 02 | 50 | 230 | 230 | 115 | 51,1 |
| 03 | 0 | 230 | 230 | 76,67 | 51,1 |
| 04 | 180 | 410 | 230 | 76,67 | 91,1 |
| 05 | 40 | 450 | 220 | 73,33 | 100 |
| 06 | 0 | 450 | 220 | 73,33 | 100 |

Ngày 04 loại 180 của ngày 01, giữ 50 + 0 + 180. Khung 2 PRECEDING chứa tối đa ba dòng khi tính cả dòng hiện tại. Để tính lũy kế theo tháng, thêm `PARTITION BY date_trunc('month',d)` trước ORDER BY của w.

**Chú ý phạm vi lọc.** Muốn công bố ngày 04–06 với trung bình 3 ngày, phải lấy dữ liệu từ ngày 02 trở đi, tính cửa sổ rồi mới lọc phần hiển thị. Lọc ngày 04 ngay trong WHERE của câu có OVER sẽ mất lịch sử.

### Bài 5 · Trung bình

Chỉ hiện trung bình khi đủ 3 ngày, sau đó chỉ lấy ngày có doanh thu lớn hơn trung bình đó.

<details>
<summary>Gợi ý</summary>

Dùng COUNT(*) OVER cùng khung với AVG để nhận diện hai ngày đầu.

</details>

<details>
<summary>Lời giải và cách kiểm tra</summary>

```sql
WITH stats AS (
 SELECT d,revenue,COUNT(*) OVER w AS days_seen,AVG(revenue) OVER w AS mean3
 FROM daily WINDOW w AS (ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)
)
SELECT d,revenue,ROUND(mean3,2) AS avg3 FROM stats
WHERE days_seen=3 AND revenue>mean3 ORDER BY d;
```

Chỉ ngày 04 với doanh thu 180 và trung bình 76,67. Nếu thay ngày vắng bằng NULL, AVG sẽ bỏ qua ngày đó trong mẫu số.

</details>

[↑ Mục lục](#mục-lục)

## 6. ROLLUP, CUBE và GROUPING SETS

### Nhiều mức tổng trong một lần viết

Nhóm phân tích yêu cầu số liệu từng vùng và kênh, tổng theo vùng, tổng theo kênh và toàn công ty. Hãy liệt kê chính xác các cấp trước khi chọn toán tử.

| Cú pháp sau GROUP BY | Các cấp được tạo | Số dòng với bộ mẫu |
|---|---|---:|
| region, channel | Cặp vùng và kênh | 4 |
| ROLLUP(region,channel) | Cặp, vùng, toàn bộ | 7 |
| CUBE(region,channel) | Cặp, vùng, kênh, toàn bộ | 9 |
| GROUPING SETS ((region),(channel),()) | Vùng, kênh, toàn bộ | 5 |

```sql
SELECT CASE WHEN GROUPING(c.region)=1 THEN 'Tất cả' ELSE c.region END AS region_name,
       CASE WHEN GROUPING(p.channel)=1 THEN 'Tất cả' ELSE p.channel END AS channel_name,
       SUM(p.amount) AS revenue
FROM paid p JOIN customers c USING(customer_id)
GROUP BY CUBE(c.region,p.channel)
ORDER BY GROUPING(c.region),c.region,GROUPING(p.channel),p.channel;
```

| Vùng | app | web | Tổng |
|---|---:|---:|---:|
| Bắc | 130 | 200 | 330 |
| Nam | 80 | 40 | 120 |
| Tất cả | 210 | 240 | 450 |

Bảng trên xoay 9 dòng thành ma trận để đối chiếu. GROUPING trả 1 nếu cột bị loại ở cấp tổng đó. COALESCE đơn thuần sẽ lẫn NULL dữ liệu thật với NULL do tổng hợp. Tổng cả chín ô là 1.800 vì đã cộng cùng doanh thu ở bốn cấp. Khi đưa lên dashboard, luôn lọc đúng cấp.

### Bài 6 · Đơn giản

Viết đúng ba dòng gồm app, web và tổng cộng. Không mang vùng vào phép nối.

<details>
<summary>Gợi ý</summary>

Dùng ROLLUP trên một cột hoặc chọn hai tập nhóm.

</details>

<details>
<summary>Lời giải và cách kiểm tra</summary>

```sql
SELECT CASE WHEN GROUPING(channel)=1 THEN 'Tổng' ELSE channel END AS label,
       COUNT(*) AS n,SUM(amount) AS total
FROM paid GROUP BY GROUPING SETS ((channel),())
ORDER BY GROUPING(channel),channel;
```

app 3 đơn, 210. web 3 đơn, 240. Toàn bộ 6 đơn, 450. Hoán đổi cột ROLLUP khi dùng nhiều cột sẽ thay đổi cấp tổng phụ.

</details>

[↑ Mục lục](#mục-lục)

## 7. Chọn subquery, CTE hay JOIN

### Chọn đúng hình dạng đầu ra

Subquery vô hướng phải trả một cột và tối đa một dòng. Nếu không có dòng, giá trị là NULL. Subquery tương quan tham chiếu bảng ngoài. JOIN có thể đưa cả cột phía phải vào kết quả nhưng cũng có thể thay đổi số dòng.

```sql
SELECT p.order_id,p.customer_id,p.amount
FROM paid p
WHERE p.amount>(SELECT AVG(q.amount) FROM paid q
                WHERE q.customer_id=p.customer_id)
ORDER BY p.order_id;
```

Ngưỡng của An là 83,33, Bình 60, Chi 80. Kết quả là 101, 102, 106. Đổi sang CTE và JOIN để hiện thêm ngưỡng từng khách.

```sql
WITH per_buyer AS (
 SELECT customer_id,AVG(amount) AS benchmark FROM paid GROUP BY customer_id
)
SELECT p.order_id,p.amount,ROUND(b.benchmark,2) AS benchmark
FROM paid p JOIN per_buyer b USING(customer_id)
WHERE p.amount>b.benchmark ORDER BY p.order_id;
```

Bảng per_buyer có một dòng mỗi khách nên phép nối không nhân số đơn. Nếu nhóm thêm channel nhưng vẫn chỉ nối theo customer_id, mỗi đơn của An sẽ khớp hai ngưỡng. Dùng EXPLAIN để so sánh hai kế hoạch trước khi khẳng định câu nào nhanh.

### Bài 7 · Đơn giản

Tìm các đơn vượt trung bình của chính kênh bán bằng hàm cửa sổ.

<details>
<summary>Gợi ý</summary>

Tính AVG theo channel ở một tầng, lọc ở tầng khác.

</details>

<details>
<summary>Lời giải và cách kiểm tra</summary>

```sql
WITH x AS (
 SELECT order_id,channel,amount,AVG(amount) OVER (PARTITION BY channel) AS avg_ch
 FROM paid
)
SELECT order_id,channel,amount,avg_ch FROM x WHERE amount>avg_ch ORDER BY order_id;
```

app có ngưỡng 70, chọn 102 và 105. web có ngưỡng 80, chọn 101 và 106.

</details>

[↑ Mục lục](#mục-lục)

## 8. EXISTS, IN và cách tìm dữ liệu thiếu

### Hỏi có tồn tại hay cần mọi cặp khớp

```sql
SELECT c.customer_id,c.name FROM customers c
WHERE EXISTS (SELECT 1 FROM paid p WHERE p.customer_id=c.customer_id)
ORDER BY c.customer_id;
```

An, Bình, Chi xuất hiện đúng một lần mỗi người. Viết `customer_id IN (SELECT customer_id FROM paid)` cũng cho ba khách. INNER JOIN paid sẽ sinh 6 dòng nếu chưa nhóm. SELECT 1 trong EXISTS nhấn mạnh chỉ cần biết có dòng.

### Vì sao NOT IN đôi khi trả bảng rỗng?

```sql
SELECT customer_id FROM customers
WHERE customer_id NOT IN (SELECT referrer_id FROM customers);
```

Danh sách có 1, 2 và NULL. Với mã 3, các phép so sánh khác 1 và khác 2 đều đúng, nhưng khác NULL là UNKNOWN. WHERE chỉ giữ TRUE. Có thể loại NULL khỏi truy vấn con hoặc dùng NOT EXISTS.

```sql
SELECT c.name FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM customers child WHERE child.referrer_id=c.customer_id)
ORDER BY c.customer_id;
```

Kết quả là Chi, Dũng, Hà. LEFT JOIN rồi kiểm tra khóa chính phía phải IS NULL cũng tìm được các dòng không khớp. Tránh kiểm tra cột vốn cho phép NULL.

### Bài 8 · Đơn giản

Tìm người đã từng đặt nhưng chưa có đơn thanh toán. Phân biệt với người chưa từng đặt.

<details>
<summary>Gợi ý</summary>

Kết hợp một EXISTS trên orders với một NOT EXISTS trên paid.

</details>

<details>
<summary>Lời giải và cách kiểm tra</summary>

```sql
SELECT c.customer_id,c.name FROM customers c
WHERE EXISTS (SELECT 1 FROM orders o WHERE o.customer_id=c.customer_id)
  AND NOT EXISTS (SELECT 1 FROM paid p WHERE p.customer_id=c.customer_id);
```

Chỉ Dũng. Hà chưa đặt nên bị loại bởi điều kiện đầu. Bỏ điều kiện đầu thì có cả Dũng và Hà.

</details>

[↑ Mục lục](#mục-lục)

## 9. MERGE, UPSERT và nạp tăng dần

### Chọn chiến lược ghi

Append phù hợp nhật ký bất biến có mã sự kiện. Upsert phù hợp bảng trạng thái hiện tại có khóa duy nhất. Replace partition phù hợp khi nắm toàn bộ dữ liệu đúng của phân vùng. MERGE diễn đạt nhiều nhánh xử lý tùy việc nguồn có khớp đích hay không.

```sql
CREATE TEMP TABLE current_orders(
 order_id integer PRIMARY KEY,rev integer NOT NULL,amount integer,status text
);
INSERT INTO current_orders VALUES (101,1,100,'paid'),(102,1,80,'paid');

MERGE INTO current_orders AS t
USING (VALUES (101,2,120,'paid'), (103,1,50,'paid')) AS s(order_id,rev,amount,status)
ON t.order_id=s.order_id
WHEN MATCHED AND s.rev>t.rev THEN
 UPDATE SET rev=s.rev,amount=s.amount,status=s.status
WHEN NOT MATCHED THEN
 INSERT (order_id,rev,amount,status) VALUES (s.order_id,s.rev,s.amount,s.status);

SELECT * FROM current_orders ORDER BY order_id;
```

101 tăng lên 120, 102 giữ 80, 103 thêm mới 50. Chạy riêng MERGE lần hai, tổng vẫn 250. PostgreSQL 16 kiểm tra nhánh WHEN theo thứ tự, chọn nhánh thỏa đầu tiên. Nếu nhiều bản nguồn cùng cập nhật một dòng đích, cần chọn một phiên bản mỗi khóa trước.

### UPSERT và giới hạn của mốc thời gian

```sql
INSERT INTO current_orders AS t VALUES (102,2,80,'cancelled')
ON CONFLICT (order_id) DO UPDATE
SET amount=EXCLUDED.amount,status=EXCLUDED.status,rev=EXCLUDED.rev
WHERE EXCLUDED.rev>t.rev;
```

EXCLUDED là dòng định ghi. Xung đột được xác định qua ràng buộc hoặc index duy nhất. MERGE và ON CONFLICT có bảo đảm khác nhau khi nhiều phiên cùng chèn một khóa. ON CONFLICT phù hợp cho thao tác thêm hoặc cập nhật theo khóa duy nhất này.

Khi lấy thay đổi từ nguồn, tách **mốc đọc** và **phiên bản nghiệp vụ**. Mốc event_id giúp đọc tiếp kể cả khi bản mới đến chứa rev thấp. Điều kiện rev ngăn ghi đè ngược. Chỉ nâng mốc sau khi đã ghi thành công toàn bộ phần dữ liệu được cam kết đầy đủ.

### Bài 9 · Trung bình

Từ bảng arrivals, lấy toàn bộ sự kiện sau mốc 2 đến hết mốc 7, chọn một dòng mới nhất mỗi mã rồi upsert vào bảng tạm riêng. Chạy lại phần INSERT hai lần.

<details>
<summary>Gợi ý</summary>

Đánh số theo rev giảm dần, dùng event_id phân xử khi rev bằng nhau.

</details>

<details>
<summary>Lời giải và cách kiểm tra</summary>

```sql
CREATE TEMP TABLE lab9(order_id integer PRIMARY KEY,rev integer,amount integer,status text);
INSERT INTO lab9 VALUES(101,1,100,'paid'),(102,1,80,'paid');

WITH r AS (
 SELECT a.*,ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY rev DESC,event_id DESC) AS rn
 FROM arrivals a WHERE event_id>2 AND event_id<=7
)
INSERT INTO lab9 AS t(order_id,rev,amount,status)
SELECT order_id,rev,amount,status FROM r WHERE rn=1
ON CONFLICT(order_id) DO UPDATE
SET rev=EXCLUDED.rev,amount=EXCLUDED.amount,status=EXCLUDED.status
WHERE EXCLUDED.rev>t.rev;

SELECT COUNT(*) AS rows_now,SUM(CASE WHEN status='paid' THEN amount ELSE 0 END) AS revenue
FROM lab9;
```

3 mã và 170 gồm 101 giá 120 và 103 giá 50. Sự kiện 7 tới sau nhưng cũ hơn nên không kéo 101 về 100. Muốn thử phát lại, chạy lại từ WITH, tránh tạo lại bảng.

</details>

[↑ Mục lục](#mục-lục)

## 10. Khử trùng và chọn phiên bản đúng

### Ba loại trùng có ba cách xử lý

| Tình huống | Phương án | Rủi ro |
|---|---|---|
| Cùng toàn bộ cột nghiệp vụ | DISTINCT trên những cột đó | Thêm event_id vào SELECT khiến bản phát lại vẫn khác |
| Nhiều phiên bản hợp lệ một khóa | ROW_NUMBER theo thứ tự ưu tiên | Chỉ lấy MAX(amount) có thể chọn giá cũ |
| Cùng khóa, cùng phiên bản nhưng nội dung mâu thuẫn | Cách ly và hỏi nguồn | Chọn tùy ý làm sai dữ liệu |

```sql
SELECT order_id,rev,COUNT(*) AS copies,MIN(event_id) AS first_seen,MAX(event_id) AS last_seen
FROM arrivals GROUP BY order_id,rev HAVING COUNT(*)>1 ORDER BY order_id,rev;
```

Đơn 101 phiên bản 1 có hai lần nhận 1 và 7. Phiên bản 2 có hai lần nhận 3 và 4. Truy vấn này phát hiện khóa trùng, chưa chứng minh mọi trường còn lại giống nhau.

```sql
WITH variants AS (
 SELECT DISTINCT order_id,rev,amount,status FROM arrivals
)
SELECT order_id,rev,COUNT(*) AS variants
FROM variants GROUP BY order_id,rev HAVING COUNT(*)>1;
```

Không có xung đột trong mẫu. Nếu thêm một bản 101 phiên bản 2 giá 999, cần chặn nhóm đó. Với nguồn được bảo đảm mỗi phiên bản có một nội dung, event_id lớn hơn là tiêu chí phân xử hợp lệ.

### Bài 10 · Đơn giản

Hiển thị chính xác những bản ghi sẽ bị loại nếu chỉ giữ trạng thái mới nhất mỗi đơn. Không xóa dữ liệu nguồn.

<details>
<summary>Gợi ý</summary>

Lọc rn lớn hơn 1 thay vì bằng 1.

</details>

<details>
<summary>Lời giải và cách kiểm tra</summary>

```sql
WITH r AS (
 SELECT a.*,ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY rev DESC,event_id DESC) AS rn
 FROM arrivals a
)
SELECT event_id,order_id,rev FROM r WHERE rn>1 ORDER BY event_id;
```

Loại event_id 1, 2, 3, 7. Giữ 4, 5, 6. Tổng 4 + 3 = 7 khớp đầu vào. Nếu lọc status='paid' trước khi xếp, đơn 102 sẽ bị hồi sinh sai.

</details>

[↑ Mục lục](#mục-lục)

## 11. NULL và logic ba giá trị

### Không có giá trị khác với giá trị bằng 0

SQL có TRUE, FALSE và UNKNOWN. WHERE và HAVING chỉ giữ TRUE. `NULL=NULL` trả UNKNOWN. Dùng IS NULL để kiểm tra thiếu, dùng IS DISTINCT FROM để so sánh hai phía theo quy ước hai NULL giống nhau.

```sql
WITH sample(id,x) AS (VALUES (1,100),(2,0),(3,NULL))
SELECT COUNT(*) AS rows_all,COUNT(x) AS known,
 SUM(x) AS total,AVG(x) AS avg_known,ROUND(AVG(COALESCE(x,0)),2) AS avg_imputed
FROM sample;
```

| Tổng dòng | Có giá trị | Tổng tiền | TB đã biết | TB điền 0 |
|---:|---:|---:|---:|---:|
| 3 | 2 | 100 | 50 | 33,33 |

COALESCE chọn đối số đầu tiên khác NULL. NULLIF(a,b) trả NULL nếu hai giá trị bằng nhau, thường dùng để tránh chia cho 0. Với chuỗi, `NULLIF(TRIM(name),'')` đổi tên chỉ có khoảng trắng thành NULL. Để hiển thị bản thiếu giá trị ở cuối bất kể tăng hay giảm, dùng ORDER BY x DESC NULLS LAST.

```sql
SELECT COUNT(*) AS n, SUM(amount) AS total,COALESCE(SUM(amount),0) AS show_total
FROM paid WHERE customer_id=5;
```

Không có dòng nào nên COUNT bằng 0, SUM bằng NULL, giá trị trình bày bằng 0. Hãy xác nhận không có giao dịch thật trước khi chuyển thiếu dữ liệu thành số 0.

### Bài 11 · Đơn giản

Đếm số khách được giới thiệu, số khách không có người giới thiệu và tỷ lệ thiếu.

<details>
<summary>Gợi ý</summary>

COUNT(referrer_id) chỉ đếm các giá trị có mặt.

</details>

<details>
<summary>Lời giải và cách kiểm tra</summary>

```sql
SELECT COUNT(referrer_id) AS known, COUNT(*)-COUNT(referrer_id) AS missing,
 ROUND(100.0*(COUNT(*)-COUNT(referrer_id))/NULLIF(COUNT(*),0),1) AS pct
FROM customers;
```

Có 3 khách được giới thiệu, 2 khách không có người giới thiệu, tỷ lệ 40%. Đây có thể là trạng thái hợp lệ của khách tự đăng ký.

</details>

[↑ Mục lục](#mục-lục)

## 12. Ngày, giờ và múi giờ

### Xác định múi giờ trước khi nhóm ngày

DATE là ngày trên lịch. TIMESTAMP không gắn múi giờ mô tả giờ trên mặt đồng hồ. TIMESTAMPTZ biểu diễn một thời điểm, hiển thị tùy múi giờ phiên và không lưu tên múi giờ ban đầu. Dùng kiểu phù hợp ngay ở khâu nhận dữ liệu.

```sql
WITH events(ts) AS (
 VALUES (TIMESTAMPTZ '2026-01-01 16:59:59+00'),
        (TIMESTAMPTZ '2026-01-01 17:00:00+00')
)
SELECT ts AT TIME ZONE 'UTC' AS utc_clock,
       ts AT TIME ZONE 'Asia/Ho_Chi_Minh' AS local_clock,
       (ts AT TIME ZONE 'Asia/Ho_Chi_Minh')::date AS business_day
FROM events ORDER BY ts;
```

| Giờ UTC | Giờ Việt Nam | Ngày báo cáo |
|---|---|---|
| 01/01 16 giờ 59 phút 59 giây | 01/01 23 giờ 59 phút 59 giây | 01/01 |
| 01/01 17 giờ | 02/01 00 giờ | 02/01 |

Với một TIMESTAMP chưa có múi giờ, AT TIME ZONE gắn vùng để suy ra thời điểm. Với TIMESTAMPTZ, toán tử trả giờ địa phương của vùng được chọn. Hai chiều này dễ bị đảo.

| Tác vụ | Biểu thức PostgreSQL |
|---|---|
| Lấy tháng dưới dạng số | EXTRACT(MONTH FROM d) |
| Nhóm tháng giữ cả năm | date_trunc('month',d)::date |
| Ngày kế tiếp | d + 1 với DATE |
| Khoảng 7 ngày | ts + INTERVAL '7 days' |
| Nhãn hiển thị | to_char(d,'YYYY-MM') |
| Tạo lịch dày | generate_series(DATE '2026-01-01', DATE '2026-01-06', INTERVAL '1 day') |

Dùng khoảng nửa mở `[đầu, cuối)` để không lặp mốc giữa hai lô và không bỏ sót phần giây lẻ. Khi lọc TIMESTAMPTZ theo ngày Việt Nam, chuyển hai biên sang thời điểm tương ứng rồi so với cột gốc.

### Bài 12 · Đơn giản

Tổng hợp từ đầu ngày 02 đến hết ngày 04. Hãy viết điều kiện dùng được cả khi cột được nâng lên độ chính xác đến giây trong cùng giờ địa phương.

<details>
<summary>Gợi ý</summary>

Mốc cuối loại trừ là đầu ngày 05.

</details>

<details>
<summary>Lời giải và cách kiểm tra</summary>

```sql
SELECT COUNT(*) AS n,SUM(amount) AS revenue
FROM paid WHERE d>='2026-01-02' AND d<'2026-01-05';
```

Có các đơn 103, 105, 106. Tổng 230. Với TIMESTAMPTZ dùng biên có múi giờ rõ ràng như TIMESTAMPTZ '2026-01-02 00:00:00+07'.

</details>

[↑ Mục lục](#mục-lục)

## 13. CDC và phát hiện thay đổi

### Dữ liệu nào được thêm, sửa hay xóa?

CDC là việc nhận biết và vận chuyển thay đổi. Ba phương pháp dưới cho mức thông tin khác nhau.

| Cách | Điểm mạnh | Điều có thể mất |
|---|---|---|
| Đọc theo updated_at và khóa | Dễ triển khai khi có index | Xóa cứng, cập nhật đến muộn, các lần sửa giữa hai lượt |
| So hai snapshot đầy đủ | Thấy khác biệt trạng thái kể cả khóa biến mất | Thay đổi trung gian, chi phí quét lớn |
| Đọc nhật ký WAL qua connector | Nhận thay đổi liên tục | Cần quản lý vị trí đọc, lưu log và phát lại |

```sql
WITH old_s(id,amount) AS (VALUES(1,100),(2,70),(3,NULL)),
     new_s(id,amount) AS (VALUES(1,120),(3,NULL),(4,50))
SELECT COALESCE(o.id,n.id) AS id,o.amount AS before_amt,n.amount AS after_amt,
 CASE WHEN o.id IS NULL THEN 'I' WHEN n.id IS NULL THEN 'D'
      WHEN o.amount IS DISTINCT FROM n.amount THEN 'U' ELSE '=' END AS op
FROM old_s o FULL JOIN new_s n ON n.id=o.id ORDER BY 1;
```

| Khóa | Trước | Sau | Thao tác |
|---:|---:|---:|---|
| 1 | 100 | 120 | U, cập nhật |
| 2 | 70 | NULL | D, xóa |
| 3 | NULL | NULL | =, giữ |
| 4 | NULL | 50 | I, thêm |

Phải kiểm tra sự tồn tại bằng khóa không NULL. Nếu dùng amount để xác định dòng có mặt sẽ phân loại sai mã 3. Chỉ kết luận xóa khi cả hai snapshot đầy đủ trên cùng phạm vi. Một lô tăng dần không chứa mã 2 không phải bằng chứng mã đó bị xóa.

### Bài 13 · Trung bình

Từ arrivals, tìm các lần trạng thái thực sự chuyển từ paid sang cancelled theo phiên bản. Loại phát lại trước khi so sánh.

<details>
<summary>Gợi ý</summary>

Gộp bản giống nhau theo khóa, phiên bản và trạng thái rồi dùng LAG.

</details>

<details>
<summary>Lời giải và cách kiểm tra</summary>

```sql
WITH versions AS (
 SELECT DISTINCT order_id,rev,status FROM arrivals
), changes AS (
 SELECT *,LAG(status) OVER (PARTITION BY order_id ORDER BY rev) AS old_status
 FROM versions
)
SELECT order_id,rev,old_status,status FROM changes
WHERE old_status='paid' AND status='cancelled';
```

Chỉ có 102 phiên bản 2. Giả thiết mỗi cặp mã và phiên bản chỉ có một trạng thái đã qua kiểm tra xung đột.

</details>

[↑ Mục lục](#mục-lục)

## 14. Lưu lịch sử với SCD

### Cùng một khách, hai câu hỏi phân tích

An chuyển từ Bắc sang Nam ngày 04. Nếu hỏi “khách đang ở đâu”, chỉ cần địa chỉ hiện hành. Nếu hỏi “đơn phát sinh tại đâu”, phải tra phiên bản đúng ngày.

| Loại | Cách lưu | Dùng cho |
|---|---|---|
| Type 0 | Giữ giá trị ban đầu | Nguồn đăng ký đầu tiên |
| Type 1 | Ghi đè thuộc tính | Sửa lỗi chính tả |
| Type 2 | Mỗi thay đổi tạo phiên bản mới | Địa bàn hoặc hạng thành viên tại từng thời điểm |
| Type 3 | Thêm cột giá trị trước | Chỉ cần hiện tại và một mức trước đó |

```sql
CREATE TEMP TABLE customer_hist (
 sk integer PRIMARY KEY,customer_id integer NOT NULL,region text NOT NULL,
 valid_from date NOT NULL,valid_to date,
 CHECK(valid_to IS NULL OR valid_to>valid_from),
 UNIQUE(customer_id,valid_from)
);
CREATE UNIQUE INDEX one_current ON customer_hist(customer_id) WHERE valid_to IS NULL;
INSERT INTO customer_hist VALUES (10,1,'Bắc','2026-01-01',NULL);
BEGIN;
UPDATE customer_hist SET valid_to='2026-01-04'
WHERE customer_id=1 AND valid_to IS NULL AND valid_from<'2026-01-04';
INSERT INTO customer_hist VALUES (11,1,'Nam','2026-01-04',NULL);
COMMIT;

SELECT p.order_id,p.d,h.sk,h.region,p.amount
FROM paid p JOIN customer_hist h
 ON p.customer_id=h.customer_id AND p.d>=h.valid_from
 AND (p.d<h.valid_to OR h.valid_to IS NULL)
WHERE p.customer_id=1 ORDER BY p.d;
```

| Đơn | Ngày | Khóa thay thế | Vùng | Tiền |
|---|---|---:|---|---:|
| 101 | 01 | 10 | Bắc | 100 |
| 103 | 02 | 10 | Bắc | 50 |
| 106 | 04 | 11 | Nam | 100 |

Khóa nghiệp vụ 1 nối các phiên bản, sk định danh đúng một phiên bản. Điều kiện loại biên cuối bảo đảm ngày 04 thuộc vùng mới. Index duy nhất chỉ chặn hai phiên bản đang mở, chưa chặn hai khoảng đóng chồng nhau. Khối chuyển vùng minh họa chạy một lần. Khi vận hành cần phát hiện cùng ngày hiệu lực đã xử lý và chỉ tạo bản khi thuộc tính thay đổi.

### Bài 14 · Trung bình

Tìm đơn paid của An khớp 0 hoặc nhiều hơn 1 phiên bản. Thử kéo dài bản Bắc tới ngày 05 trong giao dịch và hoàn tác.

<details>
<summary>Gợi ý</summary>

LEFT JOIN theo khoảng rồi COUNT khóa thay thế.

</details>

<details>
<summary>Lời giải và cách kiểm tra</summary>

```sql
BEGIN;
UPDATE customer_hist SET valid_to='2026-01-05' WHERE sk=10;
SELECT p.order_id,COUNT(h.sk) AS matches
FROM paid p LEFT JOIN customer_hist h
 ON p.customer_id=h.customer_id AND p.d>=h.valid_from
 AND (p.d<h.valid_to OR h.valid_to IS NULL)
WHERE p.customer_id=1
GROUP BY p.order_id HAVING COUNT(h.sk)<>1;
ROLLBACK;
```

Chỉ đơn 106 khớp 2 lần. Chạy lại riêng SELECT sau rollback phải ra 0 dòng. Nếu bỏ điều kiện ngày hoàn toàn, doanh thu của An sẽ tăng từ 250 lên 500.

</details>

[↑ Mục lục](#mục-lục)

## 15. Xây pipeline ETL và ELT bằng SQL

### Dựng luồng raw → staging → mart

ETL thực hiện biến đổi trước khi ghi vào hệ đích. ELT nạp trước rồi tận dụng SQL tại đích. Có thể kết hợp bằng cách loại thuộc tính nhạy cảm trước khi nạp và tổng hợp sau khi nạp. Ở đây mô phỏng ELT từ lúc dữ liệu thô đã có trong PostgreSQL.

```sql
CREATE TEMP TABLE raw15(row_no integer PRIMARY KEY,code text,raw_status text,raw_money text);
INSERT INTO raw15 VALUES
 (1,'A',' PAID ','100'),(2,'B','paid',' 80 '),(3,'C','paid','abc'),
 (4,'D','cancelled','40'),(5,'','paid','30'),(6,'E','paid',NULL);

CREATE TEMP VIEW stg15 AS
WITH cleaned AS (
 SELECT row_no,NULLIF(TRIM(code),'') AS id,
        LOWER(TRIM(raw_status)) AS status,
        CASE WHEN TRIM(raw_money) ~ '^[0-9]{1,9}$'
             THEN CAST(TRIM(raw_money) AS integer) END AS amount
 FROM raw15
)
SELECT *,CASE WHEN id IS NULL THEN 'missing_id'
              WHEN amount IS NULL THEN 'invalid_amount'
              WHEN status IS NULL OR status NOT IN ('paid','cancelled') THEN 'invalid_status'
              ELSE 'ok' END AS reason
FROM cleaned;

SELECT row_no,id,status,amount,reason FROM stg15 ORDER BY row_no;
```

| Dòng | Mã | Trạng thái | Tiền | Kết luận |
|---|---|---|---:|---|
| 1 | A | paid | 100 | ok |
| 2 | B | paid | 80 | ok |
| 3 | C | paid | NULL | invalid_amount |
| 4 | D | cancelled | 40 | ok |
| 5 | NULL | paid | 30 | missing_id |
| 6 | E | paid | NULL | invalid_amount |

Quy tắc tiền ở bài này chấp nhận 1–9 chữ số nguyên không âm. CASE bảo vệ phép ép kiểu. Phải tách **hợp lệ về dữ liệu** khỏi **đóng góp vào doanh thu**. Đơn D hợp lệ nhưng không tính tiền. Đếm lý do trước khi quyết định chặn lô hay xuất tạm với nhãn cảnh báo.

### Bài 15 · Đơn giản

Tạo bảng sạch có khóa chính, nạp các dòng hợp lệ rồi trả số dòng bị loại và doanh thu. Kiểm tra cân bằng số dòng.

<details>
<summary>Gợi ý</summary>

Tách ba bước kiểm tra, nạp và đối soát. Đếm theo dòng trước khi khử trùng.

</details>

<details>
<summary>Lời giải và cách kiểm tra</summary>

```sql
CREATE TEMP TABLE clean15(id text PRIMARY KEY,status text,amount integer);
INSERT INTO clean15 SELECT id,status,amount FROM stg15 WHERE reason='ok';
SELECT (SELECT COUNT(*) FROM raw15) AS incoming,
       COUNT(*) AS accepted,
       (SELECT COUNT(*) FROM stg15 WHERE reason<>'ok') AS rejected,
       SUM(CASE WHEN status='paid' THEN amount ELSE 0 END) AS revenue
FROM clean15;
```

6 vào = 3 hợp lệ + 3 cách ly. Doanh thu 180. Nếu chạy lại INSERT trực tiếp sẽ trùng khóa. Hãy thử sửa bằng upsert khi có phiên bản nguồn, hoặc dựng lại toàn bộ bảng tạm trong một giao dịch.

</details>

[↑ Mục lục](#mục-lục)

## 16. Tối ưu truy vấn

### Tối ưu sau khi chứng minh hai kết quả tương đương

Câu chậm có thể do đọc quá nhiều dòng, mang theo cột lớn, nhân bản khi JOIN, sắp xếp tràn đĩa hoặc chờ khóa. Đo cùng đầu vào trước và sau thay đổi. Đừng chỉ so tổng tiền vì hai sai lệch có thể bù nhau.

| Việc cần xem | Cách cải thiện | Trường hợp cần cân nhắc |
|---|---|---|
| SELECT * | Chỉ lấy cột cần | Cần đủ khóa để truy vết |
| to_char(d,'YYYY-MM') trong WHERE | Lọc khoảng trên cột gốc | Đồng nhất múi giờ và ngày biên |
| JOIN rồi DISTINCT | EXISTS nếu chỉ cần có liên quan | Vẫn cần JOIN nếu muốn thuộc tính con |
| ORDER BY không cần thiết | Bỏ sắp xếp trung gian | Giữ khi kết hợp LIMIT hoặc ảnh hưởng logic |
| UNION | UNION ALL nếu nghiệp vụ giữ bản sao | Phải có cơ chế xử lý trùng nếu nguồn phát lại |
| Truy vấn từng đơn từ ứng dụng | Truy vấn theo tập | Giới hạn kích thước lô và số cột trả về |

```sql
WITH original AS (
 SELECT order_id FROM orders WHERE to_char(d,'YYYY-MM')='2026-01'
), candidate AS (
 SELECT order_id FROM orders WHERE d>='2026-01-01' AND d<'2026-02-01'
)
(SELECT * FROM original EXCEPT ALL SELECT * FROM candidate)
UNION ALL
(SELECT * FROM candidate EXCEPT ALL SELECT * FROM original);
```

Kỳ vọng rỗng. EXCEPT ALL kiểm tra cả số lần xuất hiện. Nếu chỉ dùng EXCEPT, hai tập cùng giá trị nhưng khác số bản sao có thể trông bằng nhau. Câu lọc khoảng cho phép cân nhắc B-tree trên d. Với bảng chỉ chín dòng, quét cả bảng vẫn có thể là lựa chọn tốt.

### Bài 16 · Trung bình

Phân trang các đơn paid theo ngày rồi theo mã, mỗi trang 2 dòng. Sau khi trang đầu kết thúc ở đơn 102 ngày 01, lấy trang hai không dùng OFFSET.

<details>
<summary>Gợi ý</summary>

So sánh cặp khóa đúng theo thứ tự ORDER BY.

</details>

<details>
<summary>Lời giải và cách kiểm tra</summary>

```sql
SELECT order_id,d,amount FROM paid
WHERE (d,order_id)>('2026-01-01',102)
ORDER BY d,order_id LIMIT 2;
```

Trang hai có 103 và 105. Chỉ dùng d>ngày trước sẽ bỏ sót nếu trang kết thúc giữa ngày. Khi cột sắp xếp có thể bị sửa trong lúc đọc nhiều trang, cần snapshot nhất quán hoặc mốc dữ liệu ổn định.

</details>

[↑ Mục lục](#mục-lục)

## 17. Index và cách đọc execution plan

### Chọn index theo câu hỏi

| Loại | Hữu ích khi | Chi phí hoặc giới hạn |
|---|---|---|
| B-tree | Bằng, khoảng, thứ tự | Tăng công ghi, cần chọn thứ tự cột |
| Partial index | Chỉ quan tâm tập nhỏ như đơn chờ xử lý | Điều kiện truy vấn phải suy ra được điều kiện index |
| GIN | Tìm phần tử trong mảng, toán tử phù hợp trên JSONB | Có thể tốn công cập nhật |
| BRIN | Bảng rất lớn có tương quan giữa vị trí vật lý và thời gian | Tóm tắt vùng block, còn phải kiểm tra lại dòng |
| INCLUDE | Bổ sung cột trả về để có cơ hội Index Only Scan | Có thể vẫn phải kiểm tra heap nếu thông tin visibility chưa đủ |

Tạo bảng 100.000 dòng riêng để có khác biệt dễ quan sát. Cứ 1.000 dòng lại gặp cùng khách, mỗi khách có 100 mã.

```sql
CREATE TEMP TABLE bench17 AS
SELECT g AS id,g%1000 AS buyer,g%97 AS amount
FROM generate_series(1,100000) AS series(g);
ANALYZE bench17;
EXPLAIN (ANALYZE,BUFFERS)
SELECT id,amount FROM bench17 WHERE buyer=42 AND id>=90000 ORDER BY id;

CREATE INDEX ix_buyer_id ON bench17(buyer,id) INCLUDE(amount);
ANALYZE bench17;
EXPLAIN (ANALYZE,BUFFERS)
SELECT id,amount FROM bench17 WHERE buyer=42 AND id>=90000 ORDER BY id;
```

**Cách đọc từ nút con.** Tìm Seq Scan, Index Scan, Bitmap hoặc Index Only Scan. Index Cond là điều kiện dùng để tiếp cận dữ liệu. Filter loại thêm dòng sau khi đọc. So estimated rows với actual rows. Khi loops lớn hơn 1, actual rows thường là trung bình mỗi vòng. Xem cả số buffer và thời gian. Bảng TEMP thường hiện local buffers.

Kết quả logic là 10 dòng từ 90042 đến 99042. Cột buyer được so bằng, id lọc khoảng và sắp xếp. Với truy vấn chỉ lọc id, index ghép này thường kém phù hợp hơn index bắt đầu bằng id. Kế hoạch cụ thể phụ thuộc thống kê và môi trường. EXPLAIN ANALYZE thực sự chạy câu lệnh.

### Bài 17 · Trung bình

Đổi điều kiện thành id>=90000, bỏ buyer. Dự đoán số dòng rồi tạo thêm index id để so sánh.

<details>
<summary>Gợi ý</summary>

Tính từ 90000 đến 100000, bao gồm cả hai biên.

</details>

<details>
<summary>Lời giải và cách kiểm tra</summary>

```sql
EXPLAIN (ANALYZE,BUFFERS) SELECT id FROM bench17 WHERE id>=90000;
CREATE INDEX ix_id ON bench17(id);
EXPLAIN (ANALYZE,BUFFERS) SELECT id FROM bench17 WHERE id>=90000;
SELECT COUNT(*) FROM bench17 WHERE id>=90000;
```

10.001 dòng. Ghi lại scan, row estimate và buffer. Nếu bộ lập kế hoạch vẫn chọn đọc tuần tự, so thử với id>=99990 chỉ còn 11 dòng. Không ép dùng index để chứng minh giả thuyết.

</details>

[↑ Mục lục](#mục-lục)

## 18. Transaction, lock và isolation level

### Ghi nhiều bước thành một giao dịch

Atomicity bảo đảm cùng thành công hoặc cùng hủy. Consistency yêu cầu giữ bất biến đã định nghĩa. Isolation giới hạn can nhiễu giữa các phiên. Durability bảo vệ thay đổi đã commit theo cấu hình bền vững. Cơ sở dữ liệu không tự biết quy tắc “tổng tiền không đổi” nếu bạn chưa mô hình hóa hoặc kiểm tra nó.

```sql
CREATE TEMP TABLE balance18(id integer PRIMARY KEY,amount integer CHECK(amount>=0));
INSERT INTO balance18 VALUES(1,100),(2,50);
BEGIN;
UPDATE balance18 SET amount=amount-20 WHERE id=1;
UPDATE balance18 SET amount=amount+20 WHERE id=2;
SAVEPOINT after_transfer;
UPDATE balance18 SET amount=0 WHERE id=2;
ROLLBACK TO SAVEPOINT after_transfer;
COMMIT;
SELECT * FROM balance18 ORDER BY id;
```

Có 80 và 70. SAVEPOINT cho phép hủy phần sau mốc mà vẫn giữ hai cập nhật trước đó. Trong ứng dụng thật phải xác nhận số dòng của cả hai UPDATE và điều kiện đủ tiền trước khi commit.

### Các mức cô lập trong PostgreSQL 16

| Mức | Dữ liệu đọc | Điều cần phòng |
|---|---|---|
| Read Uncommitted | PostgreSQL xử lý như Read Committed | Không đọc thay đổi chưa commit |
| Read Committed | Mỗi lệnh có snapshot riêng | Hai lần đọc có thể khác giá trị hoặc khác tập dòng |
| Repeatable Read | Snapshot ổn định từ thao tác lấy snapshot đầu tiên | PostgreSQL tránh phantom ở mức này, vẫn có thể có bất thường khi ghi đồng thời |
| Serializable | Tương đương một thứ tự chạy tuần tự nếu thành công | Có thể phải thử lại toàn bộ giao dịch |

Dirty read là đọc dữ liệu chưa commit. Non-repeatable read là cùng dòng thay giá trị giữa hai lần đọc. Phantom là cùng điều kiện nhưng thành viên tập kết quả thay đổi. Với MVCC, SELECT thường không chờ một UPDATE dòng thông thường. SELECT FOR UPDATE giữ khóa dòng để bảo vệ quyết định đọc rồi sửa.

### Thử khóa ở hai phiên

Chỉ thực hiện trong **database lab riêng**. Bảng TEMP không dùng chung giữa các phiên, vì vậy phần này tạo một bảng thường với tên riêng. Mở hai terminal psql cùng database. Ở A, chạy đến UPDATE và chưa commit.

```sql
CREATE TABLE review_sql18_lock_lab(id integer PRIMARY KEY,qty integer);
INSERT INTO review_sql18_lock_lab VALUES(1,10);
BEGIN;
UPDATE review_sql18_lock_lab SET qty=qty-2 WHERE id=1;
```

Ở B chạy lần lượt. UPDATE cuối sẽ chờ rồi báo hết thời gian nếu A còn giữ khóa.

```sql
SELECT qty FROM review_sql18_lock_lab WHERE id=1;
SET lock_timeout='2s';
UPDATE review_sql18_lock_lab SET qty=qty-1 WHERE id=1;
```

B đọc 10. Nếu B đã hết thời gian chờ trong chế độ tự commit, chạy `COMMIT;` tại A. Sau đó B chạy lại SELECT và thấy 8. Dọn đúng bảng vừa tạo bằng `DROP TABLE review_sql18_lock_lab;` tại A. Giữ giao dịch ngắn và lấy khóa theo cùng một thứ tự để giảm deadlock. Nếu bị chọn hủy do deadlock, thử lại toàn bộ giao dịch khi phù hợp.

### Bài 18 · Trung bình

Thử trừ 999 khỏi tài khoản 1 mà không gây âm. Chỉ trả thông tin nếu thực sự trừ được. Hoàn tác phần thử.

<details>
<summary>Gợi ý</summary>

Đưa kiểm tra đủ tiền vào điều kiện UPDATE và dùng RETURNING.

</details>

<details>
<summary>Lời giải và cách kiểm tra</summary>

```sql
BEGIN;
UPDATE balance18 SET amount=amount-999
WHERE id=1 AND amount>=999 RETURNING id,amount;
ROLLBACK;
SELECT SUM(amount) FROM balance18;
```

Không có dòng RETURNING, tổng vẫn 150. Ứng dụng phải nhận biết 0 dòng cập nhật để không cộng tiền vào tài khoản còn lại.

</details>

[↑ Mục lục](#mục-lục)

## Dự án cuối bài

### Yêu cầu báo cáo ngày theo kênh

Nhóm kinh doanh cần mỗi ngày hai dòng app và web trong 6 ngày. Ngày không bán vẫn hiện 0. Tính số đơn, doanh thu, số khách khác nhau, doanh thu ngày trước cùng kênh và tiền lũy kế trong kênh. Bảng đích phải giữ đúng một dòng cho mỗi cặp ngày và kênh kể cả khi chạy lại.

**Trước khi xem lời giải**, phác thảo số dòng từng bước. Khung lịch có 6 × 2 = 12 dòng. Có 6 đơn paid. Nếu hai đơn cùng ngày cùng kênh, số nhóm có thể ít hơn số đơn. Đừng nối bảng sản phẩm khi không cần dùng thông tin dòng hàng.

<details>
<summary>Bước 1 · Tạo bảng và dựng dữ liệu</summary>

```sql
CREATE TEMP TABLE mart_channel (
 d date,channel text,n bigint,buyers bigint,revenue bigint,
 prev_revenue bigint,running numeric,PRIMARY KEY(d,channel)
);
CREATE TEMP VIEW expected_channel AS
WITH channels(channel) AS (VALUES ('app'),('web')),
grid AS (
 SELECT c.d,k.channel FROM calendar_days c CROSS JOIN channels k
), facts AS (
 SELECT d,channel,COUNT(*) AS n,COUNT(DISTINCT customer_id) AS buyers,
        SUM(amount) AS revenue
 FROM paid GROUP BY d,channel
), filled AS (
 SELECT g.d,g.channel,COALESCE(f.n,0) AS n,COALESCE(f.buyers,0) AS buyers,
        COALESCE(f.revenue,0) AS revenue
 FROM grid g LEFT JOIN facts f ON f.d=g.d AND f.channel=g.channel
)
SELECT d,channel,n,buyers,revenue,
       LAG(revenue) OVER (PARTITION BY channel ORDER BY d) AS prev_revenue,
       SUM(revenue) OVER (PARTITION BY channel ORDER BY d
         ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running
FROM filled;
```

Tạo khung ngày và kênh trước khi nối để LAG lấy đúng ngày lịch. Trong sản phẩm thật, dùng danh mục kênh được quản lý để phát hiện kênh mới nằm ngoài tập đã biết.

</details>

<details>
<summary>Bước 2 · Nạp và kiểm tra khi chạy lại</summary>

```sql
BEGIN;
DELETE FROM mart_channel WHERE d>='2026-01-01' AND d<'2026-01-07';
INSERT INTO mart_channel(d,channel,n,buyers,revenue,prev_revenue,running)
SELECT d,channel,n,buyers,revenue,prev_revenue,running FROM expected_channel
WHERE d>='2026-01-01' AND d<'2026-01-07';
COMMIT;
SELECT * FROM mart_channel ORDER BY d,channel;
SELECT channel,COUNT(*) AS days_loaded,SUM(n) AS orders,SUM(revenue) AS total
FROM mart_channel GROUP BY channel ORDER BY channel;
```

| Ngày | app | Lũy kế app | web | Lũy kế web |
|---|---:|---:|---:|---:|
| 01 | 80 | 80 | 100 | 100 |
| 02 | 50 | 130 | 0 | 100 |
| 03 | 0 | 130 | 0 | 100 |
| 04 | 80 | 210 | 100 | 200 |
| 05 | 0 | 210 | 40 | 240 |
| 06 | 0 | 210 | 0 | 240 |

Chạy lại bước 2 hai lần. Mỗi kênh có 6 ngày và 3 đơn. Tổng 450. Không cộng buyers từng ngày để suy ra khách duy nhất toàn kỳ vì cùng khách có thể mua nhiều ngày.

</details>

<details>
<summary>Bước 3 · Đối soát và thử một bản sửa muộn</summary>

```sql
SELECT d FROM mart_channel GROUP BY d HAVING COUNT(*)<>2;
SELECT c.d,c.revenue,SUM(m.revenue) AS mart_revenue
FROM daily c LEFT JOIN mart_channel m ON c.d=m.d
GROUP BY c.d,c.revenue HAVING SUM(m.revenue) IS DISTINCT FROM c.revenue;

BEGIN;
UPDATE orders SET status='cancelled' WHERE order_id=103;
SELECT d,channel,revenue,prev_revenue,running FROM expected_channel
WHERE channel='app' ORDER BY d;
ROLLBACK;
```

Hai truy vấn đầu trả 0 dòng. Khi hủy đơn 103, tổng app giảm từ 210 còn 160. Tiền ngày 02 thay đổi, cột ngày trước của ngày 03 thay đổi và lũy kế từ ngày 02 trở đi đều thay đổi. Nếu chỉ tính lại một phân vùng ngày 02, báo cáo vẫn sai. ROLLBACK đưa nguồn về mẫu ban đầu.

</details>

## Tự đánh giá

| Bạn làm được mà không nhìn lời giải | Ôn lại nếu chưa chắc |
|---|---|
| Tìm nguyên nhân doanh thu từ 450 thành 550 và chứng minh vì sao DISTINCT sai | Nền tảng, 7–8 |
| Lấy đúng phiên bản, tìm đồng hạng và phân biệt ngày lịch với dòng trước | 1–5, 10 |
| Tạo nhiều cấp tổng rồi ngăn cộng trùng | 6 |
| Nạp lại một lô cũ mà không lùi phiên bản và giải thích xóa cứng | 9, 13, 15 |
| Xử lý NULL, giờ Việt Nam và bản ghi đúng biên lịch sử | 11, 12, 14 |
| Chứng minh hai câu tương đương, đọc plan, giải thích chờ khóa | 16–18 |
| Tính lại phạm vi đúng khi thay đổi quá khứ | Dự án cuối bài |

### Tài liệu tra cứu PostgreSQL 16

[WITH và đệ quy](https://www.postgresql.org/docs/16/queries-with.html) · [Window functions](https://www.postgresql.org/docs/16/functions-window.html) · [Nhóm và nối bảng](https://www.postgresql.org/docs/16/queries-table-expressions.html) · [MERGE](https://www.postgresql.org/docs/16/sql-merge.html) · [Ngày giờ](https://www.postgresql.org/docs/16/functions-datetime.html) · [EXPLAIN](https://www.postgresql.org/docs/16/using-explain.html) · [Cô lập giao dịch](https://www.postgresql.org/docs/16/transaction-iso.html)

---

[Danh sách 20 bài](./) · [Python →](./02-Python.md)

