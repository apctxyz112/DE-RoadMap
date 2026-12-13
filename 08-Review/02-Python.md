# 02 · Python

**Ưu tiên 10/10** · Đọc dữ liệu từng dòng, chuẩn hóa kiểu, tách bản ghi lỗi và kiểm tra kết quả bằng code.

## Những kỹ năng dùng hằng ngày

| Việc cần làm | Cách chọn trong Python |
|---|---|
| Giữ thứ tự, tra cứu, tìm trùng | `list` giữ thứ tự, `dict` ánh xạ khóa sang giá trị, `set` kiểm tra đã gặp. Khóa của dict phải duy nhất nên ghi đè có thể che lỗi. |
| Đọc tệp lớn | `with open(...)` đóng tệp kể cả khi lỗi. Vòng lặp và `yield` xử lý dần. `list(reader)` nạp hết lên RAM. |
| Đổi kiểu | CSV thường trả chuỗi. Dùng `int` cho số tiền nguyên, `Decimal("0.1")` cho tiền thập phân. Kiểm tra riêng giá trị trống, số 0 và None. |
| Xử lý thời gian | Đọc ISO 8601 có múi giờ, quy đổi UTC khi lưu. Khi lập báo cáo, quy đổi múi giờ nghiệp vụ trước khi lấy ngày. |
| Dữ liệu lồng nhau | `json.loads` đọc chuỗi JSON, `json.dump` ghi đối tượng. Tách mảng sản phẩm thành bảng dòng hàng có khóa đơn. |
| Tổ chức mã | Hàm biến đổi nhận dữ liệu và trả kết quả. Tách đọc/ghi, cấu hình và ghi log để kiểm thử từng phần. |

Khi gọi API, đặt timeout, kiểm tra mã phản hồi, duyệt trang đến hết và ghi nhận vị trí đã nạp. Chỉ thử lại lỗi tạm thời với số lần giới hạn và khoảng chờ tăng dần. Đọc khóa truy cập từ biến môi trường. Tránh ghi toàn bộ phản hồi có thông tin cá nhân vào log.

## Thực hành · Từ CSV thô tới hai luồng kết quả

Dùng Python 3.10+ trong thư mục trống. Lưu thành `clean.py` và chạy `python3 clean.py`. Dự đoán các mã được giữ trước khi chạy. Quy ước giữ lần **hợp lệ đầu tiên** của mỗi đơn, cho phép số tiền 0.

```python
import csv
import io
import json
from pathlib import Path

RAW = """id,status,amount
1, PAID ,100
2,cancelled,50
3,paid,abc
1,paid,100
4,paid,-1
5,paid,0
3,paid,80
"""

def normalize(row):
    order_id = int(row["id"])
    amount = int(row["amount"])
    status = row["status"].strip().lower()
    if order_id <= 0 or amount < 0 or status not in {"paid", "cancelled"}:
        raise ValueError("Ngoài miền hợp lệ")
    return {"id": order_id, "status": status, "amount": amount}

def process(stream):
    seen = set()
    reader = csv.DictReader(stream)
    if reader.fieldnames != ["id", "status", "amount"]:
        raise ValueError("Sai tiêu đề CSV")
    for line, row in enumerate(reader, start=2):
        try:
            if None in row or None in row.values():
                raise ValueError("Sai số cột")
            item = normalize(row)
            if item["id"] in seen:
                raise ValueError("Trùng mã")
            seen.add(item["id"])
            yield "ok", item
        except ValueError as exc:
            yield "bad", {"line": line, "reason": str(exc)}

if __name__ == "__main__":
    total = valid = invalid = 0
    with (
        Path("clean.jsonl").open("w", encoding="utf-8") as out,
        Path("rejects.jsonl").open("w", encoding="utf-8") as bad,
    ):
        for kind, item in process(io.StringIO(RAW)):
            if kind == "ok":
                valid += 1
                if item["status"] == "paid":
                    total += item["amount"]
                target = out
            else:
                invalid += 1
                target = bad
            print(json.dumps(item, ensure_ascii=False), file=target)
    print(valid, invalid, total)
    assert (valid, invalid, total) == (4, 3, 180)
```

Mở hai tệp JSON Lines. Mỗi dòng là một đối tượng độc lập. Các mã sạch theo thứ tự là 1, 2, 5, 3. Dòng 4 sai kiểu số nên chưa chiếm mã 3. Dòng 5 trùng, dòng 6 âm. Đơn 2 hợp lệ về cấu trúc nhưng bị loại khỏi doanh thu.

## Thử sửa và chẩn đoán

1. Đổi `abc` thành `20`. Mã 3 bây giờ giữ 20, bản ghi 80 thành trùng. Cập nhật kỳ vọng tổng thành **120** và kiểm tra số dòng lỗi.
2. Đổi `amount` ở tiêu đề thành `price`. Chương trình dừng cả lô vì thiếu trường bắt buộc. Phân biệt lỗi cấu trúc lô và lỗi một dòng.
3. Đọc tệp thật bằng `with open("orders.csv", encoding="utf-8-sig", newline="") as stream:` rồi truyền `stream` vào `process`. Nếu khóa lên đến hàng triệu, `seen` vẫn tăng theo số mã. Có thể dùng bảng staging và ràng buộc duy nhất trong DB.

**Tự đánh giá.** Bạn cần giải thích được vì sao bắt riêng ValueError, vì sao dùng chế độ ghi mới khi chạy lại và vì sao kiểm thử bằng assert không thay thế kiểm tra dữ liệu đầu vào. Khi vận hành, ghi tệp tạm rồi công bố sau khi kiểm tra thành công để tránh tệp ghi dở.

[Tài liệu csv của Python](https://docs.python.org/3/library/csv.html)

---

[← SQL](./01-SQL.md) · [Danh sách 20 bài](./) · [PostgreSQL & Database →](./03-PostgreSQL-Database.md)
