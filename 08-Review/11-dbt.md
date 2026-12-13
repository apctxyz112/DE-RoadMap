# 11 · dbt

**Ưu tiên 9.5/10** · Tạo mô hình SQL có phụ thuộc và làm một kiểm thử thất bại có chủ đích.

## dbt làm gì trong một pipeline?

Khi bảng nguồn đã có trong database, dbt biên dịch SQL có Jinja, xác định thứ tự chạy và yêu cầu database thực hiện biến đổi. Adapter kết nối tới hệ đích. Bài này dùng DuckDB trên máy, không cần tài khoản cloud.

| Khái niệm | Điều cần nắm |
|---|---|
| Seed và source | Seed nạp CSV nhỏ do dự án quản lý. `source('raw','orders')` chỉ bảng bên ngoài đã khai báo trong YAML. |
| Model và ref | Một tệp SQL thường là một SELECT. `ref('stg_orders')` biên dịch thành tên quan hệ tương ứng và tạo cạnh phụ thuộc. |
| Materialization | View lưu định nghĩa, table lưu kết quả dựng lại, incremental xử lý phần thay đổi, ephemeral được chèn vào truy vấn phụ thuộc dưới dạng CTE. |
| Test | Query kiểm tra trả về các dòng vi phạm. Mặc định 0 dòng là đạt. Dùng unique, not_null, accepted_values và relationships cho quy tắc phổ biến. |
| Macro và snapshot | Macro tái sử dụng logic SQL. Snapshot lưu lịch sử thay đổi của bản ghi theo khóa, hữu ích cho SCD 2. |

## Thực hành · Tạo dự án tối thiểu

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

## Làm cho bài kiểm thử có ích

```bash
cp seeds/orders.csv orders.good
echo '4,paid,-5' >> seeds/orders.csv
dbt build
```

Tìm `no_negative_amount` với một dòng vi phạm. Model phía sau phụ thuộc stg_orders có thể bị bỏ qua, bảng sales cũ vẫn có thể tồn tại. Không xem bảng cũ là bằng chứng lần chạy mới thành công. Khôi phục bằng `cp orders.good seeds/orders.csv` rồi `dbt build`.

**Tự làm.** Thử thêm `1,paid,20` thay cho dòng âm. Kiểm thử unique phải phát hiện trùng mã. Xem phạm vi chạy bằng `dbt ls --select +sales`, dấu cộng phía trước chọn cả tổ tiên.

**Khi chuyển sang bảng lớn.** Với incremental, định nghĩa khóa duy nhất, lọc phần mới trong `is_incremental()` và chọn chiến lược cập nhật adapter hỗ trợ. Nếu đơn cũ thay đổi trạng thái, chỉ lọc theo ngày tạo sẽ bỏ sót. Với mart tổng hợp cần tính lại toàn bộ nhóm chịu ảnh hưởng. Kiểm tra kết quả incremental so với dựng toàn bộ trên tập nhỏ.

[Adapter DuckDB](https://github.com/duckdb/dbt-duckdb) · [Lệnh dbt build](https://docs.getdbt.com/reference/commands/build)

---

[← Apache Airflow](./10-Apache-Airflow.md) · [Danh sách 20 bài](./) · [Apache Spark / PySpark →](./12-Apache-Spark-PySpark.md)
