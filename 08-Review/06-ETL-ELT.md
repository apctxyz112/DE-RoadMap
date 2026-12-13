# 06 · ETL / ELT

**Ưu tiên 10/10** · Nạp tăng dần, cập nhật đơn cũ và chứng minh chạy lại không sinh bản sao.

## Quyết định xử lý ở đâu

| Luồng | Ví dụ | Đánh đổi |
|---|---|---|
| ETL · Extract → Transform → Load | Python đọc CSV, bỏ trường nhạy cảm, ép kiểu, nạp bảng sạch | Kiểm soát dữ liệu trước khi vào đích. Nếu bỏ dữ liệu gốc thì khó xử lý lại. |
| ELT · Extract → Load → Transform | Nạp vào staging rồi dùng SQL tạo bảng phân tích | Dễ thay đổi logic trên dữ liệu đã lưu, phải kiểm soát quyền và chi phí lưu, tính toán. |

Một hệ thống có thể kết hợp cả hai. Ví dụ ẩn dữ liệu riêng tư trước khi nạp, sau đó mới tổng hợp doanh thu bằng SQL. Batch xử lý lô hữu hạn, streaming xử lý luồng liên tục. Đây là quyết định riêng với vị trí biến đổi.

## Sáu quyết định trước khi nạp

1. **Khóa** nào định danh bản ghi và cột nào xác định phiên bản mới hơn?
2. **Full load** dựng lại toàn bộ, đơn giản với bảng nhỏ. **Incremental** chỉ lấy thay đổi, cần mốc đã xử lý và cách nhận biết xóa.
3. **Append** thêm sự kiện mới, **upsert** thêm hoặc cập nhật theo khóa, **replace partition** xây lại một phân vùng hoàn chỉnh.
4. **Idempotency** nghĩa là áp cùng lô nhiều lần vẫn cho cùng trạng thái nghiệp vụ. Thử bằng cách phát lại và so cả nội dung lẫn số dòng.
5. **Checkpoint** chỉ tiến khi đầu ra đã ghi thành công. Nếu nằm ở hệ khác, thiết kế ghi đích chịu được phát lại.
6. **Backfill** là chạy lại một khoảng lịch sử. Chọn khoảng nửa mở, kiểm tra phụ thuộc phía sau và tránh lấy ngày hiện tại để thay cho ngày cần xử lý.

## Thực hành · Giả lập lô bị gián đoạn

Lưu `load.py`, chạy `python3 load.py`. Mỗi thay đổi có số thứ tự toàn cục tăng dần `seq`, mã đơn và số tiền. Cùng một đơn có thể xuất hiện ở nhiều lô.

```python
import sqlite3
db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE target(id INT PRIMARY KEY, amount INT NOT NULL, seq INT NOT NULL);
CREATE TABLE checkpoint(last_seq INT NOT NULL);
INSERT INTO checkpoint VALUES(0);
""")

def show():
    mark = db.execute("SELECT last_seq FROM checkpoint").fetchone()[0]
    rows = db.execute("SELECT * FROM target ORDER BY id").fetchall()
    print(mark, rows)
    return mark, rows

def load(events, fail=False):
    with db:
        mark = db.execute("SELECT last_seq FROM checkpoint").fetchone()[0]
        for seq, oid, amount in sorted(events):
            if seq <= mark:
                continue
            db.execute("""INSERT INTO target VALUES (?,?,?)
              ON CONFLICT(id) DO UPDATE SET amount=excluded.amount,seq=excluded.seq
              WHERE excluded.seq>target.seq""", (oid, amount, seq))
            mark = seq
        if fail:
            raise RuntimeError("Mất kết nối giả lập trước khi lưu mốc")
        db.execute("UPDATE checkpoint SET last_seq=?", (mark,))

a = [(1, 101, 100), (2, 102, 80)]
b = [(3, 101, 120), (4, 103, 50)]
load(a)
before = show()
try:
    load(b, fail=True)
except RuntimeError as exc:
    print(exc)
assert show() == before
load(b)
after = show()
load(a + b)
assert show() == after == (4, [(101,120,3),(102,80,2),(103,50,4)])
```

Sau lỗi mốc vẫn là **2** và tiền vẫn là **180** vì giao dịch bị hủy. Sau khi thử lại mốc là **4**, ba đơn có tổng **250**. Điều kiện phiên bản ở đích còn giúp bảo vệ khi chủ động lùi checkpoint để nạp bù.

## Bẫy cần tự giải thích

- Thử gửi sự kiện 6 trước rồi mới gửi 5. Hàm bỏ qua 5. Cách trên đòi hỏi nguồn giao đủ mọi thay đổi đến mốc đã xác nhận. Đừng dùng MAX tùy tiện trên luồng đến sai thứ tự.
- Nếu nguồn chỉ có thời gian cập nhật, dùng cặp `(updated_at, id)` để phân trang có thứ tự. Với cập nhật đến trễ, đọc chồng một khoảng rồi khử trùng theo phiên bản, định kỳ đối soát ngoài khoảng đó.
- Xóa cứng không còn dòng cho truy vấn theo thời gian. Cần cờ xóa, nhật ký thay đổi hoặc so sánh ảnh chụp đầy đủ.
- Khi vận hành, lưu mã lô, mốc đầu/cuối, số đọc, số ghi, số loại và thời lượng. Thử lại có giới hạn cho lỗi tạm thời. Dữ liệu sai cấu trúc cần cách ly hoặc sửa nguồn.

[Tham khảo giao dịch trong sqlite3](https://docs.python.org/3/library/sqlite3.html#transaction-control)

---

[← Data Warehouse](./05-Data-Warehouse.md) · [Danh sách 20 bài](./) · [Git / GitHub →](./07-Git-GitHub.md)
