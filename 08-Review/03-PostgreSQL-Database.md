# 03 · PostgreSQL & Database

**Ưu tiên 10/10** · Dùng ràng buộc bảo vệ dữ liệu, nạp lại an toàn và đọc kế hoạch truy vấn.

## Từ bảng tới giao dịch

Một PostgreSQL server chứa nhiều database. Trong mỗi database, schema nhóm các đối tượng như bảng, view và hàm. Dùng tên đầy đủ như `sales.orders` khi có nhiều schema.

| Thành phần | Khi thiết kế pipeline |
|---|---|
| Khóa chính, khóa ngoại | PRIMARY KEY định danh duy nhất và cấm NULL. FOREIGN KEY kiểm tra tham chiếu. Thêm NOT NULL nếu bắt buộc có cha. |
| Kiểu và ràng buộc | NUMERIC cho tiền chính xác, TIMESTAMPTZ cho thời điểm, DATE cho ngày nghiệp vụ. CHECK có thể cho qua NULL nên kết hợp NOT NULL. |
| Transaction | BEGIN mở giao dịch, COMMIT công bố, ROLLBACK hủy thay đổi. ACID gồm nguyên tử, nhất quán, cô lập và bền vững. |
| MVCC và khóa | Ở Read Committed, hai SELECT liên tiếp có thể thấy dữ liệu khác nhau sau khi phiên khác commit. Hai phiên sửa cùng dòng có thể phải chờ. |
| Index | B-tree phù hợp so sánh bằng, khoảng và sắp xếp. Mỗi index tốn dung lượng và công cập nhật. Ưu tiên theo mẫu truy vấn. |

## Thực hành · Nạp một đơn qua nhiều phiên bản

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

## Đọc kế hoạch truy vấn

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

---

[← Python](./02-Python.md) · [Danh sách 20 bài](./) · [Data Modeling →](./04-Data-Modeling.md)
