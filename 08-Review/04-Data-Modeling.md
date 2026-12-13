# 04 · Data Modeling

**Ưu tiên 10/10** · Chọn độ chi tiết, vẽ quan hệ và xử lý thay đổi lịch sử mà không nhân doanh thu.

Khi nghe yêu cầu “báo cáo doanh thu theo sản phẩm”, hãy hỏi người dùng muốn tính theo ngày đặt, ngày thu tiền hay ngày giao hàng. Ba lựa chọn cần dữ liệu khác nhau. Trước khi vẽ bảng, hãy viết một ví dụ có hai sản phẩm, hai lần thanh toán và một lần trả hàng.

Phần đầu dùng SQLite trong Python để nhìn thấy lỗi nối dữ liệu. Phần bài tập gồm thiết kế trên giấy và SQL. Mỗi khối SQL dùng dữ liệu tại chỗ, có thể chạy độc lập trên SQLite 3.35+ hoặc PostgreSQL. Nếu dùng Python, đặt truy vấn vào chuỗi `q` rồi chạy `import sqlite3; print(sqlite3.connect(":memory:").execute(q).fetchall())`.

## Mục lục

- [Nền tảng và ví dụ có hướng dẫn](#nền-tảng-và-ví-dụ-có-hướng-dẫn)
- [Bài tập theo chủ đề](#bài-tập-theo-chủ-đề)
- [Dự án cuối bài](#dự-án-cuối-bài)

1. [Mô hình khái niệm, logic và vật lý](#1-mô-hình-khái-niệm-logic-và-vật-lý)
2. [Độ chi tiết và khóa ứng viên](#2-độ-chi-tiết-và-khóa-ứng-viên)
3. [Phụ thuộc hàm và chuẩn hóa](#3-phụ-thuộc-hàm-và-chuẩn-hóa)
4. [Quan hệ nhiều nhiều và bảng cầu nối](#4-quan-hệ-nhiều-nhiều-và-bảng-cầu-nối)
5. [Fact giao dịch và fact không có số đo](#5-fact-giao-dịch-và-fact-không-có-số-đo)
6. [Snapshot định kỳ và snapshot tích lũy](#6-snapshot-định-kỳ-và-snapshot-tích-lũy)
7. [Số đo cộng được và tỷ lệ](#7-số-đo-cộng-được-và-tỷ-lệ)
8. [Chiều dùng chung và nhiều vai trò của ngày](#8-chiều-dùng-chung-và-nhiều-vai-trò-của-ngày)
9. [Khóa thay thế và dữ liệu đến muộn](#9-khóa-thay-thế-và-dữ-liệu-đến-muộn)
10. [SCD và thay đổi hồi tố](#10-scd-và-thay-đổi-hồi-tố)
11. [Nối hai bảng fact](#11-nối-hai-bảng-fact)
12. [Kiểm thử grain và độ phủ](#12-kiểm-thử-grain-và-độ-phủ)

## Nền tảng và ví dụ có hướng dẫn

### Bắt đầu từ câu hỏi nghiệp vụ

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

### Thực hành · Lịch sử chuyển nơi ở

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

### Khi nào giữ lịch sử?

- **SCD 1** ghi đè, phù hợp sửa lỗi chính tả tên. **SCD 2** đóng bản cũ và thêm bản mới khi cần phân tích theo quá khứ. Khi dựng fact, lưu sk đã tra tại ngày bán.
- Thử đổi ngày kết thúc bản cũ sang `2026-02-02`. Kiểm tra thất bại vì dòng đơn 12 khớp hai lần. Đổi sang `2026-01-31` để thấy trường hợp không khớp. LEFT JOIN giữ dòng thiếu chiều để phát hiện lỗi.
- Nếu dimension đến muộn, tạm gán khóa “chưa biết”, theo dõi số dòng và cập nhật lại khi có dữ liệu. Không âm thầm bỏ giao dịch.

**Tự kiểm tra.** Đơn 11 phí 10, đơn 12 phí 5. Nối phí vào mỗi dòng rồi cộng được 25, trong khi đúng là 15. Muốn tính số đơn từ fact này, dùng `COUNT(DISTINCT oid)`. Muốn tính giá bán bình quân một sản phẩm, chia tổng tiền cho tổng số lượng.

[Tham khảo kỹ thuật mô hình chiều](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/)

## Bài tập theo chủ đề

### 1. Mô hình khái niệm, logic và vật lý

Mô hình khái niệm gọi tên thực thể và quan hệ bằng ngôn ngữ nghiệp vụ. Mô hình logic mô tả thuộc tính, khóa và lực lượng quan hệ. Mô hình vật lý gắn chúng với kiểu dữ liệu, ràng buộc, index và vị trí lưu trên một hệ cụ thể.

**Bài 1 · Đơn giản**

Từ yêu cầu một khách có thể đặt nhiều đơn, mỗi đơn bắt buộc có một khách, viết ba mức thiết kế.

<details>
<summary>Xem cách làm và kết quả</summary>

Khái niệm gồm khách hàng đặt đơn hàng. Logic có Customer(customer_id), Orders(order_id,customer_id) với quan hệ 1–N. Vật lý dùng orders.customer_id BIGINT NOT NULL REFERENCES customers(customer_id) và cân nhắc index trên customer_id.

Phía khách có thể có 0 đơn. Phía đơn phải có đúng 1 khách. Nếu thêm mua hàng ẩn danh, cần thống nhất mã khách vãng lai hoặc cho phép thiếu định danh thay vì tự tạo một người giả cho từng giao dịch.

</details>

### 2. Độ chi tiết và khóa ứng viên

Grain mô tả một dòng thực tế. Khóa ứng viên là tập thuộc tính tối thiểu định danh được dòng. Một bộ cột duy nhất trên vài mẫu vẫn có thể trùng ở tương lai. Cần kiểm tra quy tắc phát sinh dữ liệu.

**Bài 2 · Đơn giản**

Đơn 10 mua cùng mã Bút ở hai dòng vì khác chiết khấu. Chứng minh cặp mã đơn và sản phẩm không đủ.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
WITH x(oid,line_no,sku) AS (VALUES(10,1,'P'),(10,2,'P'),(11,1,'Q'))
SELECT oid,sku,COUNT(*) FROM x GROUP BY oid,sku HAVING COUNT(*)>1;
```

Có (10,P,2). Chọn khóa (oid,line_no) khi nguồn bảo đảm số dòng không tái sử dụng trong đơn. Nếu đa nguồn, thêm source_system.

</details>

### 3. Phụ thuộc hàm và chuẩn hóa

Nếu order_id xác định customer_id, còn customer_id xác định customer_name, lưu tên trên từng dòng đơn khiến một lần đổi tên đòi hỏi nhiều UPDATE. Khi phân tách bảng, cần nối lại không mất và không nhân dữ liệu.

**Bài 3 · Đơn giản**

Tách bảng phẳng (order_id,line_no,customer_id,customer_name,sku,qty,unit_price) với khóa (order_id,line_no).

<details>
<summary>Xem cách làm và kết quả</summary>

Customers giữ customer_id và customer_name. Orders giữ order_id và customer_id. Lines giữ order_id, line_no, sku, qty, unit_price. Có thể tách Products nếu có thêm mô tả phụ thuộc sku.

Tên phụ thuộc khách, khách phụ thuộc đơn, còn giá chốt phụ thuộc dòng giao dịch. Đưa giá chốt vào bảng sản phẩm duy nhất sẽ mất giá lịch sử.

</details>

### 4. Quan hệ nhiều nhiều và bảng cầu nối

Một sản phẩm có nhiều nhãn. Nối thẳng fact với bảng nhãn làm cùng doanh thu xuất hiện nhiều lần. Có thể hiển thị toàn bộ doanh thu theo từng nhãn với cảnh báo không cộng được, hoặc phân bổ bằng trọng số đã thống nhất.

**Bài 4 · Đơn giản**

Một mặt hàng doanh thu 200 mang nhãn A và B theo tỷ lệ 60% và 40%. Tính tiền phân bổ.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
WITH bridge(sku,tag,weight) AS (VALUES(1,'A',0.6),(1,'B',0.4)),
sales(sku,amount) AS (VALUES(1,200))
SELECT tag,SUM(amount*weight) FROM sales JOIN bridge USING(sku) GROUP BY tag ORDER BY tag;
```

A có 120, B có 80. Kiểm tra tổng trọng số bằng 1 cho mỗi sku trong cùng khoảng hiệu lực và quy tắc xử lý phần lẻ.

</details>

### 5. Fact giao dịch và fact không có số đo

Fact giao dịch ghi một sự kiện như thanh toán, hoàn tiền hoặc giao hàng. Factless fact chỉ cần các khóa để ghi nhận sự kiện hay khả năng tham gia, chẳng hạn khách đủ điều kiện hưởng khuyến mãi.

**Bài 5 · Đơn giản**

Có ba khách được mời, hai khách sử dụng ưu đãi. Tìm người chưa dùng. Khách 1 sử dụng hai lần.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
WITH invites(id) AS (VALUES(1),(2),(3)),redeemed(id) AS (VALUES(1),(1),(2))
SELECT i.id FROM invites i WHERE NOT EXISTS (SELECT 1 FROM redeemed r WHERE r.id=i.id);
```

Khách 3. Tỷ lệ người dùng ưu đãi bằng 2/3. Nếu tính số lần dùng chia số người mời sẽ ra 100%, đang trả lời câu hỏi khác.

</details>

### 6. Snapshot định kỳ và snapshot tích lũy

Periodic snapshot ghi tồn kho tại mỗi ngày theo sản phẩm và kho. Accumulating snapshot giữ một dòng cho vòng đời đơn, cập nhật các mốc đặt, đóng gói và giao. Sự kiện chi tiết vẫn cần khi một trạng thái có thể lặp.

**Bài 6 · Trung bình**

Một đơn giao hai kiện cách nhau hai ngày. Thiết kế dữ liệu để tính ngày giao xong toàn đơn và thời gian từng kiện.

<details>
<summary>Xem cách làm và kết quả</summary>

Tạo fact_shipment với grain một kiện, lưu order_id, shipment_id, shipped_at, delivered_at. Bảng vòng đời đơn giữ first_ship_at và completed_at. Chỉ lấy MAX(delivered_at) khi tất cả kiện bắt buộc đã giao.

Nếu một kiện còn NULL, MAX bỏ qua NULL và có thể báo hoàn thành sớm. Kiểm tra số kiện đã giao bằng số kiện dự kiến trước.

</details>

### 7. Số đo cộng được và tỷ lệ

Tiền bán thường cộng qua đơn và ngày. Số dư cuối ngày chỉ cộng qua các tài khoản tại cùng thời điểm. Tỷ lệ trả hàng cần tính lại từ tử và mẫu vì mỗi nhóm có trọng số khác nhau.

**Bài 7 · Trung bình**

Ngày 1 trả 1 trên 2 đơn, ngày 2 trả 1 trên 8. So sánh trung bình các tỷ lệ với tỷ lệ chung.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
WITH r(d,returned,n) AS (VALUES(1,1,2),(2,1,8))
SELECT AVG(100.0*returned/n),100.0*SUM(returned)/NULLIF(SUM(n),0) FROM r;
```

31,25% và 20%. Lưu số trả và số bán để tổng hợp theo tuần. Chốt ngày quy thuộc đơn trả trước khi tính tỷ lệ.

</details>

### 8. Chiều dùng chung và nhiều vai trò của ngày

Conformed dimension cho nhiều fact cùng hiểu một mã sản phẩm hoặc lịch. Role-playing dimension dùng một bảng chiều theo nhiều vai trò. Cùng một đơn có order_date_key và ship_date_key trỏ về dim_date.

**Bài 8 · Trung bình**

Ngày 30 tháng 1 đặt, ngày 2 tháng 2 giao. Doanh số đặt và doanh số giao thuộc tháng nào? Xử lý đơn chưa giao thế nào?

<details>
<summary>Xem cách làm và kết quả</summary>

Hai chỉ số lần lượt thuộc tháng 1 và tháng 2. JOIN dim_date hai lần với bí danh khác nhau. Dùng LEFT JOIN cho ngày giao nếu còn đơn đang chờ, tránh loại chúng khỏi báo cáo đơn đặt.

Mã đơn có thể là degenerate dimension để trên fact nếu chỉ phục vụ truy vết và không có nhóm thuộc tính riêng.

</details>

### 9. Khóa thay thế và dữ liệu đến muộn

Mã tự nhiên của hai nguồn có thể trùng. Khóa thay thế trong kho ánh xạ một nguồn, một mã và một phiên bản sang một số nội bộ. Cần lưu vết ánh xạ để nạp lại ổn định.

**Bài 9 · Trung bình**

Đơn từ app tham chiếu khách 7 chưa có mô tả, trong khi shop đã có khách 7. Xử lý sao để giữ doanh thu?

<details>
<summary>Xem cách làm và kết quả</summary>

Tạo bản chiều chờ bổ sung theo (app,7) hoặc gán khóa chưa biết và giữ (app,7) trên vùng truy vết. Sau khi nhận đủ, cập nhật bản chờ hoặc sửa khóa fact theo thời điểm bán.

Không nối theo 7 đơn lẻ. Tạo kiểm tra số lượng khóa chưa biết và tuổi của chúng để việc bổ sung không bị quên.

</details>

### 10. SCD và thay đổi hồi tố

SCD 2 lưu hiệu lực nghiệp vụ. Thời điểm kho biết thay đổi có thể đến sau ngày có hiệu lực. Nếu cần tái hiện chính xác báo cáo đã gửi, lưu thêm lịch sử nhận biết hoặc snapshot báo cáo.

**Bài 10 · Trung bình**

Đang có phiên bản Bắc từ 01 đến 10, Nam từ 10 trở đi. Ngày 12 mới biết khách ở Trung từ 06 đến trước 10. Vẽ lại khoảng và nêu fact cần sửa.

<details>
<summary>Xem cách làm và kết quả</summary>

Bắc [01,06), Trung [06,10), Nam [10,vô hạn). Chỉ tra lại giao dịch của khách trong [06,10) và tính lại các tổng phụ thuộc. Giữ thời điểm nhận thông tin là ngày 12.

Giao dịch đúng ngày 10 vẫn thuộc Nam. Kiểm tra không có hai khoảng giao nhau và các fact đã giải quyết được đúng một phiên bản.

</details>

### 11. Nối hai bảng fact

Đơn có hai dòng hàng và hai lần thu tiền. Ghép chi tiết theo order_id sẽ tạo bốn tổ hợp. Khi câu hỏi ở cấp đơn, tổng hợp độc lập từng fact về cấp đó trước, rồi mới nối.

**Bài 11 · Trung bình**

Đơn 1 có dòng hàng 30 và 70, thu hai lần 40 và 60. Tính phần còn nợ.

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
WITH lines(oid,v) AS (VALUES(1,30),(1,70)),payments(oid,v) AS (VALUES(1,40),(1,60)),
l AS (SELECT oid,SUM(v) AS due FROM lines GROUP BY oid),
p AS (SELECT oid,SUM(v) AS received FROM payments GROUP BY oid)
SELECT oid,due,COALESCE(received,0),due-COALESCE(received,0) FROM l LEFT JOIN p USING(oid);
```

Kết quả 1, 100, 100, 0. Phép nối sai có thể cho 200, 200, 0, vẫn đúng phần nợ. Phải đối soát riêng cả hai số tiền.

</details>

### 12. Kiểm thử grain và độ phủ

Bộ kiểm tra mô hình nên bao gồm khóa trùng, thuộc tính bắt buộc bị thiếu, fact mồ côi và cân bằng số đo trước sau nối. Kiểm tra cả hai phía khi cần phát hiện dimension không được sử dụng.

**Bài 12 · Trung bình**

Bảng khách có mã 1 lặp hai lần và không có mã 2. Hai giao dịch sẽ sinh bao nhiêu dòng khớp?

<details>
<summary>Xem cách làm và kết quả</summary>

```sql
WITH f(oid,cid) AS (VALUES(10,1),(11,2)),d(sk,cid) AS (VALUES(100,1),(101,1))
SELECT oid,COUNT(sk) AS matches FROM f LEFT JOIN d USING(cid)
GROUP BY oid HAVING COUNT(sk)<>1 ORDER BY oid;
```

Đơn 10 khớp 2, đơn 11 khớp 0. Tổng số dòng INNER JOIN vẫn bằng 2 nên kiểm tra COUNT toàn bảng không phát hiện được.

</details>

## Dự án cuối bài

### Thiết kế bán hàng và hoàn trả

Đơn 101 bán 2 bút giá 20 và 1 sổ giá 60. Đơn 102 bán 1 bút giá 25. Sau đó khách trả 1 bút thuộc dòng đầu đơn 101. Yêu cầu báo cáo số lượng bán, hoàn, tiền bán và tiền thuần theo sản phẩm. Một dòng có thể có nhiều lần hoàn. Giả định hoàn đúng giá bán gốc.

<details>
<summary>Mô hình, SQL và đáp án</summary>

| Quan hệ | Khóa | Quy tắc |
|---|---|---|
| dim_product | product_sk | Tên và nhóm hàng |
| fact_line | oid, line_no | qty dương, giá bán gốc, khóa sản phẩm |
| fact_return | return_id | Tham chiếu oid, line_no và ngày hoàn |
| mart_product | product_sk và kỳ | Tính theo ngày đặt trong bài này |

```sql
WITH lines(oid,line_no,sku,qty,price) AS (
 VALUES (101,1,'P',2,20),(101,2,'S',1,60),(102,1,'P',1,25)
), returns(rid,oid,line_no,units) AS (
 VALUES (1,101,1,1)
), by_line AS (
 SELECT oid,line_no,SUM(units) AS r FROM returns GROUP BY oid,line_no
)
SELECT sku,SUM(qty) AS sold,SUM(COALESCE(r,0)) AS returned,
 SUM(qty*price) AS gross,SUM((qty-COALESCE(r,0))*price) AS net
FROM lines LEFT JOIN by_line USING(oid,line_no)
GROUP BY sku ORDER BY sku;
```

| Sản phẩm | Bán | Hoàn | Gộp | Thuần |
|---|---:|---:|---:|---:|
| P | 3 | 1 | 65 | 45 |
| S | 1 | 0 | 60 | 60 |

Toàn bộ 125 trừ 20 còn 105. Thêm một lần trả nữa vào cùng dòng 101,1 thì tổng còn 85. Lần trả thứ ba vượt số lượng gốc, cần báo lỗi trước khi xuất. Nếu khách trả vào tháng sau và cần ghi nhận giảm vào tháng hoàn, tổng hợp riêng hai luồng theo ngày phát sinh rồi ghép trên các chiều chung.

</details>

**Tiêu chí hoàn thành.** Tự vẽ được ba quan hệ, giải thích lý do nhóm hoàn theo dòng trước, xác định mã nào cần duy nhất và viết kiểm tra tổng hoàn không vượt số lượng bán.

[↑ Mục lục](#mục-lục)

---

[← PostgreSQL & Database](./03-PostgreSQL-Database.md) · [Danh sách 20 bài](./) · [Data Warehouse →](./05-Data-Warehouse.md)
