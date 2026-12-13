# 05 · Data Warehouse

**Ưu tiên 10/10** · Đi từ dữ liệu nguồn tới bảng báo cáo có thể đối soát và tính lại theo ngày.

Kho dữ liệu phải trả lời được “doanh thu tháng trước là bao nhiêu” và “vì sao con số hôm nay khác con số đã gửi hôm qua”. Muốn trả lời cả hai, cần quy tắc tính, lịch sử, dữ liệu nguồn và phiên bản của báo cáo.

Các bài dùng SQL độc lập với SQLite hoặc PostgreSQL. Dùng Python 3 nếu chưa có SQL client, đặt từng truy vấn vào chuỗi q rồi chạy `import sqlite3; print(sqlite3.connect(":memory:").execute(q).fetchall())`. Các tình huống kiến trúc yêu cầu tự chọn phương án trước khi mở lời giải.

## Mục lục

- [Nền tảng và ví dụ có hướng dẫn](#nền-tảng-và-ví-dụ-có-hướng-dẫn)
- [Bài tập theo chủ đề](#bài-tập-theo-chủ-đề)
- [Dự án cuối bài](#dự-án-cuối-bài)

1. [OLTP, OLAP và tải hỗn hợp](#1-oltp-olap-và-tải-hỗn-hợp)
2. [Kho, hồ và lakehouse](#2-kho-hồ-và-lakehouse)
3. [Kiến trúc theo lớp và truy vết](#3-kiến-trúc-theo-lớp-và-truy-vết)
4. [Bảng fact nguyên tử và mart](#4-bảng-fact-nguyên-tử-và-mart)
5. [Chiều dùng chung giữa các nguồn](#5-chiều-dùng-chung-giữa-các-nguồn)
6. [Chỉ số, mẫu số và đơn vị tiền](#6-chỉ-số-mẫu-số-và-đơn-vị-tiền)
7. [Lịch báo cáo và ngày không phát sinh](#7-lịch-báo-cáo-và-ngày-không-phát-sinh)
8. [Dữ liệu đến muộn và phạm vi tính lại](#8-dữ-liệu-đến-muộn-và-phạm-vi-tính-lại)
9. [Lưu dạng cột và loại bỏ dữ liệu không cần](#9-lưu-dạng-cột-và-loại-bỏ-dữ-liệu-không-cần)
10. [Phân phối dữ liệu trên nhiều nút](#10-phân-phối-dữ-liệu-trên-nhiều-nút)
11. [Công bố nhất quán và phân quyền](#11-công-bố-nhất-quán-và-phân-quyền)
12. [Đối soát hai chiều và sửa quá khứ](#12-đối-soát-hai-chiều-và-sửa-quá-khứ)

## Nền tảng và ví dụ có hướng dẫn

### Đi từ nguồn tới chỉ số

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

### Thực hành · Xây lại báo cáo khi có đơn hủy muộn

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

### Bài tự làm

1. Hủy cả đơn 3 rồi dựng lại ngày 02. Ngày này biến mất vì không còn fact. Để luôn hiện số 0, tạo bảng lịch và LEFT JOIN với mart.
2. Chuyển một đơn sang ngày khác. Cần tính lại **cả ngày cũ và ngày mới**. Nếu chỉ nạp ngày mới, tổng bị thừa.
3. Khi báo cáo lệch, so sánh theo từng ngày từ raw tới mart, theo dõi mã đơn bị loại và thời điểm cập nhật cuối. Kiểm tra cả số dòng, số khóa duy nhất và tổng tiền. Tổng toàn kỳ có thể đúng dù hai ngày bị phân loại nhầm.

[Đọc thêm về thiết kế mô hình sao](https://learn.microsoft.com/en-us/power-bi/guidance/star-schema)

## Bài tập theo chủ đề

### 1. OLTP, OLAP và tải hỗn hợp

OLTP phục vụ nhiều giao dịch nhỏ với tính nhất quán khi ghi. OLAP quét nhiều bản ghi để tổng hợp theo chiều. Báo cáo dài có thể tranh tài nguyên với ứng dụng bán hàng. Bản sao đọc giảm tải đọc nhưng chưa giải quyết lịch sử nhiều nguồn và định nghĩa chỉ số.

**Bài 1 · Đơn giản**

Cần hiển thị trạng thái đơn ngay sau mua và doanh thu 24 tháng theo tỉnh. Chọn nơi đọc cho mỗi màn hình.

<details>
<summary>Xem cách làm và kết quả</summary>

Đọc trạng thái từ hệ giao dịch với mức nhất quán phù hợp. Báo cáo 24 tháng dùng kho có fact theo dòng đơn và chiều địa lý theo thời gian.

Ghi rõ độ trễ tối đa của báo cáo, chẳng hạn 30 phút. Hiển thị thời điểm dữ liệu gần nhất để người dùng không nhầm với trạng thái thời gian thực.

</details>

### 2. Kho, hồ và lakehouse

Data lake lưu tệp linh hoạt. Warehouse quản lý dữ liệu phân tích với SQL, kiểm soát truy cập và mô hình dùng chung. Lakehouse bổ sung cơ chế quản lý bảng, phiên bản và giao dịch trên kho tệp. Một tổ chức có thể dùng cả ba cách trong các lớp khác nhau.

**Bài 2 · Đơn giản**

Nguồn gồm JSON sự kiện chưa ổn định và báo cáo tài chính tổng hợp. Đặt dữ liệu ở đâu?

<details>
<summary>Xem cách làm và kết quả</summary>

Giữ JSON gốc theo lô trong vùng raw có thời hạn lưu. Chuẩn hóa kiểu vào bảng được quản lý. Công bố báo cáo từ mart có kiểm tra. Nếu nhiều engine cùng cần đọc và ghi tệp, đánh giá định dạng bảng và catalog chung.

Lựa chọn phụ thuộc yêu cầu phục hồi, công cụ nhóm biết dùng, quyền truy cập và lượng truy vấn. Chuyển hết vào cùng một hệ không tự giải quyết định nghĩa doanh thu.

</details>

### 3. Kiến trúc theo lớp và truy vết

Lineage nối cột báo cáo về phép biến đổi và dữ liệu gốc. Mã lô mô tả lần nhận, mã lần chạy mô tả nỗ lực xử lý. Một lô có thể cần chạy lại nhiều lần. Lưu phiên bản code giúp phân biệt sửa dữ liệu với đổi công thức.

**Bài 3 · Đơn giản**

Một ngày có 2 lần nạp cùng tệp. Thiết kế những cột cần lưu để điều tra mà không tính trùng.

<details>
<summary>Xem cách làm và kết quả</summary>

Lưu source, object_key, phiên bản hoặc checksum, batch_id, received_at, run_id, trạng thái, số dòng nguồn và đầu ra. Ràng buộc nhận dạng lô theo nguồn và phiên bản dữ liệu, lưu riêng lịch sử các lần thử.

Hai tệp trùng tên có thể khác nội dung. Hai lần chạy khác mã chưa chắc là hai lô khác nhau. Chỉ tính một phiên bản được công bố.

</details>

### 4. Bảng fact nguyên tử và mart

Fact nguyên tử giữ cấp thấp nhất có giá trị phân tích. Mart ngày tối ưu truy vấn lặp nhưng mất khả năng chia nhỏ theo thuộc tính không lưu. Tách mart tiêu dùng khỏi bảng lõi cho phép thay công thức mà không đọc lại hệ nguồn.

**Bài 4 · Đơn giản**

Bảng ngày chỉ có ngày, khu vực và tổng tiền. Có thể tính khách mua lặp từ bảng đó không?

<details>
<summary>Xem cách làm và kết quả</summary>

Không. Cần ít nhất khóa khách ổn định và thời điểm giao dịch, sau đó đếm số ngày hoặc đơn khác nhau theo khách. Phải định nghĩa mua lặp theo đơn hay theo lần ghé.

Nếu chỉ còn số khách duy nhất từng ngày thì không thể biết hai ngày có cùng một khách. Giữ fact nguyên tử theo chính sách lưu và bảo vệ danh tính.

</details>

### 5. Chiều dùng chung giữa các nguồn

Hai hệ có thể mã hóa cùng một khách khác nhau. Bảng ánh xạ cần chỉ rõ nguồn, khóa tại nguồn và mã chuẩn. Trước khi gom số khách, kiểm tra ánh xạ thiếu và trường hợp một mã có nhiều ánh xạ cùng hiệu lực.

**Bài 5 · Đơn giản**

Web dùng W1, cửa hàng dùng S9 cho cùng người K1. Một khách khác dùng W2. So sánh số người trước và sau chuẩn hóa.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
WITH ids(src,local_id,global_id) AS (VALUES('web','W1','K1'),('shop','S9','K1'),('web','W2','K2'))
SELECT COUNT(*),COUNT(DISTINCT global_id) FROM ids;
```

Ba mã nguồn và hai người theo ánh xạ. Không nối người chỉ bằng tên giống nhau. Cần quy tắc định danh được phê duyệt.

</details>

### 6. Chỉ số, mẫu số và đơn vị tiền

Một chỉ số cần tên, nguồn, công thức, grain, múi giờ, tập loại trừ, cách sửa quá khứ và người chịu trách nhiệm. Với đa tiền tệ, giữ tiền gốc, đơn vị, tỷ giá cùng thời điểm hiệu lực. Quy định làm tròn theo dòng hay theo tổng.

**Bài 6 · Trung bình**

Một đơn 10 USD dùng tỷ giá minh họa 25.000 VND mỗi USD và một đơn 80.000 VND. Tính doanh thu VND, phát hiện thiếu tỷ giá.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
WITH x(amt,rate) AS (VALUES(10,25000),(80000,1))
SELECT SUM(amt*rate) AS total,COUNT(*)-COUNT(rate) AS no_rate FROM x;
```

Tổng 330.000, thiếu 0. Thử thay tỷ giá 25000 bằng NULL. SUM chỉ còn 80.000 nên phải kiểm tra no_rate trước khi công bố.

</details>

### 7. Lịch báo cáo và ngày không phát sinh

Bảng lịch chứa cả ngày nghỉ, tuần tài chính và kỳ chốt sổ. Ngày không có giao dịch chỉ được ghi 0 khi nguồn đã giao đủ. Một ngày chưa đến hạn hoặc chưa nhận tệp phải hiển thị trạng thái chưa sẵn sàng.

**Bài 7 · Trung bình**

Ngày 1 có 100, ngày 2 đã xác nhận không bán, ngày 3 chưa giao. Tạo báo cáo phân biệt đủ ba trường hợp.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
WITH cal(d,ready) AS (VALUES(1,1),(2,1),(3,0)),sales(d,v) AS (VALUES(1,100))
SELECT c.d,CASE WHEN ready=1 THEN COALESCE(s.v,0) END AS revenue
FROM cal c LEFT JOIN sales s ON s.d=c.d ORDER BY c.d;
```

Kết quả lần lượt 100, 0, NULL. Nếu lấy trung bình các ngày đã sẵn sàng sẽ ra 50. Tự điền số 0 cho ngày 3 sẽ hạ trung bình sai.

</details>

### 8. Dữ liệu đến muộn và phạm vi tính lại

Phân biệt event time, ingestion time và thời điểm công bố. Bản sửa có thể chuyển đơn giữa hai ngày hay hai vùng, làm thay đổi nhiều ô tổng hợp. Muốn xác định phạm vi, lưu cả giá trị trước và sau khi cập nhật.

**Bài 8 · Trung bình**

Đơn 80 ban đầu thuộc Bắc ngày 01, nay sửa thành Nam ngày 03. Mart ngày và lũy kế tháng cần cập nhật phần nào?

<details>
<summary>Xem cách làm và kết quả</summary>

Dựng lại hai cặp (01,Bắc) và (03,Nam). Lũy kế theo vùng cần tính lại Bắc từ ngày 01, Nam từ ngày 03 đến cuối kỳ. Cập nhật cả tổng ngày toàn quốc dù tổng tháng có thể giữ nguyên.

Nếu đơn duy nhất của vùng Bắc chuyển đi thì nhóm cũ biến mất. Một MERGE chỉ xử lý các nhóm còn hiện diện sẽ để lại dòng thừa. Cần xóa hoặc đưa nhóm cũ về 0.

</details>

### 9. Lưu dạng cột và loại bỏ dữ liệu không cần

Partition pruning tránh vùng ngày ngoài phạm vi. Column pruning tránh đọc cột không chọn. Thống kê min và max có thể loại thêm nhóm dòng. Tổ chức sắp xếp hoặc clustering giúp các giá trị gần nhau tập trung và dễ bỏ qua hơn.

**Bài 9 · Trung bình**

Giả sử 30 phân vùng ngày bằng nhau, mỗi ngày 10 GB với 20 cột bằng nhau. Đọc 3 ngày và 4 cột. Ước lượng lượng đọc lý tưởng.

<details>
<summary>Xem cách làm và kết quả</summary>

Toàn bộ 300 GB. Lọc ngày còn 30 GB. Chọn 4 trên 20 cột còn 6 GB. Đây là phép tính lý tưởng với giả định đọc được đúng cột và các cột cùng kích thước.

So với số byte thực và kế hoạch truy vấn. Nén, metadata, cache và kích thước cột thật làm kết quả khác. Không dùng mô hình này để suy thẳng ra hóa đơn.

</details>

### 10. Phân phối dữ liệu trên nhiều nút

Trong kho MPP, nhiều nút xử lý song song. JOIN hai bảng lớn theo khóa có thể buộc chuyển bản ghi giữa các nút. Phân phối theo khóa nối phổ biến có ích nếu không tạo nút quá tải. Một dimension nhỏ có thể được nhân bản tùy engine.

**Bài 10 · Trung bình**

Bốn nhóm khóa có lần lượt 700, 100, 100, 100 dòng. Tính tỷ lệ nhóm lớn nhất so với trung bình.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
WITH x(k,n) AS (VALUES('A',700),('B',100),('C',100),('D',100))
SELECT MAX(n)*1.0/AVG(n) AS skew FROM x;
```

2,8 lần. Đây là dấu hiệu lệch khóa, chưa phải số đo phân phối vật lý thật. Xem thời gian từng nút và lượng trao đổi trước khi đổi thiết kế.

</details>

### 11. Công bố nhất quán và phân quyền

Nếu dashboard đọc hai mart có thời điểm làm mới khác nhau, tỷ lệ có thể sai dù từng mart đúng. Có thể dựng bản mới, kiểm tra rồi cập nhật một mốc công bố chung. Dữ liệu cá nhân nên được giới hạn theo vai trò, cột và vùng.

**Bài 11 · Trung bình**

Mart đơn đã xong lô 42 nhưng mart thanh toán mới đến lô 41. Có nên tính tỷ lệ thanh toán ngay không?

<details>
<summary>Xem cách làm và kết quả</summary>

So sánh trên lô hoàn tất chung 41 khi có lịch sử bản đó hoặc tạm ngưng chỉ số. Ghi trạng thái nguồn đang trễ. Không gắn nhãn số liệu lô 42 cho kết quả ghép lệch.

Thử bằng đúng role phân tích. Người xem miền Bắc chỉ thấy dữ liệu đã được cấp, những bảng chi tiết không được phép cần kiểm soát cả đường truy cập trực tiếp.

</details>

### 12. Đối soát hai chiều và sửa quá khứ

So theo ngày, nguồn và đơn vị giao dịch. Dùng phép nối đầy đủ hoặc tạo tập khóa hợp rồi nối về hai phía. Phải phát hiện khóa chỉ có bên đích, không chỉ tìm dòng thiếu từ nguồn.

**Bài 12 · Trung bình**

Nguồn có ngày 1 bằng 100, ngày 2 bằng 80. Đích có ngày 1 bằng 90, ngày 3 bằng 90. Tìm mọi khác biệt dù tổng đều 180.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
WITH s(d,v) AS (VALUES(1,100),(2,80)),m(d,v) AS (VALUES(1,90),(3,90)),
k AS (SELECT d FROM s UNION SELECT d FROM m)
SELECT k.d,s.v,m.v FROM k LEFT JOIN s ON k.d=s.d LEFT JOIN m ON k.d=m.d
WHERE s.d IS NULL OR m.d IS NULL OR s.v<>m.v ORDER BY k.d;
```

Ba ngày đều sai. Ngày 1 lệch 10, ngày 2 thiếu và ngày 3 thừa. Khi có NULL trong cột giá trị phải dùng phép so sánh an toàn với NULL.

</details>

## Dự án cuối bài

### Báo cáo theo nhóm khách lần đầu mua

Nhóm kinh doanh hỏi tỷ lệ khách quay lại đúng tháng kế tiếp, theo tháng mua đầu (cohort). Giả sử có dữ liệu đầy đủ đến hết tháng 3. Mỗi số tháng là một tháng liên tiếp trong cùng năm. Chỉ tính paid. Một khách có thể mua hai lần trong tháng.

| Khách | Tháng có đơn paid | Ghi chú |
|---|---|---|
| A | 1, 2, 2 | Mua tháng 2 hai lần |
| B | 1, 3 | Bỏ tháng 2 |
| C | 2, 3 | Có một đơn hủy tháng 1 |
| D | 3 | Chưa quan sát tháng 4 |

<details>
<summary>Đáp án và bốn điểm kiểm tra</summary>

```sql
WITH src(id,m,state) AS (
 VALUES ('A',1,'paid'),('A',2,'paid'),('A',2,'paid'),
        ('B',1,'paid'),('B',3,'paid'),('C',1,'cancelled'),
        ('C',2,'paid'),('C',3,'paid'),('D',3,'paid')
), active AS (
 SELECT DISTINCT id,m FROM src WHERE state='paid'
), first_month AS (
 SELECT id,MIN(m) AS cohort FROM active GROUP BY id
)
SELECT f.cohort,COUNT(*) AS customers,
 CASE WHEN f.cohort<3 THEN COUNT(a.id) END AS retained,
 CASE WHEN f.cohort<3 THEN 100.0*COUNT(a.id)/COUNT(*) END AS retention_pct
FROM first_month f LEFT JOIN active a
 ON a.id=f.id AND a.m=f.cohort+1
GROUP BY f.cohort ORDER BY f.cohort;
```

| Tháng đầu | Khách | Quay lại tháng sau | Tỷ lệ |
|---|---:|---:|---:|
| 1 | 2 | 1 | 50% |
| 2 | 1 | 1 | 100% |
| 3 | 1 | NULL | Chưa đủ thời gian |

Nếu bỏ DISTINCT sẽ đếm A hai lần. Nếu dùng INNER JOIN thì B và D biến mất. Nếu lấy đơn hủy thì C bị xếp nhầm tháng. Nếu dùng 0 cho D sẽ biến dữ liệu chưa quan sát thành kết luận không quay lại. Qua ranh giới năm, dùng khóa tháng liên tục hoặc phép cộng tháng của database.

</details>

**Thử sửa.** Bổ sung một đơn của B ở tháng 2. Cohort 1 tăng lên 100%. So sánh với định nghĩa khác là “đã từng quay lại sau lần mua đầu”. Với định nghĩa này B đã được tính từ trước dù không mua tháng 2.

[↑ Mục lục](#mục-lục)

---

[← Data Modeling](./04-Data-Modeling.md) · [Danh sách 20 bài](./) · [ETL / ELT →](./06-ETL-ELT.md)
