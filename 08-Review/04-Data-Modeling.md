# 04 · Data Modeling

**Ưu tiên 10/10** · Chọn độ chi tiết, vẽ quan hệ và xử lý thay đổi lịch sử mà không nhân doanh thu.

## Bắt đầu từ câu hỏi nghiệp vụ

Cửa hàng muốn biết bán được bao nhiêu theo sản phẩm và thành phố **tại thời điểm mua**. Mỗi đơn có thể chứa nhiều mặt hàng. Viết grain (mỗi dòng đại diện điều gì) trước khi chọn cột.

| Bảng | Một dòng | Khóa và thuộc tính |
|---|---|---|
| orders | Một đơn | order_id, customer_id, ordered_at, shipping_fee |
| order_lines | Một dòng trong đơn | (order_id, line_no), product_id, qty, unit_price |
| dim_customer | Một phiên bản khách | customer_sk, customer_id, city, valid_from, valid_to |
| dim_product | Một sản phẩm | product_sk, product_id, category |
| fact_sales | Một dòng bán hàng | (order_id, line_no), customer_sk, product_sk, date_key, qty, line_amount |

- **OLTP** thường chuẩn hóa để tránh cập nhật thông tin khách ở nhiều nơi. 1NF giữ giá trị nguyên tử, 2NF loại phụ thuộc vào một phần khóa ghép, 3NF loại phụ thuộc bắc cầu giữa các thuộc tính không khóa theo cách hiểu thực hành.
- **Mô hình sao** đặt fact ở giữa, dimension mô tả các chiều phân tích. Snowflake tách tiếp chiều như danh mục thành bảng riêng, giảm lặp nhưng cần thêm phép nối.
- Giá bán là giá chốt trên dòng hàng. Lấy giá hiện tại trong danh mục sẽ viết lại lịch sử. Phí giao hàng ở cấp đơn cần fact riêng hoặc quy tắc phân bổ.
- Một khách có nhiều đơn. Quan hệ nhiều-nhiều giữa đơn và sản phẩm đi qua bảng dòng hàng. Mã sản phẩm có thể lặp trong cùng đơn nên cần `line_no`.
- Khóa nghiệp vụ `customer_id` đến từ nguồn. Khóa thay thế `customer_sk` do kho cấp, phân biệt nhiều phiên bản của một khách.

## Thực hành · Lịch sử chuyển nơi ở

Lưu thành `model.py`, chạy `python3 model.py` bằng Python 3. Khách A chuyển từ Hà Nội sang Đà Nẵng ngày 01/02. Hãy tự tính doanh thu từng nơi trước khi chạy.

```python
import sqlite3
db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE dim_customer(sk INTEGER PRIMARY KEY, cid TEXT, city TEXT,
                          start_day TEXT, end_day TEXT);
INSERT INTO dim_customer VALUES
 (1,'A','Hà Nội','2026-01-01','2026-02-01'),
 (2,'A','Đà Nẵng','2026-02-01',NULL);
CREATE TABLE lines(oid INT, line_no INT, cid TEXT, day TEXT,
                   qty INT, price INT, PRIMARY KEY(oid,line_no));
INSERT INTO lines VALUES
 (11,1,'A','2026-01-31',2,50),(11,2,'A','2026-01-31',1,30),
 (12,1,'A','2026-02-01',1,80);
CREATE VIEW matched AS
SELECT l.*, d.sk, d.city FROM lines l LEFT JOIN dim_customer d
 ON l.cid=d.cid AND l.day>=d.start_day
 AND (l.day<d.end_day OR d.end_day IS NULL);
""")
print(db.execute("SELECT city,SUM(qty*price) FROM matched GROUP BY city").fetchall())
check = """SELECT oid,line_no,COUNT(sk) FROM matched
           GROUP BY oid,line_no HAVING COUNT(sk)<>1"""
assert db.execute(check).fetchall() == []
print(db.execute("SELECT SUM(qty*price) FROM lines JOIN dim_customer USING(cid)").fetchone())
```

Kết quả đúng là Hà Nội **130**, Đà Nẵng **80**. Phép nối chỉ theo mã khách cho **420** vì mỗi dòng bán khớp hai phiên bản. Khoảng hiệu lực `[start_day, end_day)` gồm đầu, loại cuối nên giao dịch đúng ngày chuyển chỉ khớp bản mới.

## Khi nào giữ lịch sử?

- **SCD 1** ghi đè, phù hợp sửa lỗi chính tả tên. **SCD 2** đóng bản cũ và thêm bản mới khi cần phân tích theo quá khứ. Khi dựng fact, lưu sk đã tra tại ngày bán.
- Thử đổi ngày kết thúc bản cũ sang `2026-02-02`. Kiểm tra thất bại vì dòng đơn 12 khớp hai lần. Đổi sang `2026-01-31` để thấy trường hợp không khớp. LEFT JOIN giữ dòng thiếu chiều để phát hiện lỗi.
- Nếu dimension đến muộn, tạm gán khóa “chưa biết”, theo dõi số dòng và cập nhật lại khi có dữ liệu. Không âm thầm bỏ giao dịch.

**Tự kiểm tra.** Đơn 11 phí 10, đơn 12 phí 5. Nối phí vào mỗi dòng rồi cộng được 25, trong khi đúng là 15. Muốn tính số đơn từ fact này, dùng `COUNT(DISTINCT oid)`. Muốn tính giá bán bình quân một sản phẩm, chia tổng tiền cho tổng số lượng.

[Tham khảo kỹ thuật mô hình chiều](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/)

---

[← PostgreSQL & Database](./03-PostgreSQL-Database.md) · [Danh sách 20 bài](./) · [Data Warehouse →](./05-Data-Warehouse.md)
