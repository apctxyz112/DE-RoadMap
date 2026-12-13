# 02 · Python

**Ưu tiên 10/10** · Đọc dữ liệu từng dòng, chuẩn hóa kiểu, tách bản ghi lỗi và kiểm tra kết quả bằng code.

Một API gửi mã đơn dạng chuỗi, tiền có dấu thập phân và một mảng sản phẩm. Nếu ép tất cả sang số, mã `001` sẽ mất số 0. Nếu dùng float, tổng có thể sai khi so sánh chính xác. Mục tiêu của bài là làm chủ từng quyết định từ đọc nguồn tới ghi đích.

Dùng Python 3.11. Tạo thư mục lab trống trên Codespaces, chạy `python3 -m venv .venv` rồi `source .venv/bin/activate`. Kiểm tra `python -c "import sys; print(sys.executable)"`. Các ví dụ dùng thư viện chuẩn và chạy độc lập bằng `python ten_file.py`. Khi dùng gói ngoài, cài qua `python -m pip` trong môi trường này và lưu phiên bản để tái tạo.

## Mục lục

- [Nền tảng và ví dụ có hướng dẫn](#nền-tảng-và-ví-dụ-có-hướng-dẫn)
- [Bài tập theo chủ đề](#bài-tập-theo-chủ-đề)
- [Dự án cuối bài](#dự-án-cuối-bài)

1. [Kiểu dữ liệu và giá trị thiếu](#1-kiểu-dữ-liệu-và-giá-trị-thiếu)
2. [Tiền và quy tắc làm tròn](#2-tiền-và-quy-tắc-làm-tròn)
3. [Danh sách và ánh xạ khóa](#3-danh-sách-và-ánh-xạ-khóa)
4. [Hàm và trạng thái bị chia sẻ](#4-hàm-và-trạng-thái-bị-chia-sẻ)
5. [CSV có dấu phẩy trong trường](#5-csv-có-dấu-phẩy-trong-trường)
6. [Chuẩn hóa JSON lồng nhau](#6-chuẩn-hóa-json-lồng-nhau)
7. [Iterator và chia lô](#7-iterator-và-chia-lô)
8. [Thời gian có múi giờ](#8-thời-gian-có-múi-giờ)
9. [Phân trang API và vòng lặp vô hạn](#9-phân-trang-api-và-vòng-lặp-vô-hạn)
10. [Thử lại có giới hạn](#10-thử-lại-có-giới-hạn)
11. [Đọc ghi database và rollback](#11-đọc-ghi-database-và-rollback)
12. [Kiểm thử và công bố tệp](#12-kiểm-thử-và-công-bố-tệp)

## Nền tảng và ví dụ có hướng dẫn

### Những kỹ năng dùng hằng ngày

| Việc cần làm | Cách chọn trong Python |
|---|---|
| Giữ thứ tự, tra cứu, tìm trùng | `list` giữ thứ tự, `dict` ánh xạ khóa sang giá trị, `set` kiểm tra đã gặp. Khóa của dict phải duy nhất nên ghi đè có thể che lỗi. |
| Đọc tệp lớn | `with open(...)` đóng tệp kể cả khi lỗi. Vòng lặp và `yield` xử lý dần. `list(reader)` nạp hết lên RAM. |
| Đổi kiểu | CSV thường trả chuỗi. Dùng `int` cho số tiền nguyên, `Decimal("0.1")` cho tiền thập phân. Kiểm tra riêng giá trị trống, số 0 và None. |
| Xử lý thời gian | Đọc ISO 8601 có múi giờ, quy đổi UTC khi lưu. Khi lập báo cáo, quy đổi múi giờ nghiệp vụ trước khi lấy ngày. |
| Dữ liệu lồng nhau | `json.loads` đọc chuỗi JSON, `json.dump` ghi đối tượng. Tách mảng sản phẩm thành bảng dòng hàng có khóa đơn. |
| Tổ chức mã | Hàm biến đổi nhận dữ liệu và trả kết quả. Tách đọc/ghi, cấu hình và ghi log để kiểm thử từng phần. |

Khi gọi API, đặt timeout, kiểm tra mã phản hồi, duyệt trang đến hết và ghi nhận vị trí đã nạp. Chỉ thử lại lỗi tạm thời với số lần giới hạn và khoảng chờ tăng dần. Đọc khóa truy cập từ biến môi trường. Tránh ghi toàn bộ phản hồi có thông tin cá nhân vào log.

### Thực hành · Từ CSV thô tới hai luồng kết quả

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

### Thử sửa và chẩn đoán

1. Đổi `abc` thành `20`. Mã 3 bây giờ giữ 20, bản ghi 80 thành trùng. Cập nhật kỳ vọng tổng thành **120** và kiểm tra số dòng lỗi.
2. Đổi `amount` ở tiêu đề thành `price`. Chương trình dừng cả lô vì thiếu trường bắt buộc. Phân biệt lỗi cấu trúc lô và lỗi một dòng.
3. Đọc tệp thật bằng `with open("orders.csv", encoding="utf-8-sig", newline="") as stream:` rồi truyền `stream` vào `process`. Nếu khóa lên đến hàng triệu, `seen` vẫn tăng theo số mã. Có thể dùng bảng staging và ràng buộc duy nhất trong DB.

**Tự đánh giá.** Bạn cần giải thích được vì sao bắt riêng ValueError, vì sao dùng chế độ ghi mới khi chạy lại và vì sao kiểm thử bằng assert không thay thế kiểm tra dữ liệu đầu vào. Khi vận hành, ghi tệp tạm rồi công bố sau khi kiểm tra thành công để tránh tệp ghi dở.

[Tài liệu csv của Python](https://docs.python.org/3/library/csv.html)

## Bài tập theo chủ đề

### 1. Kiểu dữ liệu và giá trị thiếu

Python coi cả 0, None, chuỗi rỗng và danh sách rỗng là falsy. Kiểm tra `if not x` sẽ gộp chúng. Mã định danh có số 0 đầu thường nên là chuỗi. Số lượng cần phép cộng mới nên chuyển sang số.

**Bài 1 · Đơn giản**

Tách đúng số 0 khỏi dữ liệu thiếu trong danh sách gồm None, chuỗi trống, chuỗi 0 và chuỗi 12.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
raw = [None, "", "0", "12"]
values = [int(x) for x in raw if x is not None and x.strip() != ""]
print(values, sum(values))
```

Kết quả [0, 12] và 12. Nếu thay bộ lọc bằng if int(x), giá trị 0 bị loại, None còn gây lỗi.

</details>

### 2. Tiền và quy tắc làm tròn

float lưu nhị phân gần đúng. Dùng Decimal từ chuỗi gốc hoặc đơn vị tiền nhỏ nhất khi cần chính xác. Cần chốt thời điểm làm tròn, vì làm tròn từng dòng có thể khác làm tròn tổng.

**Bài 2 · Đơn giản**

Tính hai khoản 1.005 theo quy tắc ROUND_HALF_UP đến hai chữ số, so sánh hai cách.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
from decimal import Decimal as D, ROUND_HALF_UP
def money(x):
    return x.quantize(D("0.01"), rounding=ROUND_HALF_UP)
xs = [D("1.005"), D("1.005")]
print(sum(map(money,xs)), money(sum(xs)))
```

2.02 và 2.01. Sai khác một xu đến từ quy tắc nghiệp vụ, không thể sửa bằng tăng số chữ số hiển thị.

</details>

### 3. Danh sách và ánh xạ khóa

list biểu diễn chuỗi sự kiện, tuple có thể làm khóa ghép nếu phần tử băm được, set kiểm tra thành viên, dict tra cứu theo khóa. Gán dict bằng một mã lặp chỉ giữ giá trị gán cuối.

**Bài 3 · Đơn giản**

Tính tổng theo cặp vùng và ngày thay vì ghi đè giao dịch đầu.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
from collections import defaultdict
totals = defaultdict(int)
for region, day, value in [("HN",1,80),("HN",1,30),("DN",1,20)]:
    totals[region,day] += value
print(dict(totals))
```

HN ngày 1 có 110, DN có 20. Bộ nhớ tăng theo số nhóm, khác với lưu mọi giao dịch.

</details>

### 4. Hàm và trạng thái bị chia sẻ

Tham số mặc định được tạo khi định nghĩa hàm. Nếu đặt mặc định là một danh sách rồi append, hai lần gọi độc lập có thể dùng chung dữ liệu. Type hint mô tả giao diện, Python không tự kiểm tra dữ liệu đầu vào theo hint.

**Bài 4 · Đơn giản**

Viết hàm thêm mã lỗi và kiểm tra hai lần gọi giữ hai danh sách độc lập.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
def add_error(code: str, errors: list[str] | None = None) -> list[str]:
    if errors is None:
        errors = []
    errors.append(code)
    return errors
assert add_error("missing") == ["missing"]
assert add_error("bad") == ["bad"]
```

Cả hai assert qua. Nếu truyền danh sách thật, hàm cố ý thay đổi danh sách đó. Muốn tránh tác dụng phụ, trả danh sách mới.

</details>

### 5. CSV có dấu phẩy trong trường

CSV có thể chứa dấu phân cách hoặc xuống dòng bên trong dấu nháy. Dùng csv.DictReader để ánh xạ theo tên cột. Khi đọc tệp thật, newline rỗng để thư viện xử lý xuống dòng.

**Bài 5 · Đơn giản**

Đọc tên Chi, An như một trường và giữ mã 001.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
import csv, io
s = 'id,name,amount\n001,"Chi, An",80\n'
row = next(csv.DictReader(io.StringIO(s)))
print(row["id"], row["name"], int(row["amount"]))
```

Có ba cột. split theo dấu phẩy sẽ tạo bốn mảnh. Phát hiện đổi tiêu đề trước khi xử lý cả lô.

</details>

### 6. Chuẩn hóa JSON lồng nhau

json.loads giải mã văn bản, json.dumps tạo chuỗi. Khi tách mảng thành bảng chi tiết phải giữ khóa cha và khóa dòng. Nếu mảng rỗng, muốn giữ thông tin đơn hãy lưu thêm bảng cha riêng.

**Bài 6 · Trung bình**

Chuyển hai đơn, một có hai sản phẩm và một rỗng thành các dòng hàng.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
import json
orders = json.loads('[{"id":1,"items":["A","B"]},{"id":2,"items":[]}]')
lines = [(o["id"],i,sku) for o in orders for i,sku in enumerate(o["items"],1)]
print(lines, len(orders))
```

Hai dòng (1,1,A), (1,2,B) nhưng có 2 đơn. Không thể đếm số đơn từ riêng bảng chi tiết nếu mảng có thể rỗng.

</details>

### 7. Iterator và chia lô

Iterator cung cấp phần tử theo yêu cầu, khi đã đọc hết không tự quay về đầu. Hàm chứa yield tạm dừng và tiếp tục tại lần lấy kế tiếp. Đọc theo lô giúp giữ bộ nhớ trong phạm vi kích thước lô.

**Bài 7 · Trung bình**

Chia 7 mã thành lô 3 mà không bỏ phần dư.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
from itertools import islice
def batches(rows, size):
    if size <= 0:
        raise ValueError("size")
    it = iter(rows)
    while chunk := list(islice(it,size)):
        yield chunk
print(list(batches(range(1,8),3)))
```

Các lô [1,2,3], [4,5,6], [7]. list bên ngoài chỉ dùng xem mẫu, job lớn nên ghi từng chunk ngay trong vòng lặp.

</details>

### 8. Thời gian có múi giờ

Datetime naive thiếu thông tin để xác định thời điểm toàn cầu. Datetime aware có offset. astimezone đổi cách biểu diễn cùng thời điểm. replace(tzinfo=...) chỉ gắn thông tin vùng, không thực hiện đổi giờ.

**Bài 8 · Trung bình**

Một đơn lúc 17 giờ 05 UTC ngày 01 thuộc ngày nào ở Việt Nam?

<details>
<summary>Xem cách làm và kết quả</summary>

```python
from datetime import datetime
from zoneinfo import ZoneInfo
ts = datetime.fromisoformat("2026-01-01T17:05:00+00:00")
print(ts.astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).isoformat())
```

2026-01-02T00:05:00+07:00. Chuyển giờ trước khi dùng date để đặt thư mục theo ngày nghiệp vụ.

</details>

### 9. Phân trang API và vòng lặp vô hạn

Một API có thể trả cursor cho trang kế. Không giả định trang ngắn là trang cuối. Ghi dấu trang đã xử lý, phát hiện cursor lặp và chỉ cập nhật tiến độ bền vững sau khi ghi đích thành công.

**Bài 9 · Trung bình**

Giả lập hai trang, trang cuối trả None. Sau đó đổi con trỏ cuối thành chính nó và dự đoán lỗi.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
pages = {"start": ([1,2],"b"), "b": ([3],None)}
def fetch(token):
    seen = set()
    while token is not None:
        if token in seen:
            raise RuntimeError("Cursor lặp")
        seen.add(token)
        rows, token = pages[token]
        yield from rows
print(list(fetch("start")))
```

Nhận [1,2,3]. Với cursor lặp, chương trình dừng có chủ đích trước khi tải vô hạn. Trong API thật cần timeout và xem hợp đồng mã phản hồi.

</details>

### 10. Thử lại có giới hạn

Phân biệt lỗi mạng tạm thời, dữ liệu không hợp lệ và lỗi lập trình. Chỉ bắt loại có cách xử lý. Đặt giới hạn cho số lần thử và tổng thời gian. Một POST tạo bản ghi cần cơ chế chống tạo lặp khi phản hồi bị mất.

**Bài 10 · Trung bình**

Giả lập hai timeout rồi thành công ở lần thứ ba. Không ngủ thật trong khi test.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
def retry(call, wait, limit=3):
    for k in range(limit):
        try:
            return call()
        except TimeoutError:
            if k+1 == limit:
                raise
            wait(2**k)
responses = iter([None,None,80])
def get():
    x = next(responses)
    if x is None:
        raise TimeoutError
    return x
print(retry(get, print))
```

In 1, 2, 80. Thay print bằng hàm chờ ở môi trường chạy thật. Nếu gặp ValueError, lỗi đi thẳng ra ngoài để sửa đầu vào.

</details>

### 11. Đọc ghi database và rollback

Truyền tham số qua placeholder, không ghép dữ liệu trực tiếp vào SQL. executemany thực thi cùng lệnh cho nhiều bộ giá trị. Với SQLite trong ví dụ, with db commit khi thành công và rollback khi có ngoại lệ.

**Bài 11 · Trung bình**

Nạp hai dòng trùng khóa trong một giao dịch. Đo số dòng còn lại khi lỗi.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
import sqlite3
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE t(id INTEGER PRIMARY KEY)")
try:
    with db:
        db.executemany("INSERT INTO t VALUES(?)", [(1,), (1,)])
except sqlite3.IntegrityError:
    print(db.execute("SELECT COUNT(*) FROM t").fetchone())
db.close()
```

Kết quả (0,). Bắt lỗi bên ngoài with để giao dịch nhìn thấy lỗi và hoàn tác. Context manager của connection ở đây không tự đóng kết nối.

</details>

### 12. Kiểm thử và công bố tệp

Job có thể dừng sau khi ghi nửa tệp. Ghi ra tệp tạm cùng hệ thống tệp, kiểm tra trước khi thay đường dẫn đích. Việc đổi tên cục bộ không tự cung cấp giao dịch cho nhiều tệp trên S3.

**Bài 12 · Trung bình**

Tạo bản kết quả cũ, thử xuất dữ liệu rỗng và chứng minh bản cũ còn nguyên.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
from pathlib import Path
from tempfile import TemporaryDirectory
with TemporaryDirectory() as d:
    dest = Path(d)/"sales.csv"
    dest.write_text("old",encoding="utf-8")
    tmp = dest.with_suffix(".tmp")
    tmp.write_text("",encoding="utf-8")
    if tmp.stat().st_size > 0:
        tmp.replace(dest)
    assert dest.read_text() == "old"
```

Thử ghi chuỗi new vào tệp tạm và đổi kỳ vọng. Trong job thật, kiểm tra schema và tổng, ghi log mã lô, số dòng và thời gian. Kích thước lớn hơn 0 chưa chứng minh dữ liệu đúng.

</details>

## Dự án cuối bài

### Từ nhiều trang sự kiện tới báo cáo theo ngày

Một đơn có thể đổi trạng thái, bản cũ có thể đến sau và timestamp ở UTC. Giữ phiên bản lớn nhất mỗi đơn, chuyển sang ngày Việt Nam, chỉ cộng paid và trả danh sách mã lỗi. Tự giải trước khi xem chương trình. Dùng Python 3.11, lưu vào `report.py`.

| Trang | Mã | Phiên bản | Giờ UTC ngày 01/01 | Tiền | Trạng thái |
|---|---|---:|---|---:|---|
| 1 | A | 1 | 16 giờ | 100 | paid |
| 1 | B | 1 | 18 giờ | 80 | paid |
| 2 | A | 2 | 16 giờ | 100 | cancelled |
| 2 | B | 2 | 18 giờ | 90 | paid |
| 2 | C | 1 | 19 giờ | sai | paid |
| 3 | B | 1 | 18 giờ | 80 | paid |

<details>
<summary>Chương trình và kiểm thử phát lại</summary>

```python
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

pages = [
    [("A",1,16,"100","paid"),("B",1,18,"80","paid")],
    [("A",2,16,"100","cancelled"),("B",2,18,"90","paid"),
     ("C",1,19,"sai","paid")],
    [("B",1,18,"80","paid")]
]

def report(batches):
    latest = {}
    rejected = set()
    for batch in batches:
        for oid,rev,hour,raw,state in batch:
            try:
                value = int(raw)
                if value < 0 or state not in {"paid","cancelled"}:
                    raise ValueError
                ts = datetime.fromisoformat(f"2026-01-01T{hour:02d}:00:00+00:00")
            except ValueError:
                rejected.add((oid,rev))
                continue
            row = (rev,ts,value,state)
            if oid in latest and rev == latest[oid][0] and row != latest[oid]:
                raise ValueError("Cùng phiên bản khác nội dung")
            if oid not in latest or rev > latest[oid][0]:
                latest[oid] = row
    result = defaultdict(int)
    for rev,ts,value,state in latest.values():
        if state == "paid":
            day = ts.astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).date().isoformat()
            result[day] += value
    return dict(result), sorted(rejected)

expected = ({"2026-01-02":90}, [("C",1)])
assert report(pages) == report(pages + pages) == expected
assert report([]) == ({}, [])
print(report(pages))
```

Bản 2 của A phải loại A khỏi báo cáo. Nếu lọc paid trước khi chọn phiên bản, 100 sẽ xuất hiện sai. Bản 1 của B đến muộn không được ghi đè 90. Chương trình giữ **bản hợp lệ mới nhất**, nên khi bản mới sai có thể còn dữ liệu cũ. Nếu nghiệp vụ không chấp nhận điều này, cách ly cả mã và chặn công bố khi có lỗi.

</details>

**Tự đánh giá.** Thêm hai trường hợp thử. Đổi thời điểm B sang 16 giờ ở cả hai phiên bản để tổng chuyển về ngày 01. Thêm một bản B phiên bản 2 giá 95 để xác nhận chương trình phát hiện xung đột. Giải thích khi nào cần chuyển dict latest sang bảng staging có index.

[↑ Mục lục](#mục-lục)

---

[← SQL](./01-SQL.md) · [Danh sách 20 bài](./) · [PostgreSQL & Database →](./03-PostgreSQL-Database.md)
