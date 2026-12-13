# 11 · dbt

**Ưu tiên 9.5/10** · Tạo mô hình SQL có phụ thuộc và làm một kiểm thử thất bại có chủ đích.

Bạn đã có bảng orders. Mỗi sáng cần tạo bảng sạch, báo cáo theo ngày và chặn dữ liệu âm. dbt giúp quản lý chuỗi SELECT, phụ thuộc, kiểm thử và tài liệu cùng trong một dự án.

Bài dùng dbt Core 1.9 cùng DuckDB trên máy. Chạy phần dựng dự án trước, khôi phục CSV tốt và giữ terminal đã kích hoạt venv, biến DBT_PROFILES_DIR. Ví dụ ghi rõ tên file cần tạo. Nếu mở phiên mới, chạy lại `source .venv/bin/activate` và `export DBT_PROFILES_DIR="$PWD"` từ thư mục dự án.

## Mục lục

- [Nền tảng và ví dụ có hướng dẫn](#nền-tảng-và-ví-dụ-có-hướng-dẫn)
- [Bài tập theo chủ đề](#bài-tập-theo-chủ-đề)
- [Dự án cuối bài](#dự-án-cuối-bài)

1. [Project, profile và target](#1-project-profile-và-target)
2. [Seed và nguồn bên ngoài](#2-seed-và-nguồn-bên-ngoài)
3. [ref và thứ tự chạy](#3-ref-và-thứ-tự-chạy)
4. [Jinja, biên dịch và biến](#4-jinja-biên-dịch-và-biến)
5. [Materialization và vòng đời bảng](#5-materialization-và-vòng-đời-bảng)
6. [Staging, intermediate và mart](#6-staging-intermediate-và-mart)
7. [Generic test và singular test](#7-generic-test-và-singular-test)
8. [Macro và tái sử dụng quy tắc](#8-macro-và-tái-sử-dụng-quy-tắc)
9. [Incremental và bản sửa đến trễ](#9-incremental-và-bản-sửa-đến-trễ)
10. [Kiểm tra tính tương đương khi dựng lại](#10-kiểm-tra-tính-tương-đương-khi-dựng-lại)
11. [Snapshot và độ mới nguồn](#11-snapshot-và-độ-mới-nguồn)
12. [Tài liệu, artifacts và điều tra lỗi](#12-tài-liệu-artifacts-và-điều-tra-lỗi)

## Nền tảng và ví dụ có hướng dẫn

### dbt làm gì trong một pipeline?

Khi bảng nguồn đã có trong database, dbt biên dịch SQL có Jinja, xác định thứ tự chạy và yêu cầu database thực hiện biến đổi. Adapter kết nối tới hệ đích. Bài này dùng DuckDB trên máy, không cần tài khoản cloud.

| Khái niệm | Điều cần nắm |
|---|---|
| Seed và source | Seed nạp CSV nhỏ do dự án quản lý. `source('raw','orders')` chỉ bảng bên ngoài đã khai báo trong YAML. |
| Model và ref | Một tệp SQL thường là một SELECT. `ref('stg_orders')` biên dịch thành tên quan hệ tương ứng và tạo cạnh phụ thuộc. |
| Materialization | View lưu định nghĩa, table lưu kết quả dựng lại, incremental xử lý phần thay đổi, ephemeral được chèn vào truy vấn phụ thuộc dưới dạng CTE. |
| Test | Query kiểm tra trả về các dòng vi phạm. Mặc định 0 dòng là đạt. Dùng unique, not_null, accepted_values và relationships cho quy tắc phổ biến. |
| Macro và snapshot | Macro tái sử dụng logic SQL. Snapshot lưu lịch sử thay đổi của bản ghi theo khóa, hữu ích cho SCD 2. |

### Thực hành · Tạo dự án tối thiểu

Mở Bash trong thư mục trống, dùng Python 3.11 với venv. Hai khối lệnh chạy trong cùng terminal. Tất cả tệp đều nằm trong thư mục thực hành.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "dbt-core>=1.9,<1.10" "dbt-duckdb==1.9.2"
mkdir -p seeds models tests
cat > dbt_project.yml <<'YAML'
name: review_shop
version: '1.0.0'
config-version: 2
profile: review_shop
YAML
cat > profiles.yml <<'YAML'
review_shop:
  target: dev
  outputs:
    dev:
      type: duckdb
      path: shop.duckdb
      threads: 2
YAML
cat > seeds/orders.csv <<'CSV'
id,status,amount
1,paid,100
2,cancelled,30
3,PAID,80
CSV
cat > models/stg_orders.sql <<'SQL'
select id, lower(trim(status)) as status, amount
from {{ ref('orders') }}
SQL
cat > models/sales.sql <<'SQL'
{{ config(materialized='table') }}
select count(*) as paid_orders, sum(amount) as revenue
from {{ ref('stg_orders') }}
where status = 'paid'
SQL
cat > models/schema.yml <<'YAML'
version: 2
models:
  - name: stg_orders
    columns:
      - name: id
        data_tests: [not_null, unique]
      - name: amount
        data_tests: [not_null]
YAML
cat > tests/no_negative_amount.sql <<'SQL'
select * from {{ ref('stg_orders') }} where amount < 0
SQL
export DBT_PROFILES_DIR="$PWD"
dbt debug
dbt build
dbt show --select sales
```

Kỳ vọng **2 đơn, 180** và bốn kiểm thử đạt. Mở `target/compiled/review_shop/models/sales.sql` để xem ref đã được thay thế. `dbt run` dựng model, `dbt test` kiểm tra quan hệ đã có, `dbt build` chạy cả seed, model và test được chọn theo đồ thị.

### Làm cho bài kiểm thử có ích

```bash
cp seeds/orders.csv orders.good
echo '4,paid,-5' >> seeds/orders.csv
dbt build
```

Tìm `no_negative_amount` với một dòng vi phạm. Model phía sau phụ thuộc stg_orders có thể bị bỏ qua, bảng sales cũ vẫn có thể tồn tại. Không xem bảng cũ là bằng chứng lần chạy mới thành công. Khôi phục bằng `cp orders.good seeds/orders.csv` rồi `dbt build`.

**Tự làm.** Thử thêm `1,paid,20` thay cho dòng âm. Kiểm thử unique phải phát hiện trùng mã. Xem phạm vi chạy bằng `dbt ls --select +sales`, dấu cộng phía trước chọn cả tổ tiên.

**Khi chuyển sang bảng lớn.** Với incremental, định nghĩa khóa duy nhất, lọc phần mới trong `is_incremental()` và chọn chiến lược cập nhật adapter hỗ trợ. Nếu đơn cũ thay đổi trạng thái, chỉ lọc theo ngày tạo sẽ bỏ sót. Với mart tổng hợp cần tính lại toàn bộ nhóm chịu ảnh hưởng. Kiểm tra kết quả incremental so với dựng toàn bộ trên tập nhỏ.

[Adapter DuckDB](https://github.com/duckdb/dbt-duckdb) · [Lệnh dbt build](https://docs.getdbt.com/reference/commands/build)

## Bài tập theo chủ đề

### 1. Project, profile và target

dbt_project.yml khai báo project và cấu hình tài nguyên. profiles.yml chứa cách kết nối, tên profile phải trùng trường profile của project. Một profile có thể có nhiều outputs như dev hoặc prod. target chọn output sử dụng.

**Bài 1 · Đơn giản**

Kiểm tra adapter, kết nối và tài nguyên đã đăng ký mà chưa làm mới bảng.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
dbt --version
dbt debug --target dev
dbt ls --resource-type model
```

Hai model là stg_orders và sales. Nếu debug báo thiếu profile, kiểm tra đường dẫn, tên review_shop và căn lề YAML trước khi sửa SQL.

</details>

### 2. Seed và nguồn bên ngoài

Seed phù hợp bảng tra cứu nhỏ, ít đổi và được quản lý phiên bản. Source trỏ tới dữ liệu đã có do một hệ khác nạp. source khai báo quan hệ và lineage, không tự chạy lệnh tải dữ liệu từ API.

**Bài 2 · Đơn giản**

Thêm bảng tra cứu loại trạng thái dưới dạng seed rồi đếm dòng.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
printf 'status,is_paid\npaid,1\ncancelled,0\n' > seeds/status_map.csv
dbt seed --select status_map
dbt show --inline "select count(*) as n from {{ ref('status_map') }}"
```

Nhận 2. Với nguồn thật, khai báo sources gồm name, schema, tables trong YAML và dùng `{{ source('raw','orders') }}` khi đã có bảng vật lý ở schema đó.

</details>

### 3. ref và thứ tự chạy

ref xác định tên quan hệ theo môi trường và tạo cạnh đồ thị. Ghi cứng tên schema dễ làm môi trường dev đọc nhầm prod. Dấu cộng bên trái chọn tổ tiên, bên phải chọn hậu duệ.

**Bài 3 · Đơn giản**

So sánh phạm vi ba cách chọn model. Chỉ hiển thị model để tránh nhầm với test và seed.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
dbt ls --resource-type model --select sales
dbt ls --resource-type model --select +sales
dbt ls --resource-type model --select stg_orders+
```

Chỉ sales ở lần đầu. Hai lần sau có stg_orders và sales tại thời điểm chưa tạo model bổ sung. Bỏ --resource-type model để xem cả các loại tài nguyên được chọn.

</details>

### 4. Jinja, biên dịch và biến

Jinja chạy khi dbt dựng SQL, database chỉ thấy SQL đã biên dịch. Dùng var cho tham số cấu hình được kiểm soát, không chèn chuỗi SQL do người lạ nhập. target và ref cho phép chọn môi trường mà không đổi tên bảng bằng tay.

**Bài 4 · Đơn giản**

Tạo model chỉ lấy đơn paid có tiền tối thiểu theo biến. Biên dịch với ngưỡng 90, sau đó kiểm tra kết quả.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
cat > models/high_value.sql <<'SQL'
select id, amount from {{ ref('stg_orders') }}
where status='paid' and amount >= {{ var('min_amount', 50) | int }}
SQL
dbt compile --select high_value --vars '{"min_amount":90}'
cat target/compiled/review_shop/models/high_value.sql
dbt show --select high_value --vars '{"min_amount":90}'
```

Chỉ có mã 1 giá 100. Nếu bỏ --vars, mặc định 50 sẽ giữ thêm mã 3. compile cho xem SQL, không đồng nghĩa model đã được vật chất hóa.

</details>

### 5. Materialization và vòng đời bảng

View chạy lại truy vấn trên dữ liệu hiện có khi đọc. Table lưu kết quả lúc build. Ephemeral được chèn vào SQL phụ thuộc, không tạo bảng riêng. Incremental cập nhật từng phần, cần chiến lược xử lý sửa và xóa.

**Bài 5 · Đơn giản**

Tạo model view đếm đơn. Kiểm tra loại đối tượng của view và bảng sales trong DuckDB.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
cat > models/n_orders.sql <<'SQL'
{{ config(materialized='view') }}
select count(*) as n from {{ ref('stg_orders') }}
SQL
dbt run --select n_orders
dbt show --inline "select table_name,table_type from information_schema.tables where table_name in ('sales','n_orders') order by 1"
```

n_orders là VIEW, sales là BASE TABLE. Sau khi chỉ seed lại dữ liệu, view nguồn có thể phản ánh thay đổi trong khi bảng sales vẫn giữ lần dựng cũ.

</details>

### 6. Staging, intermediate và mart

Staging chuẩn hóa một nguồn và khóa. Intermediate kết hợp nhiều bước như nối bảng tra cứu, tính trạng thái. Mart phục vụ một câu hỏi và grain cụ thể. Đừng lặp quy tắc phân loại paid khác nhau trong nhiều báo cáo.

**Bài 6 · Trung bình**

Tạo model trung gian gắn cờ từ status_map, rồi tìm dòng không tra được trạng thái.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
cat > models/int_order_flags.sql <<'SQL'
select o.id,o.amount,o.status,m.is_paid
from {{ ref('stg_orders') }} o
left join {{ ref('status_map') }} m on o.status=m.status
SQL
dbt run --select int_order_flags
dbt show --inline "select * from {{ ref('int_order_flags') }} where is_paid is null"
```

Kỳ vọng không có dòng. Dùng LEFT JOIN để tiếp tục quan sát trạng thái chưa biết. Kiểm tra status_map.status duy nhất trước khi nối để không tăng số đơn.

</details>

### 7. Generic test và singular test

Generic test được tham số hóa qua YAML, có thể dùng lại trên nhiều cột. Singular test là một truy vấn trả ra tập bản ghi vi phạm cho một quy tắc cụ thể. not_null và unique là hai kiểm tra riêng.

**Bài 7 · Trung bình**

Thêm kiểm tra khóa bảng tra cứu, quan hệ giữa hai bảng và tổng số dòng không tăng.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
cat > models/flags.yml <<'YAML'
version: 2
seeds:
  - name: status_map
    columns:
      - name: status
        data_tests: [unique, not_null]
models:
  - name: int_order_flags
    columns:
      - name: status
        data_tests:
          - not_null
          - relationships:
              to: ref('status_map')
              field: status
YAML
cat > tests/row_count_matches.sql <<'SQL'
select 1 as mismatch where
 (select count(*) from {{ ref('int_order_flags') }})
 <> (select count(*) from {{ ref('stg_orders') }})
SQL
dbt build --select +int_order_flags
```

Các test phải đạt trên dữ liệu hợp lệ. Nếu status bị NULL, relationships không thay thế not_null. Nếu chỉ so tổng dòng có thể bỏ sót một dòng thừa bù một dòng mất.

</details>

### 8. Macro và tái sử dụng quy tắc

Macro là hàm sinh văn bản SQL. Dùng khi cùng phép tính lặp lại có cùng nghĩa, ví dụ chia an toàn. Tham số là biểu thức SQL nên cần hiểu dấu nháy của Jinja và dấu nháy SQL.

**Bài 8 · Trung bình**

Tạo macro tính tỷ lệ phần trăm, thử cả mẫu bằng 0.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
mkdir -p macros
cat > macros/pct.sql <<'SQL'
{% macro pct(num,den) %}
round(100.0 * ({{ num }}) / nullif(({{ den }}),0),2)
{% endmacro %}
SQL
dbt show --inline "select {{ pct('2','3') }} as ok, {{ pct('2','0') }} as empty_group"
```

Kết quả 66,67 và NULL. Dấu ngoặc quanh từng đối số giúp giữ thứ tự tính nếu người gọi truyền biểu thức như a+b.

</details>

### 9. Incremental và bản sửa đến trễ

is_incremental() xác định có nên áp nhánh chỉ đọc phần thay đổi. Lần đầu cần SELECT hợp lệ cho toàn bộ dữ liệu. unique_key hướng dẫn chiến lược ghi, không tự tạo bài kiểm tra tính duy nhất. Với DuckDB dùng delete+insert theo khóa.

**Bài 9 · Trung bình**

Tạo seed có ngày sửa và một model đọc chồng một ngày. Dựng lần đầu.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
printf 'id,amount,updated_day\n1,100,1\n2,80,2\n' > seeds/updates.csv
cat > models/current_sales.sql <<'SQL'
{{ config(materialized='incremental',unique_key='id',incremental_strategy='delete+insert') }}
select id,amount,updated_day from {{ ref('updates') }}
{% if is_incremental() %}
where updated_day >= (select coalesce(max(updated_day),0)-1 from {{ this }})
{% endif %}
SQL
dbt build --select +current_sales
```

Bảng đích ban đầu có hai dòng, tổng 180. this là quan hệ đích hiện hành. Ví dụ giả định seed chỉ có một phiên bản hiện hành mỗi id.

</details>

### 10. Kiểm tra tính tương đương khi dựng lại

Chạy incremental hai lần với cùng nguồn phải giữ cùng kết quả. Full refresh dựng lại từ toàn bộ đầu vào. Nếu nguồn chỉ giữ delta của ngày thì full refresh không thể tái tạo lịch sử.

**Bài 10 · Trung bình**

Đổi giá đơn 1 và thêm đơn 3. Chạy hai lần, đối chiếu trước và sau dựng lại. Chỉ dùng database lab.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
printf 'id,amount,updated_day\n1,120,3\n2,80,2\n3,50,3\n' > seeds/updates.csv
dbt build --select +current_sales
dbt run --select current_sales
dbt show --inline "select count(*) as n,sum(amount) as total from {{ ref('current_sales') }}"
dbt run --full-refresh --select current_sales
dbt show --inline "select count(*) as n,sum(amount) as total from {{ ref('current_sales') }}"
```

Đều có ba mã tổng 250. Thử bỏ đơn 2 khỏi seed. Chạy incremental không tự xóa khóa vắng. Muốn đồng bộ xóa dùng tín hiệu xóa hoặc đối soát snapshot.

</details>

### 11. Snapshot và độ mới nguồn

Snapshot theo dõi nhiều phiên bản của một mã khi nguồn chỉ giữ bản hiện hành. Chiến lược timestamp dùng updated_at đáng tin cậy. Check so sánh cột chỉ định. Freshness so tuổi dữ liệu với giới hạn và không chứng minh đủ số dòng.

**Bài 11 · Trung bình**

Khách A đổi hạng 2 lần giữa hai lượt snapshot. Có thể dựng đủ lịch sử không? Khi nào kiểm tra độ mới vẫn đạt dù thiếu dữ liệu?

<details>
<summary>Xem cách làm và kết quả</summary>

Hai lần chụp chỉ cho thấy trạng thái tại thời điểm chụp. Dùng nhật ký thay đổi nếu cần từng chuyển trạng thái. Freshness dựa vào MAX(loaded_at) vẫn có thể đạt khi chỉ một trong 10 tệp mới tới.

Với source đã có cấu hình freshness, chạy `dbt source freshness` riêng và kiểm tra cả số tệp hoặc số dòng. Project seed mẫu không khai báo source thật.

</details>

### 12. Tài liệu, artifacts và điều tra lỗi

manifest.json mô tả tài nguyên và phụ thuộc, run_results.json ghi trạng thái từng node của lệnh tạo artifact. File có thể bị ghi đè sau lần chạy mới. Lưu theo mã run nếu cần lịch sử.

**Bài 12 · Trung bình**

Chạy build rồi đọc trạng thái từ JSON trước lệnh khác. Tạo tài liệu và xem thư mục đích.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
dbt build
python -c 'import json; print([(x["unique_id"],x["status"]) for x in json.load(open("target/run_results.json"))["results"]])'
dbt docs generate
ls target
```

Tìm success cho model, pass cho test, kiểm tra các trạng thái error, fail hoặc skipped. Khi lỗi SQL, xem target/compiled và log. Khi lỗi test, chạy câu SELECT vi phạm trên dữ liệu mẫu.

</details>

## Dự án cuối bài

### Tạo mart theo trạng thái và kiểm tra bất biến

Dùng dự án ở trên sau bài 6. Mỗi trạng thái một dòng gồm số đơn, tổng niêm yết và tiền được ghi nhận. Cần đảm bảo tổng tiền paid khớp sales và không bỏ mất đơn có trạng thái lạ.

<details>
<summary>Tệp SQL và lệnh thực hành</summary>

```bash
cat > models/mart_status.sql <<'SQL'
{{ config(materialized='table') }}
select status,count(*) as orders,sum(amount) as listed,
       sum(case when is_paid=1 then amount else 0 end) as revenue
from {{ ref('int_order_flags') }}
group by status
SQL
cat > tests/balance_status.sql <<'SQL'
with x as (
 select sum(revenue) as money,sum(orders) as n from {{ ref('mart_status') }}
)
select * from x
where money is distinct from (select revenue from {{ ref('sales') }})
   or n is distinct from (select count(*) from {{ ref('stg_orders') }})
SQL
dbt build
dbt show --select mart_status
```

| Trạng thái | Đơn | Niêm yết | Ghi nhận |
|---|---:|---:|---:|
| cancelled | 1 | 30 | 0 |
| paid | 2 | 180 | 180 |

Thêm một dòng `4,unknown,50` vào orders.csv. Nếu đã làm bài 7, relationships phải phát hiện giá trị lạ dù phép đối soát tổng tiền có thể vẫn đạt. Khôi phục bằng `cp orders.good seeds/orders.csv` và chạy lại dbt build. Hai phép thử bảo vệ hai lỗi khác nhau.

</details>

**Tự đánh giá.** Tự vẽ quan hệ giữa 2 seed, staging, intermediate và mart. Nêu khi nào cần build cả tổ tiên, vì sao unique_key chưa thay cho test và trường hợp incremental có thể khác với full refresh.

[Incremental models](https://docs.getdbt.com/docs/build/incremental-models) · [Data tests](https://docs.getdbt.com/docs/build/data-tests)

[↑ Mục lục](#mục-lục)

---

[← Apache Airflow](./10-Apache-Airflow.md) · [Danh sách 20 bài](./) · [Apache Spark / PySpark →](./12-Apache-Spark-PySpark.md)
