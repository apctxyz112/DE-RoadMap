# 05 · Data Warehouse

**Ưu tiên 10/10** · Đi từ dữ liệu nguồn tới bảng báo cáo có thể đối soát và tính lại theo ngày.

## Đi từ nguồn tới chỉ số

Hệ thống bán hàng tối ưu cho ghi từng giao dịch (OLTP). Kho dữ liệu tích hợp lịch sử từ nhiều nguồn, phục vụ đọc, lọc và tổng hợp trên nhiều bản ghi (OLAP). Một data mart phục vụ một nhóm nhu cầu như doanh thu hoặc tồn kho.

| Lớp | Mục đích | Ví dụ kiểm tra |
|---|---|---|
| Raw | Lưu bản nhận được, thời gian nạp, nguồn và mã lô để truy vết | Đủ tệp và số dòng nguồn chưa? |
| Staging | Ép kiểu, chuẩn hóa trạng thái, chọn bản hợp lệ | Một phiên bản hiện hành mỗi mã đơn? |
| Core | Fact và dimension dùng chung giữa các nhóm | Có giao dịch thiếu khóa khách không? |
| Mart | Chốt công thức chỉ số và cấp tổng hợp cho báo cáo | Tổng từng ngày có khớp fact không? |

**Hợp đồng chỉ số.** Bài này tính tổng tiền các đơn hiện ở trạng thái paid theo ngày đặt đã quy về giờ Việt Nam. Mỗi đơn chỉ có một đồng tiền và một lần thanh toán. Nếu nghiệp vụ cần doanh thu tại ngày thanh toán hoặc trừ hoàn tiền tại ngày hoàn, cần dữ liệu sự kiện thanh toán và hoàn tiền riêng.

- Doanh thu cộng được qua ngày và khách. Tồn kho cuối ngày cộng qua kho tại cùng thời điểm, cộng dồn qua ngày sẽ đếm lại hàng.
- Giá trị đơn trung bình (AOV) bằng tổng tiền chia số đơn đã thanh toán. Để tổng hợp theo tháng, cộng tử số và mẫu số riêng.
- Phân vùng ngày hỗ trợ bỏ qua dữ liệu ngoài khoảng cần đọc. Lưu dạng cột giúp chỉ đọc cột cần thiết. Xem kế hoạch và lượng dữ liệu quét trước khi tối ưu.

## Thực hành · Xây lại báo cáo khi có đơn hủy muộn

Lưu `warehouse.py`, chạy `python3 warehouse.py`. SQLite mô phỏng các lớp logic, không mô phỏng hiệu năng kho phân tán. Dữ liệu đầu vào là bản hiện hành mỗi đơn.

```python
import sqlite3
db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE raw_orders(id INTEGER PRIMARY KEY, day TEXT, state TEXT, amount INT);
INSERT INTO raw_orders VALUES
 (1,'2026-01-01',' PAID ',100),(2,'2026-01-01','paid',50),
 (3,'2026-01-02','paid',90),(4,'2026-01-02','cancelled',70);
CREATE VIEW stg AS SELECT id,day,lower(trim(state)) AS state,amount FROM raw_orders;
CREATE VIEW fact_paid AS SELECT id,day,amount FROM stg WHERE state='paid';
CREATE TABLE mart(day TEXT PRIMARY KEY, orders INT, revenue INT);
""")

def rebuild(day):
    with db:
        db.execute("DELETE FROM mart WHERE day=?", (day,))
        db.execute("""INSERT INTO mart SELECT day,COUNT(*),SUM(amount)
                      FROM fact_paid WHERE day=? GROUP BY day""", (day,))

for day in ("2026-01-01", "2026-01-02"):
    rebuild(day)
print(db.execute("SELECT * FROM mart ORDER BY day").fetchall())
print(db.execute("SELECT SUM(revenue)*1.0/NULLIF(SUM(orders),0) FROM mart").fetchone())
db.execute("UPDATE raw_orders SET state='cancelled' WHERE id=2")
rebuild("2026-01-01")
rebuild("2026-01-01")
assert db.execute("SELECT SUM(revenue) FROM mart").fetchone()[0] == 190
assert db.execute("SELECT SUM(amount) FROM fact_paid").fetchone()[0] == 190
```

Ngày đầu có 2 đơn và 150, ngày sau 1 đơn và 90. AOV toàn kỳ là **80**. Trung bình đơn giản của 75 và 90 là 82,5 vì đã cho hai ngày trọng số bằng nhau. Khi hủy đơn 2, tổng còn **190** dù tính lại hai lần.

## Bài tự làm

1. Hủy cả đơn 3 rồi dựng lại ngày 02. Ngày này biến mất vì không còn fact. Để luôn hiện số 0, tạo bảng lịch và LEFT JOIN với mart.
2. Chuyển một đơn sang ngày khác. Cần tính lại **cả ngày cũ và ngày mới**. Nếu chỉ nạp ngày mới, tổng bị thừa.
3. Khi báo cáo lệch, so sánh theo từng ngày từ raw tới mart, theo dõi mã đơn bị loại và thời điểm cập nhật cuối. Kiểm tra cả số dòng, số khóa duy nhất và tổng tiền. Tổng toàn kỳ có thể đúng dù hai ngày bị phân loại nhầm.

[Đọc thêm về thiết kế mô hình sao](https://learn.microsoft.com/en-us/power-bi/guidance/star-schema)

---

[← Data Modeling](./04-Data-Modeling.md) · [Danh sách 20 bài](./) · [ETL / ELT →](./06-ETL-ELT.md)
