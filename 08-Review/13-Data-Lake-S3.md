# 13 · Data Lake / S3

**Ưu tiên 9/10** · Tổ chức dữ liệu theo lớp và phân vùng để truy vấn đúng ngày với ít tệp hơn.

Một ngày có 200 tệp nhỏ. Job xử lý lại 2 tệp rồi người dùng thấy doanh thu tăng gấp đôi. Làm thế nào biết chính xác phiên bản nào nên đọc? Ta sẽ tách ba vấn đề là đặt tên đối tượng, tổ chức truy vấn và công bố dữ liệu.

Mọi bài Python dưới đây dùng Python 3.11 với thư viện chuẩn, chạy từng đoạn riêng. Chúng mô phỏng quyết định trên key và tệp cục bộ. Không tạo bucket hoặc gọi AWS. Ví dụ S3 thật được đánh dấu riêng.

## Mục lục

- [Nền tảng và ví dụ có hướng dẫn](#nền-tảng-và-ví-dụ-có-hướng-dẫn)
- [Bài tập theo chủ đề](#bài-tập-theo-chủ-đề)
- [Dự án cuối bài](#dự-án-cuối-bài)

1. [Bucket, key và URI](#1-bucket-key-và-uri)
2. [Prefix và ranh giới thư mục](#2-prefix-và-ranh-giới-thư-mục)
3. [Ngày nhận và ngày phát sinh](#3-ngày-nhận-và-ngày-phát-sinh)
4. [CSV, JSON Lines và dữ liệu dạng cột](#4-csv-json-lines-và-dữ-liệu-dạng-cột)
5. [Phân vùng và số lượng tệp](#5-phân-vùng-và-số-lượng-tệp)
6. [Thống kê min max và đọc chọn lọc](#6-thống-kê-min-max-và-đọc-chọn-lọc)
7. [Nén và kích thước tệp](#7-nén-và-kích-thước-tệp)
8. [Compaction và đối soát đa tập](#8-compaction-và-đối-soát-đa-tập)
9. [Manifest và công bố một lô](#9-manifest-và-công-bố-một-lô)
10. [Schema evolution và tương thích](#10-schema-evolution-và-tương-thích)
11. [Versioning, thời gian lưu và khôi phục](#11-versioning-thời-gian-lưu-và-khôi-phục)
12. [Kiểm tra tính toàn vẹn và truy cập](#12-kiểm-tra-tính-toàn-vẹn-và-truy-cập)

## Nền tảng và ví dụ có hướng dẫn

### Tổ chức dữ liệu để đọc đúng và ít hơn

Data lake lưu dữ liệu ở nhiều mức xử lý, có thể dùng chung cho SQL, Spark và học máy. S3 là dịch vụ lưu đối tượng. Trong bucket S3 thông thường, `silver/orders/dt=2026-01-01/part-01.parquet` là một key. Dấu gạch chéo tạo cảm giác thư mục khi liệt kê theo prefix.

| Lớp | Nội dung | Cách phục hồi khi sai |
|---|---|---|
| Bronze hoặc raw | Bản nguồn theo ngày nhận và mã lô | Giữ bản gốc để đọc lại trong thời hạn cho phép |
| Silver | Dữ liệu đúng kiểu, đã khử trùng, có khóa và ngày nghiệp vụ | Tính lại từ các lô liên quan |
| Gold | Bảng tổng hợp theo nhu cầu người dùng | Dựng lại từ silver, đối soát rồi công bố |

**Chọn định dạng.** CSV dễ trao đổi nhưng cần quy ước kiểu, dấu phân tách và trích dẫn. JSON Lines thuận tiện cho sự kiện lồng nhau. Parquet lưu theo cột, có schema và thống kê giúp trình đọc phù hợp bỏ qua nhóm dòng. Nén giúp giảm lượng đọc, đổi lại có công giải nén. Danh mục dữ liệu (catalog) mô tả bảng, schema và vị trí để engine tìm được dữ liệu.

### Thực hành · Đếm tệp phải mở

Dùng Python 3, lưu `lake.py` trong thư mục trống rồi chạy `python3 lake.py`. CSV giúp quan sát trực tiếp việc chọn đường dẫn. Thư mục cục bộ mô phỏng cấu trúc key và được tự dọn sau khi chạy.

```python
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

def query(root, day, prune):
    pattern = f"dt={day}/*.csv" if prune else "dt=*/*.csv"
    paths = sorted(root.glob(pattern))
    total = 0
    for path in paths:
        with path.open(encoding="utf-8", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["day"] == day:
                    total += int(row["amount"])
    return len(paths), total

with TemporaryDirectory() as tmp:
    root = Path(tmp) / "silver" / "orders"
    for day, values in [("2026-01-01",[100,50]), ("2026-01-02",[80,20])]:
        folder = root / f"dt={day}"
        folder.mkdir(parents=True)
        for idx, amount in enumerate(values):
            file = folder / f"part-{idx}.csv"
            file.write_text(f"day,amount\n{day},{amount}\n", encoding="utf-8")
    full = query(root, "2026-01-02", False)
    pruned = query(root, "2026-01-02", True)
    print(full, pruned)
    assert full == (4, 100) and pruned == (2, 100)
```

Lần đầu mở **4 tệp**, lần sau mở **2 tệp**, cùng tổng **100**. Đây là partition pruning do code chủ động giới hạn đường dẫn. Trong hệ SQL, cần khai báo hoặc nhận diện đúng cột phân vùng để engine làm việc này.

### Chọn partition và xử lý sự cố

1. Nếu truy vấn chủ yếu theo ngày đặt hàng, ưu tiên ngày đặt. Một đơn đặt hôm qua nhưng nhận hôm nay vào raw hôm nay, silver hôm qua. Cần ghi lại đúng phân vùng bị ảnh hưởng.
2. Thử ghi dòng ngày 02 vào thư mục ngày 01. Lần quét đủ vẫn thấy dòng đó nhưng lần pruning có thể bỏ sót. Thêm kiểm tra `path.parent.name == "dt=" + row["day"]` lúc ghi.
3. Một partition mỗi mã đơn tạo quá nhiều tệp nhỏ. Gộp tệp (compaction) giúp giảm chi phí liệt kê và mở. Tránh đọc cả bản cũ và bản gộp cùng lúc.
4. Khi công bố một lô nhiều tệp, ghi vào vị trí riêng, kiểm tra số dòng và tổng, rồi công bố danh sách tệp hợp lệ hoặc dùng commit của định dạng bảng. Không giả định nhiều thao tác ghi đối tượng là một giao dịch chung.

**Tự kiểm tra.** Nếu lọc theo ngày nhưng chỉ chọn cột amount, phân vùng giúp bỏ ngày khác, định dạng cột giúp bỏ cột khác. Hãy giải thích vì sao chỉ chuyển CSV sang Parquet chưa tự sửa được dữ liệu nạp trùng.

[Prefix của Amazon S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-prefixes.html) · [Phân vùng trong Athena](https://docs.aws.amazon.com/athena/latest/ug/partitions.html)

## Bài tập theo chủ đề

### 1. Bucket, key và URI

Trong S3 bucket thông thường, key là chuỗi nhận diện đối tượng bên trong bucket. Prefix là phần đầu của key và có thể chứa dấu gạch chéo. URI gồm scheme, tên bucket và key. Phân biệt chữ hoa chữ thường khi thiết kế tên.

**Bài 1 · Đơn giản**

Tách bucket, lớp, bảng và ngày từ URI mẫu.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
from urllib.parse import urlsplit
u = urlsplit("s3://shop-demo/silver/orders/dt=2026-01-02/p1.parquet")
layer, table, partition, name = u.path[1:].split("/")
print(u.netloc,layer,table,partition.split("=",1)[1],name)
```

Nhận shop-demo, silver, orders, 2026-01-02 và p1.parquet. Quy ước tách này chỉ đúng với layout đã thống nhất. Một key hợp lệ có thể có cấu trúc khác.

</details>

### 2. Prefix và ranh giới thư mục

Liệt kê theo prefix là so phần đầu chuỗi. Nếu bỏ dấu gạch chéo cuối, phạm vi có thể bao gồm bảng khác có tên bắt đầu giống nhau. Kết quả liệt kê lớn phải duyệt hết các trang.

**Bài 2 · Đơn giản**

So sánh hai cách chọn bảng orders từ ba key có tên gần giống.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
keys=["raw/orders/a","raw/orders_backup/b","raw/orders/2026/c"]
for prefix in ["raw/orders","raw/orders/"]:
    print([k for k in keys if k.startswith(prefix)])
```

Cách thứ nhất chọn cả backup. Cách thứ hai chỉ chọn a và c. Kiểm tra danh sách trước khi copy hoặc dọn prefix.

</details>

### 3. Ngày nhận và ngày phát sinh

Raw cần truy lại chính xác lô nhận. Silver thường phục vụ truy vấn theo ngày nghiệp vụ. Sự kiện đến muộn đi vào ngày nhận mới nhưng có thể làm thay đổi phân vùng phân tích cũ.

**Bài 3 · Đơn giản**

Đơn phát sinh lúc 16 giờ 30 UTC ngày 01, được nhận 01 giờ UTC ngày 03. Sinh hai key theo ngày địa phương Việt Nam.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
from datetime import datetime
from zoneinfo import ZoneInfo
def local(s):
    return datetime.fromisoformat(s).astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).date()
a=local("2026-01-01T16:30:00+00:00")
b=local("2026-01-03T01:00:00+00:00")
print(f"raw/orders/received={b}/batch=42/in.jsonl",f"silver/orders/dt={a}/p42.parquet")
```

Raw ngày 03, silver ngày 01. Mart theo ngày 01 phải được cập nhật. Nếu dùng ngày nhận làm ngày bán, tổng tháng có thể sai ở giao tháng.

</details>

### 4. CSV, JSON Lines và dữ liệu dạng cột

CSV cần quy ước dấu phân tách và mã hóa. JSON Lines có một đối tượng JSON trên mỗi dòng, hỗ trợ thuộc tính lồng nhau. Parquet nhóm dữ liệu theo cột trong row group, phù hợp lọc và tổng hợp chọn một số cột.

**Bài 4 · Đơn giản**

Chuẩn hóa hai bản JSON thành hai cột, phát hiện trường mới.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
import json
rows=[json.loads(x) for x in ['{"id":1,"amount":20}','{"amount":30,"id":2,"coupon":"A"}']]
print([(x["id"],x["amount"]) for x in rows])
print(set(rows[1])-set(rows[0]))
```

Hai bản (1,20) và (2,30). coupon là trường mới. Không dùng vị trí khóa JSON làm hợp đồng cột.

</details>

### 5. Phân vùng và số lượng tệp

Chọn cột thường xuất hiện trong điều kiện lọc, có đủ dữ liệu mỗi nhóm. Phân vùng nhiều chiều làm số tổ hợp tăng nhanh. Một triệu mã nhỏ không nên mặc định trở thành một triệu thư mục.

**Bài 5 · Đơn giản**

Trong 30 ngày có 24 giờ mỗi ngày, 20 tỉnh, 4 file mỗi tổ hợp. So sánh với phân vùng ngày và tỉnh giữ 4 file mỗi tổ hợp.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
for hours in (24,1):
    parts = 30*hours*20
    print(parts,parts*4)
```

14.400 phân vùng và 57.600 file so với 600 và 2.400. Giả định mọi tổ hợp có dữ liệu và số file trên mỗi nhóm cố định. Lựa chọn còn tùy truy vấn cần theo giờ hay ngày.

</details>

### 6. Thống kê min max và đọc chọn lọc

Một engine có thể dùng thống kê Parquet để loại row group không thể chứa giá trị cần tìm. Khoảng giao nhau chỉ cho biết có khả năng khớp. Sau đó vẫn phải lọc từng dòng.

**Bài 6 · Trung bình**

Các nhóm có biên 1–50, 51–100, 101–150 và không có thống kê. Khi lọc giá từ 70 đến 90 cần đọc nhóm nào?

<details>
<summary>Xem cách làm và kết quả</summary>

```python
groups = [(1,50),(51,100),(101,150),None]
print([i for i,g in enumerate(groups,1) if g is None or (g[1]>=70 and g[0]<=90)])
```

Nhóm 2 và 4. Không có thống kê thì không đủ căn cứ để loại. Sắp xếp dữ liệu có thể làm khoảng min max hẹp hơn nếu phù hợp kiểu truy vấn.

</details>

### 7. Nén và kích thước tệp

Nén giảm byte truyền nhưng tốn CPU. Nhiều tệp rất nhỏ tạo nhiều thao tác mở, liệt kê và lập lịch. Một tệp quá lớn với codec khó chia có thể giới hạn song song. Kích thước mục tiêu phải đo theo engine.

**Bài 7 · Trung bình**

Nén 1.000 dòng giống nhau và so sánh độ lớn, kiểm tra giải nén khớp.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
import gzip
raw = b"id,state\n"+b"1,paid\n"*1000
packed=gzip.compress(raw)
assert gzip.decompress(packed)==raw
print(len(raw),len(packed),round(len(packed)/len(raw),3))
```

Dữ liệu gốc 7.009 byte. Tệp nén nhỏ hơn nhiều vì lặp. Dữ liệu ngẫu nhiên có thể không giảm tương tự. Đây là phép thử gzip trên văn bản, không suy ra tỷ lệ nén Parquet.

</details>

### 8. Compaction và đối soát đa tập

Gộp file cần bảo toàn từng lần xuất hiện có nghĩa của dòng. So set sẽ bỏ qua số lần trùng. Có thể đo count, tổng, checksum theo nhóm và so đa tập ở quy mô mẫu.

**Bài 8 · Trung bình**

Hai tệp chứa các mã A, A và B. Kiểm tra một thao tác gộp đã vô tình loại một A.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
from collections import Counter
before=[["A","A"],["B"]]
flat=[x for f in before for x in f]
candidate=["A","B"]
print(set(flat)==set(candidate), Counter(flat)==Counter(candidate), Counter(flat)-Counter(candidate))
```

So set trả True, so đa tập trả False. Thiếu một A. Sau khi xác nhận bản gộp, chuyển tập file được đọc sang bản mới một cách có kiểm soát.

</details>

### 9. Manifest và công bố một lô

Một manifest liệt kê đúng file cấu thành phiên bản đã xác minh. Reader đọc danh sách này thay vì quét mọi đối tượng đang được ghi. Ngoài đường dẫn nên có kích thước, số dòng, checksum và phiên bản schema.

**Bài 9 · Trung bình**

Kho có cả file cũ và file gộp. So tổng quét mọi file với tổng đọc manifest.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
objects={"old/a":100,"old/b":80,"new/ab":180}
manifest={"version":2,"files":["new/ab"]}
print(sum(objects.values()),sum(objects[k] for k in manifest["files"]))
```

Quét toàn bộ ra 360, phiên bản 2 ra 180. Để chống hai writer cùng sửa con trỏ, cần cơ chế điều phối hoặc cập nhật có điều kiện, hay một định dạng bảng hỗ trợ commit.

</details>

### 10. Schema evolution và tương thích

Thêm cột nullable thường tương thích với bản cũ khi reader hỗ trợ. Đổi nghĩa, thu hẹp kiểu hoặc đổi đơn vị có thể phá kết quả. Catalog mô tả cách đọc nhưng chỉnh catalog không tự chuyển đổi file cũ.

**Bài 10 · Trung bình**

Một lô lưu tiền theo đồng và một lô lưu theo nghìn đồng. Đưa về đơn vị đồng.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
rows=[{"v":1,"amount":80000},{"v":2,"amount":100}]
factors={1:1,2:1000}
print(sum(r["amount"]*factors[r["v"]] for r in rows))
```

Tổng 180.000 đồng. Với version lạ, dừng để xác minh. Khi chuyển định dạng, giữ dữ liệu gốc cho tới khi hoàn tất đối soát và hết thời hạn cần phục hồi.

</details>

### 11. Versioning, thời gian lưu và khôi phục

Khi bật versioning, cùng một key có thể có nhiều phiên bản. Một thao tác xóa thông thường có thể thêm dấu xóa, còn phiên bản cũ vẫn chiếm dung lượng. Lifecycle có thể chuyển lớp lưu trữ hay hết hạn bản cũ. Phải phối hợp với thời hạn đọc lại của bảng.

**Bài 11 · Trung bình**

Ba phiên bản có dung lượng 10, 12, 9 MiB. Reader hiện chỉ dùng bản cuối. Tính dung lượng các phiên bản dữ liệu và phần có thể xem xét dọn.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
sizes=[10,12,9]
print(sum(sizes),sum(sizes[:-1]))
```

31 MiB, có 22 MiB không hiện hành. Trước khi dọn kiểm tra tham chiếu, thời hạn lưu, snapshot và yêu cầu phục hồi. Con số chưa gồm các chi phí metadata.

</details>

### 12. Kiểm tra tính toàn vẹn và truy cập

So checksum cùng thuật toán ở nguồn và đích để phát hiện thay đổi byte. ETag không luôn là MD5 của toàn bộ nội dung, nhất là tải multipart. Quyền liệt kê bucket và đọc object cần được cấu hình riêng.

**Bài 12 · Trung bình**

Tạo SHA-256 cho dữ liệu có và không có xuống dòng cuối, giải thích vì sao nhìn trong editor giống nhau nhưng kiểm tra lệch.

<details>
<summary>Xem cách làm và kết quả</summary>

```python
from hashlib import sha256
a,b=b"amount\n80\n",b"amount\n80"
print(sha256(a).hexdigest()==sha256(b).hexdigest(),a.splitlines()==b.splitlines())
```

False và True. Kiểm checksum tệp thô trước biến đổi, kiểm giá trị và khóa sau chuyển định dạng. Người đọc báo cáo không nhất thiết cần quyền đọc mọi vùng raw.

</details>

## Dự án cuối bài

### Công bố dữ liệu theo phiên bản, giữ bản tốt khi lô mới lỗi

Thư mục có hai lần chạy cùng ngày. Bạn cần kiểm tra số dòng trước khi đọc phiên bản mới, và có thể chọn lại phiên bản cũ. Dùng Python trong thư mục tạm.

<details>
<summary>Chương trình mẫu và phép thử lỗi</summary>

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import json

def publish(root, version, amounts, expected_count):
    folder=root/f"v{version}"
    folder.mkdir()
    paths=[]
    for i,amt in enumerate(amounts):
        item=folder/f"part-{i}.json"
        item.write_text(json.dumps({"amount":amt}))
        paths.append(str(item.relative_to(root)))
    if len(paths)!=expected_count:
        raise ValueError("Lô chưa đủ")
    manifest=folder/"manifest.json"
    manifest.write_text(json.dumps(paths))
    tmp=root/"current.tmp"
    tmp.write_text(str(manifest.relative_to(root)))
    tmp.replace(root/"current")

def read(root):
    manifest=root/(root/"current").read_text()
    return sum(json.loads((root/k).read_text())["amount"]
               for k in json.loads(manifest.read_text()))

with TemporaryDirectory() as d:
    root=Path(d)
    publish(root,1,[100,80],2)
    try:
        publish(root,2,[120],2)
    except ValueError:
        assert read(root)==180
    publish(root,3,[120,80],2)
    assert read(root)==200
    print(read(root))
```

Sau v2 thiếu tệp, reader vẫn thấy 180. Khi v3 đủ tệp thì thấy 200. Bản hỏng còn trong thư mục nhưng không được tham chiếu. Thử đổi current về v1/manifest.json để mô phỏng phục hồi.

</details>

**Giới hạn.** Đổi tên cục bộ trong cùng filesystem với một writer là mô phỏng. Không chuyển nguyên lệnh replace thành chuỗi copy rồi delete trên S3 và coi đó là giao dịch nguyên tử. Khi đưa lên cloud cần kiểm soát cạnh tranh, lưu manifest bất biến, kiểm tra quyền, tính toàn vẹn và cách thu hồi file mồ côi.

[↑ Mục lục](#mục-lục)

---

[← Apache Spark / PySpark](./12-Apache-Spark-PySpark.md) · [Danh sách 20 bài](./) · [AWS →](./14-AWS.md)
