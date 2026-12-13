# 17 · Data Quality

**Ưu tiên 8.5/10** · Biến quy tắc nghiệp vụ thành truy vấn tìm dòng lỗi và quyết định có xuất báo cáo hay không.

## Chuyển yêu cầu thành quy tắc đo được

Một báo cáo có thể chạy thành công nhưng thiếu cả một ngày. Trước khi viết test, xác định phạm vi dữ liệu, ngưỡng chấp nhận, người xử lý và việc cần làm khi vi phạm.

| Chiều chất lượng | Phép kiểm tra ví dụ | Phản ứng mẫu |
|---|---|---|
| Completeness · đầy đủ | Có đủ tệp trong danh sách giao? Khóa đơn có NULL? | Chặn xuất nếu thiếu tệp bắt buộc |
| Uniqueness · duy nhất | Mỗi id chỉ có một dòng ở bảng trạng thái hiện hành | Cách ly nhóm trùng, xác định phiên bản đúng |
| Validity · hợp lệ | Tiền không âm, trạng thái nằm trong danh sách cho phép | Trả dòng lỗi cho nguồn |
| Consistency · nhất quán | Khách tham chiếu tồn tại, tổng mart khớp với fact cùng phạm vi | Khoanh vùng bước nối hoặc bộ lọc |
| Timeliness · đúng hạn | Độ trễ giữa mốc yêu cầu và lần nạp thành công | Cảnh báo khi trễ cam kết |
| Accuracy · chính xác | Đối chiếu số tiền với chứng từ hoặc nguồn tin cậy độc lập | Điều tra sai khác nghiệp vụ |

Đúng kiểu và nằm trong khoảng hợp lý chưa chứng minh chính xác. Một đơn 100 bị nhập thành 110 có thể vượt qua tất cả kiểm tra định dạng.

## Thực hành · Chặn báo cáo lỗi

Dùng Python 3 và SQLite tích hợp. Tạo `quality.py`, chạy `python3 quality.py`. Mỗi truy vấn trả **dòng vi phạm**, kết quả rỗng là đạt. Ở bài này tất cả quy tắc đều bắt buộc.

```python
import sqlite3
db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE customers(id INTEGER PRIMARY KEY);
INSERT INTO customers VALUES(1),(2);
CREATE TABLE orders(id INT, cid INT, amount INT, status TEXT);
INSERT INTO orders VALUES
 (10,1,100,'paid'),(10,1,100,'paid'),(11,2,-5,'paid'),
 (12,99,80,'unknown'),(13,2,NULL,'paid');
""")
rules = {
    "missing": "SELECT rowid FROM orders WHERE id IS NULL OR amount IS NULL",
    "duplicate": "SELECT id,COUNT(*) FROM orders GROUP BY id HAVING COUNT(*)>1",
    "negative": "SELECT id FROM orders WHERE amount<0",
    "status": """SELECT id FROM orders WHERE status IS NULL
                 OR status NOT IN ('paid','cancelled')""",
    "orphan": """SELECT o.id FROM orders o LEFT JOIN customers c ON o.cid=c.id
                 WHERE c.id IS NULL""",
    "empty": "SELECT 1 WHERE NOT EXISTS (SELECT 1 FROM orders)"
}
def check():
    errors = {}
    for name, query in rules.items():
        rows = db.execute(query).fetchall()
        if rows:
            errors[name] = rows
    print(errors or "PASS")
    return errors

first = check()
assert len(first) == 5
# Nguồn gửi lại lô đã xác minh trong bộ dữ liệu thử
with db:
    db.execute("DELETE FROM orders")
    db.executemany("INSERT INTO orders VALUES(?,?,?,?)", [
        (10,1,100,"paid"),(11,2,5,"paid"),(12,1,80,"cancelled"),(13,2,20,"paid")])
if check():
    raise SystemExit("Dừng trước khi xuất báo cáo")
revenue = db.execute("SELECT SUM(amount) FROM orders WHERE status='paid'").fetchone()[0]
print(revenue)
assert revenue == 125
```

Kỳ vọng lần đầu **5 quy tắc lỗi**, lần sau PASS và **125**. Quy tắc trùng trả một nhóm có hai dòng. Đơn 12 vi phạm hai quy tắc. Cộng số vi phạm không cho biết số dòng lỗi duy nhất. Chỉ thay dữ liệu khi đã có bản đúng từ nguồn, tránh tự đổi dấu số tiền hoặc tự điền NULL bằng 0.

## Tự làm và đối chiếu

1. Sau bước nạp lại, đổi 100 thành 110. Các quy tắc vẫn PASS nhưng tổng là 135 và assert phát hiện chênh lệch. Trong pipeline thật hãy so với tổng kiểm soát do hệ nguồn cung cấp theo ngày và loại tiền.
2. Thêm kiểm tra tỷ lệ thiếu bằng `100.0 * SUM(CASE WHEN amount IS NULL THEN 1 ELSE 0 END) / NULLIF(COUNT(*),0)`. Lô đầu là 20%. Với lô rỗng phải kiểm tra riêng.
3. Job chạy lúc 09 giờ, nguồn cập nhật lần cuối 07 giờ 45, chấp nhận trễ 60 phút. Dữ liệu đã trễ 75 phút, vượt 15 phút. Dùng cùng múi giờ và phân biệt giờ sự kiện với giờ nhận.

**Khi có sự cố.** Giữ bản báo cáo tốt gần nhất kèm nhãn thời gian. Ghi mã lô, tên quy tắc, số vi phạm và mẫu khóa đã bảo vệ. Cô lập lô lỗi, sửa nguyên nhân, nạp lại cùng phạm vi rồi đối soát trước khi công bố.

---

[← Apache Iceberg](./16-Apache-Iceberg.md) · [Danh sách 20 bài](./) · [CI/CD →](./18-CI-CD.md)
