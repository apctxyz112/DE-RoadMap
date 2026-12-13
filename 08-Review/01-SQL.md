# 01 · SQL

**Ưu tiên 10/10** · Tính doanh thu đúng khi có khách chưa mua, đơn hủy và nhiều giao dịch cùng ngày.

## Trước khi viết truy vấn

Báo cáo yêu cầu **mỗi khách một dòng**, kể cả khách chưa thanh toán. Doanh thu chỉ tính đơn `paid`, số tiền tính bằng nghìn đồng. Trước khi gõ SQL, hãy viết hai câu này ra giấy. Chúng quyết định bảng bên trái của phép nối và nơi đặt điều kiện lọc.

| Câu hỏi | Công cụ | Điểm cần nhớ |
|---|---|---|
| Dữ liệu xuất phát từ đâu? | `FROM`, `JOIN ... ON` | INNER giữ cặp khớp, LEFT giữ mọi dòng bên trái. Hai phía cùng lặp khóa sẽ nhân dòng. |
| Giữ bản ghi nào? | `WHERE`, `EXISTS`, `NOT EXISTS` | NULL là chưa biết. Dùng `IS NULL`. Một NULL trong tập `NOT IN` có thể làm mất kết quả. |
| Gom theo khóa nào? | `GROUP BY`, `HAVING` | WHERE lọc dòng trước tổng hợp, HAVING lọc nhóm sau tổng hợp. |
| Tính gì cho từng dòng? | `CASE`, `COALESCE`, `OVER` | Hàm cửa sổ giữ số dòng đầu vào. GROUP BY thu về một dòng mỗi nhóm. |
| Chọn dòng nào trước? | `ORDER BY`, `LIMIT` | Cần khóa phụ khi giá trị bằng nhau. LIMIT thiếu thứ tự có thể trả tập khác nhau. |

`UNION ALL` ghép dọc và giữ bản sao. `UNION` loại các dòng giống nhau trên **toàn bộ cột được chọn**. Muốn giữ phiên bản cuối theo mã đơn, dùng `ROW_NUMBER` với thời gian cập nhật và khóa phân xử.

## Thực hành · Ba câu hỏi trên cùng dữ liệu

Dùng SQLite 3.25+ hoặc PostgreSQL. Với Python 3, tạo `lab.py` trong thư mục trống, dán các khối SQL bên dưới theo thứ tự vào `lab.sql` rồi chạy `python3 lab.py`. Mỗi lần chạy sẽ tạo lại cơ sở dữ liệu trong RAM.

```python
import sqlite3
from pathlib import Path

db = sqlite3.connect(":memory:")
for sql in Path("lab.sql").read_text(encoding="utf-8").split(";"):
    if sql.strip():
        cur = db.execute(sql)
        if cur.description:
            print([c[0] for c in cur.description], cur.fetchall())
```

Bộ chạy chỉ dành cho SQL mẫu đơn giản, không chứa dấu chấm phẩy trong chuỗi.

```sql
CREATE TABLE customers(id INTEGER PRIMARY KEY, name TEXT);
CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER,
                    day TEXT, status TEXT, amount INTEGER);
INSERT INTO customers VALUES (1,'An'),(2,'Bình'),(3,'Chi'),(4,'Duy');
INSERT INTO orders VALUES
 (11,1,'2026-01-01','paid',100), (12,1,'2026-01-01','paid',50),
 (13,2,'2026-01-02','paid',80),  (14,3,'2026-01-02','cancelled',70),
 (15,1,'2026-01-03','paid',20);
```

### 1. Ai chưa có đơn đã thanh toán?

Hãy thử viết truy vấn trả về cả số đơn và doanh thu mỗi khách. Sau đó chỉ giữ khách có số đơn bằng 0.

<details>
<summary>Đối chiếu lời giải</summary>

```sql
SELECT c.id, c.name, COUNT(o.id) AS paid_count,
       COALESCE(SUM(o.amount),0) AS revenue
FROM customers c LEFT JOIN orders o
  ON o.customer_id = c.id AND o.status = 'paid'
GROUP BY c.id, c.name
ORDER BY c.id;
```

An có 3 đơn, 170. Bình có 1 đơn, 80. Chi và Duy đều 0. Thêm `HAVING COUNT(o.id) = 0` trước ORDER BY để tìm Chi và Duy. `COUNT(*)` đếm cả dòng bên trái được giữ lại. Chuyển điều kiện trạng thái xuống WHERE sẽ làm cả hai khách biến mất.

</details>

### 2. Doanh thu lũy kế cuối từng ngày là bao nhiêu?

```sql
WITH daily AS (
  SELECT day, SUM(amount) AS revenue
  FROM orders WHERE status = 'paid' GROUP BY day
)
SELECT day, revenue,
       SUM(revenue) OVER (ORDER BY day ROWS BETWEEN UNBOUNDED PRECEDING
                           AND CURRENT ROW) AS running_total,
       LAG(revenue) OVER (ORDER BY day) AS previous_day
FROM daily ORDER BY day;
```

Kết quả lần lượt là `(150,150,NULL)`, `(80,230,150)`, `(20,250,80)` cho ba cột số. CTE `daily` gom trước để hai đơn ngày đầu chỉ tạo một mốc. LAG tìm dòng trước, nên nếu thiếu ngày thì cần bảng lịch để so đúng ngày liền trước.

### 3. Lấy đơn cuối của mỗi khách

```sql
WITH ranked AS (
  SELECT *, ROW_NUMBER() OVER (
    PARTITION BY customer_id ORDER BY day DESC, id DESC
  ) AS rn FROM orders
)
SELECT customer_id, id FROM ranked WHERE rn = 1 ORDER BY customer_id;
```

Kết quả là `(1,15), (2,13), (3,14)`. Nếu chỉ tính đơn đã thanh toán, lọc trong CTE trước khi đánh số. `RANK` cho đồng hạng rồi nhảy bậc, `DENSE_RANK` giữ bậc liên tiếp.

## Tự kiểm tra

- Thêm đơn hủy mới nhất của An. Phân biệt “đơn mới nhất đã thanh toán” với “đơn mới nhất, nếu nó đã thanh toán”.
- Nếu mỗi đơn có nhiều sản phẩm, hãy tổng hợp sản phẩm về một dòng mỗi đơn trước khi nối với số tiền đơn. `SUM(DISTINCT amount)` sẽ bỏ nhầm hai đơn khác mã cùng giá.
- Đối soát tổng theo khách và theo ngày. Cả hai phải bằng **250** trước khi thay dữ liệu.

[Đọc thêm về hàm cửa sổ](https://www.postgresql.org/docs/current/tutorial-window.html)

---

[Danh sách 20 bài](./) · [Python →](./02-Python.md)
