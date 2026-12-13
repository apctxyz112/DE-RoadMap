# 06 · ETL / ELT

**Ưu tiên 10/10** · Nạp tăng dần, cập nhật đơn cũ và chứng minh chạy lại không sinh bản sao.

Một job nạp đơn lúc nửa đêm dừng sau khi đã ghi 90% dữ liệu. Nếu chạy lại, làm sao biết có mất đơn hay bị ghi hai lần? Hãy coi mỗi bước của pipeline là một hợp đồng có đầu vào, đầu ra, điều kiện thành công và cách phục hồi.

Các đoạn Python chạy độc lập bằng Python 3.11. Trước khi chạy, ghi dự đoán số dòng vào, số dòng bị loại, số bản ghi đích và mốc đọc cuối. Hai lô có cùng số dòng không nhất thiết tạo cùng trạng thái.

## Mục lục

- [Nền tảng và ví dụ có hướng dẫn](#nền-tảng-và-ví-dụ-có-hướng-dẫn)
- [Bài tập theo chủ đề](#bài-tập-theo-chủ-đề)
- [Dự án cuối bài](#dự-án-cuối-bài)

1. [Ranh giới giữa trích xuất, biến đổi và nạp](#1-ranh-giới-giữa-trích-xuất-biến-đổi-và-nạp)
2. [Snapshot và tải toàn phần](#2-snapshot-và-tải-toàn-phần)
3. [Phân trang có thứ tự](#3-phân-trang-có-thứ-tự)
4. [Chuẩn hóa và cách ly](#4-chuẩn-hóa-và-cách-ly)
5. [Append, upsert và thay phân vùng](#5-append-upsert-và-thay-phân-vùng)
6. [Idempotency và nhận diện lô](#6-idempotency-và-nhận-diện-lô)
7. [Mốc cao và dữ liệu trễ](#7-mốc-cao-và-dữ-liệu-trễ)
8. [Xóa cứng và tombstone](#8-xóa-cứng-và-tombstone)
9. [Schema drift và hợp đồng dữ liệu](#9-schema-drift-và-hợp-đồng-dữ-liệu)
10. [Backfill và phụ thuộc phía sau](#10-backfill-và-phụ-thuộc-phía-sau)
11. [Điểm lỗi giữa ghi và đánh dấu hoàn thành](#11-điểm-lỗi-giữa-ghi-và-đánh-dấu-hoàn-thành)
12. [Quan sát và ngưỡng công bố](#12-quan-sát-và-ngưỡng-công-bố)

## Nền tảng và ví dụ có hướng dẫn

### Quyết định xử lý ở đâu

| Luồng | Ví dụ | Đánh đổi |
|---|---|---|
| ETL · Extract → Transform → Load | Python đọc CSV, bỏ trường nhạy cảm, ép kiểu, nạp bảng sạch | Kiểm soát dữ liệu trước khi vào đích. Nếu bỏ dữ liệu gốc thì khó xử lý lại. |
| ELT · Extract → Load → Transform | Nạp vào staging rồi dùng SQL tạo bảng phân tích | Dễ thay đổi logic trên dữ liệu đã lưu, phải kiểm soát quyền và chi phí lưu, tính toán. |

Một hệ thống có thể kết hợp cả hai. Ví dụ ẩn dữ liệu riêng tư trước khi nạp, sau đó mới tổng hợp doanh thu bằng SQL. Batch xử lý lô hữu hạn, streaming xử lý luồng liên tục. Đây là quyết định riêng với vị trí biến đổi.

### Sáu quyết định trước khi nạp

1. **Khóa** nào định danh bản ghi và cột nào xác định phiên bản mới hơn?
2. **Full load** dựng lại toàn bộ, đơn giản với bảng nhỏ. **Incremental** chỉ lấy thay đổi, cần mốc đã xử lý và cách nhận biết xóa.
3. **Append** thêm sự kiện mới, **upsert** thêm hoặc cập nhật theo khóa, **replace partition** xây lại một phân vùng hoàn chỉnh.
4. **Idempotency** nghĩa là áp cùng lô nhiều lần vẫn cho cùng trạng thái nghiệp vụ. Thử bằng cách phát lại và so cả nội dung lẫn số dòng.
5. **Checkpoint** chỉ tiến khi đầu ra đã ghi thành công. Nếu nằm ở hệ khác, thiết kế ghi đích chịu được phát lại.
6. **Backfill** là chạy lại một khoảng lịch sử. Chọn khoảng nửa mở, kiểm tra phụ thuộc phía sau và tránh lấy ngày hiện tại để thay cho ngày cần xử lý.

### Thực hành · Giả lập lô bị gián đoạn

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

### Bẫy cần tự giải thích

- Thử gửi sự kiện 6 trước rồi mới gửi 5. Hàm bỏ qua 5. Cách trên đòi hỏi nguồn giao đủ mọi thay đổi đến mốc đã xác nhận. Đừng dùng MAX tùy tiện trên luồng đến sai thứ tự.
- Nếu nguồn chỉ có thời gian cập nhật, dùng cặp `(updated_at, id)` để phân trang có thứ tự. Với cập nhật đến trễ, đọc chồng một khoảng rồi khử trùng theo phiên bản, định kỳ đối soát ngoài khoảng đó.
- Xóa cứng không còn dòng cho truy vấn theo thời gian. Cần cờ xóa, nhật ký thay đổi hoặc so sánh ảnh chụp đầy đủ.
- Khi vận hành, lưu mã lô, mốc đầu/cuối, số đọc, số ghi, số loại và thời lượng. Thử lại có giới hạn cho lỗi tạm thời. Dữ liệu sai cấu trúc cần cách ly hoặc sửa nguồn.

[Tham khảo giao dịch trong sqlite3](https://docs.python.org/3/library/sqlite3.html#transaction-control)

## Bài tập theo chủ đề

### 1. Ranh giới giữa trích xuất, biến đổi và nạp

Extract nhận dữ liệu và mô tả phạm vi. Transform thực hiện quy tắc kiểu, khóa, hợp lệ và nghiệp vụ. Load quyết định ghi thêm, cập nhật hay thay thế. Cùng một pipeline có thể làm sạch sơ bộ trước kho và tính chỉ số trong kho.

**Bài 1 · Đơn giản**

API trả mã, email và tiền. Chỉ cần doanh thu. Chọn cột ngay khi nhận rồi biến đổi ở đích.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
raw = [{"id":"01","email":"a@example.invalid","amount":"120"}]
stage = [{k:r[k] for k in ("id","amount")} for r in raw]
print(stage, sum(int(r["amount"]) for r in stage))
```

Staging giữ mã 01 và tiền dạng chuỗi, tổng sau ép kiểu là 120. Giảm dữ liệu nhạy cảm đi qua các lớp và tránh ghi cả payload vào log.

</details>

### 2. Snapshot và tải toàn phần

Full load đơn giản khi bảng nhỏ và ảnh chụp nhất quán. Việc thay đích ngay khi bắt đầu làm người đọc thấy dữ liệu rỗng hoặc dở dang. Có thể nạp bản mới, kiểm tra rồi mới chuyển sang bản ấy.

**Bài 2 · Đơn giản**

Đích đang có hai mã. Nguồn báo có ba mã nhưng mới giao hai. Có nên thay đích?

<details>
<summary>Xem cách làm và kết quả</summary>

```python
current = {1:100,2:80}
candidate = {1:120,3:50}
expected = 3
if len(candidate) == expected:
    current = candidate
print(current)
```

Vẫn còn 1 giá 100 và 2 giá 80. Kiểm đếm là điều kiện cần. Trong thực tế thêm kiểm tra khóa, tổng, trạng thái hoàn thành và phiên bản ảnh chụp.

</details>

### 3. Phân trang có thứ tự

OFFSET có thể bỏ dòng nếu tập nguồn thay đổi giữa các trang. Với cột thời gian trùng nhau, dùng cặp (updated_at,id) để sắp xếp và đọc tiếp. Khóa này phải xác định thứ tự duy nhất trong phạm vi ảnh chụp.

**Bài 3 · Đơn giản**

Có ba bản ở giờ 10 và một bản ở giờ 11. Sau mốc (10,2), lấy hai dòng kế.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
rows = [(10,1),(10,2),(10,3),(11,4)]
print([r for r in sorted(rows) if r>(10,2)][:2])
```

(10,3) và (11,4). Nếu chỉ dùng thời gian lớn hơn 10, mã 3 bị bỏ sót. Cần thêm số thứ tự sự kiện nếu cùng khóa có nhiều lần sửa tại cùng timestamp.

</details>

### 4. Chuẩn hóa và cách ly

Tách lỗi cấp lô như thiếu cột khỏi lỗi cấp dòng như tiền không phải số. Ghi được vị trí, mã lỗi và mã lô để xử lý lại có chọn lọc. Tổng số hợp lệ và số lỗi phải bằng đầu vào trước khử trùng.

**Bài 4 · Đơn giản**

Phân loại chuỗi 20, -2, rỗng và 0, cho phép 0.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
good, bad = [], []
for i,value in enumerate(["20","-2","","0"],1):
    if value.isascii() and value.isdecimal():
        good.append(int(value))
    else:
        bad.append((i,"amount"))
print(good,bad)
```

Hai giá trị hợp lệ 20 và 0. Dòng 2, 3 cần cách ly. Nếu hệ thống có hoàn tiền âm hợp lệ, tách theo loại giao dịch trước khi áp quy tắc.

</details>

### 5. Append, upsert và thay phân vùng

Append phù hợp sự kiện bất biến khi có cơ chế chống trùng. Upsert giữ phiên bản hiện hành theo khóa. Thay phân vùng yêu cầu dữ liệu đầy đủ trong phần thay thế.

**Bài 5 · Đơn giản**

Bản đầu A 100, B 50. Một delta chỉ chứa A 120. So sánh ba cách ghi.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
old = {"A":100,"B":50}
delta = {"A":120}
print(sum(old.values())+sum(delta.values()),sum((old|delta).values()),sum(delta.values()))
```

Append rồi cộng mù thành 270, upsert thành 170, thay toàn bộ bằng delta chỉ còn 120. Nếu 120 là sự kiện thu bổ sung, phải thay đổi cách mô hình hóa.

</details>

### 6. Idempotency và nhận diện lô

Idempotent nghĩa là cùng dữ liệu áp nhiều lần vẫn có cùng tác động mong muốn. Khóa lô giúp phát hiện lặp toàn lô. Khóa sự kiện bảo vệ khi hai lô chứa phần giao nhau.

**Bài 6 · Trung bình**

Lô 1 nhận e1 và e2, lô 2 nhận lại e2 rồi thêm e3. Tính tổng đúng và chặn cùng mã khác nội dung.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
out = {}
for batch in [[("e1",20),("e2",50)],[("e2",50),("e3",30)]]:
    for key,value in batch:
        if key in out and out[key]!=value:
            raise ValueError("Xung đột")
        out[key]=value
print(len(out),sum(out.values()))
```

3 sự kiện, tổng 100. Nếu chỉ kiểm mã lô thì vẫn ghi e2 hai lần vì hai batch khác tên.

</details>

### 7. Mốc cao và dữ liệu trễ

High watermark của lần nạp là biên nguồn đã xử lý. Đọc chồng lấn một số ngày giúp nhận cập nhật trễ nhưng cần khử trùng và không bảo đảm bắt mọi sửa đổi quá cũ.

**Bài 7 · Trung bình**

Mốc là ngày 10, cuối lô là ngày 12. Đọc lại ngày 9 và 10 cùng phần mới. Mã nào trễ quá phạm vi?

<details>
<summary>Xem cách làm và kết quả</summary>

```python
rows = [(8,"A"),(9,"B"),(10,"C"),(11,"D"),(12,"E"),(13,"F")]
print([k for d,k in rows if 9<=d<=12])
```

B, C, D, E. A cần đối soát lịch sử hoặc CDC, F thuộc lượt sau. Quy định rõ biên gồm hay loại khi chuyển từ ngày sang timestamp.

</details>

### 8. Xóa cứng và tombstone

Một dòng biến mất trong delta có thể chỉ là chưa thay đổi. Muốn kết luận xóa phải có sự kiện xóa rõ ràng hoặc so với snapshot hoàn chỉnh. Đích nên ghi nhớ phiên bản xóa để không hồi sinh bản cũ.

**Bài 8 · Trung bình**

Áp ba sự kiện của A theo thứ tự rev 1, 3 xóa, 2 cập nhật.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
latest = {}
for key,rev,value in [("A",1,100),("A",3,None),("A",2,150)]:
    if key not in latest or rev>latest[key][0]:
        latest[key]=(rev,value)
print({k:v for k,(r,v) in latest.items() if v is not None},latest)
```

Đích hiển thị rỗng, metadata giữ A phiên bản 3. Trong ví dụ None là tín hiệu xóa đã thỏa thuận, không áp cách này cho cột cho phép giá trị thiếu.

</details>

### 9. Schema drift và hợp đồng dữ liệu

Thêm cột tùy chọn thường có thể tương thích. Đổi tên cột hay đổi đơn vị tiền có thể phá logic dù kiểu dữ liệu giữ nguyên. Kiểm tra schema, đơn vị, múi giờ và phiên bản hợp đồng trước khi nạp.

**Bài 9 · Trung bình**

Nhận hai tiêu đề khác nhau, phát hiện cột bắt buộc bị mất và cột mới.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
required={"id","amount"}
for names in [{"id","amount","note"},{"id","price"}]:
    print(sorted(required-names),sorted(names-required))
```

Lô đầu chỉ thêm note. Lô sau thiếu amount và thêm price. Dừng hoặc dùng ánh xạ đã xác nhận, không tự suy đoán price cùng nghĩa.

</details>

### 10. Backfill và phụ thuộc phía sau

Backfill tái xử lý dữ liệu lịch sử. Phải truyền ngày nghiệp vụ và phiên bản logic rõ ràng. Nếu một giá trị thay đổi, kiểm tra cả cửa sổ trượt, số lũy kế và chỉ số tháng.

**Bài 10 · Trung bình**

Ngày 5 được sửa. Với trung bình trượt 3 ngày tính đến ngày hiện tại, phải cập nhật những ngày đầu ra nào?

<details>
<summary>Xem cách làm và kết quả</summary>

```python
day = 5
print([end for end in range(1,11) if end-2<=day<=end])
```

Ngày 5, 6, 7. Muốn tính lại đủ cần đọc từ ngày 3. Với lũy kế toàn kỳ, ảnh hưởng có thể kéo dài tới cuối kỳ.

</details>

### 11. Điểm lỗi giữa ghi và đánh dấu hoàn thành

Nếu commit đích và checkpoint ở hai hệ, có thể mất kết nối giữa hai thao tác. Ghi mốc quá sớm có nguy cơ mất dữ liệu. Ghi mốc sau cho phép phát lại, cần đích chịu được ghi lặp.

**Bài 11 · Trung bình**

Một bản e1 giá 50 đã ghi rồi job chết trước checkpoint. So sánh nạp vào danh sách và ánh xạ khóa khi chạy lại.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
a,b=[],{}
for attempt in [1,2]:
    a.append(50)
    b["e1"]=50
print(sum(a),sum(b.values()))
```

Danh sách 100, ánh xạ 50. Trên DB cần ràng buộc hoặc giao dịch phù hợp để hai lần chạy đồng thời không chèn trùng.

</details>

### 12. Quan sát và ngưỡng công bố

Theo dõi số dòng vào, số cách ly, bản phát lại, số khóa sửa, độ trễ nguồn và thời lượng từng bước. Không giả định số dòng đích bằng số sự kiện khi đã khử trùng.

**Bài 12 · Trung bình**

Có 1000 dòng, 15 lỗi, 25 phát lại, còn 960 hợp lệ duy nhất. Dừng nếu tỷ lệ lỗi vượt 1%.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
incoming,bad,duplicates,unique=1000,15,25,960
balanced = incoming==bad+duplicates+unique
print(balanced,100*bad/incoming,balanced and bad/incoming<=0.01)
```

Cân bằng đúng, tỷ lệ lỗi 1,5%, không đạt điều kiện công bố. Với lô không có dòng, cần xử lý riêng theo hợp đồng giao tệp.

</details>

## Dự án cuối bài

### Một luồng thay đổi có thể chạy lại

Dùng Python và SQLite. Cần duy trì bảng trạng thái đơn, kể cả phiên bản xóa. Một lô có thể phát lại hoặc đến sai thứ tự. Không bỏ lô 2 chỉ vì đã nhận lô 3. Nếu một dòng không hợp lệ, không được đánh dấu lô đã xử lý.

<details>
<summary>Lời giải chạy bằng Python 3</summary>

```python
import sqlite3
db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE done(batch TEXT PRIMARY KEY);
CREATE TABLE fact(id TEXT PRIMARY KEY,rev INT NOT NULL,
                  amount INT CHECK(amount>=0),deleted INT NOT NULL);
""")

def apply(batch, rows):
    with db:
        if db.execute("SELECT 1 FROM done WHERE batch=?",(batch,)).fetchone():
            return
        for oid,rev,amount in rows:
            db.execute("""INSERT INTO fact VALUES(?,?,?,?)
                ON CONFLICT(id) DO UPDATE SET rev=excluded.rev,
                amount=excluded.amount,deleted=excluded.deleted
                WHERE excluded.rev>fact.rev""", (oid,rev,amount,int(amount is None)))
        db.execute("INSERT INTO done VALUES(?)",(batch,))

def total():
    return db.execute("SELECT COALESCE(SUM(amount),0) FROM fact WHERE deleted=0").fetchone()[0]

apply("1",[("A",1,100),("B",1,50)])
apply("3",[("B",3,None)])
apply("2",[("B",2,70),("A",2,120)])
apply("2",[("B",2,70),("A",2,120)])
assert total()==120
try:
    apply("4",[("A",3,130),("C",1,-10)])
except sqlite3.IntegrityError:
    assert total()==120
assert db.execute("SELECT COUNT(*) FROM done").fetchone()[0]==3
apply("4",[("A",3,130),("C",1,10)])
print(total())
assert total()==140
```

Tổng lần lượt 150, 100, 120, 120. Lô 4 lỗi không để lại cập nhật A, sau khi sửa tổng là 140. Sổ done giả định lô thành công là bất biến. Nếu nguồn tái sử dụng mã lô cho dữ liệu khác, lưu thêm checksum và báo xung đột. Ví dụ có một writer, trong vận hành cần xử lý cạnh tranh và xung đột cùng phiên bản.

</details>

**Tự kiểm tra.** Xóa điều kiện so rev trong bản thử. B được phục hồi sai về 70 khi lô 2 đến. Giải thích vì sao mã lô chống phát lại nhưng không thể thay thế phiên bản nghiệp vụ.

[↑ Mục lục](#mục-lục)

---

[← Data Warehouse](./05-Data-Warehouse.md) · [Danh sách 20 bài](./) · [Git / GitHub →](./07-Git-GitHub.md)
