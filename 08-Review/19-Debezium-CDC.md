# 19 · Debezium CDC

**Ưu tiên 8/10** · Đọc sự kiện thay đổi và dựng lại trạng thái đích qua thêm, sửa, xóa và phát lại.

## Theo dõi thay đổi từ PostgreSQL

CDC (Change Data Capture) thu nhận các thay đổi của dữ liệu. Với PostgreSQL, Debezium có thể đọc ảnh chụp ban đầu rồi tiếp tục từ nhật ký WAL qua logical decoding. So với quét theo updated_at, cách này còn ghi nhận được xóa cứng nếu cấu hình nguồn phù hợp.

| Thành phần | Ý nghĩa khi vận hành |
|---|---|
| Publication | Xác định tập bảng và thay đổi PostgreSQL công bố cho logical replication. |
| Replication slot | Giữ vị trí cần thiết để consumer có thể đọc tiếp. Nếu connector dừng lâu, WAL có thể tích tụ. |
| LSN | Vị trí trong WAL. Nhiều thay đổi có thể cùng giao dịch, không giả định LSN là ID duy nhất cho mỗi dòng. |
| Kafka Connect | Môi trường chạy connector và lưu tiến độ đọc nguồn. Consumer phía sau có offset Kafka riêng. |
| Key, before, after | Key thường dựa trên khóa chính. before là trạng thái cũ trong phạm vi nguồn cung cấp, after là trạng thái mới. PostgreSQL mặc định có thể chỉ có khóa ở before. |

`op=r` là bản ghi đọc từ snapshot, `c` là thêm, `u` là sửa, `d` là xóa. Sau sự kiện xóa có thể có tombstone cùng key với value null để phục vụ compaction. Phân biệt tombstone với sự kiện có `after=null` và `op=d`.

## Thực hành 1 · Tự viết consumer nhỏ bằng Python

Lưu `cdc.py` rồi chạy `python3 cdc.py`. Mô phỏng **một topic, một partition**, thứ tự tăng theo offset. Mỗi phần tử gồm offset Kafka, khóa và phần payload đã bỏ vỏ schema. Dữ liệu mẫu chỉ giữ các trường cần để hiểu logic.

```python
events = [
    (0, 1, {"op":"r", "after":{"id":1, "amount":100}}),
    (1, 2, {"op":"c", "after":{"id":2, "amount":80}}),
    (2, 1, {"op":"u", "before":{"id":1}, "after":{"id":1, "amount":120}}),
    (3, 2, {"op":"d", "before":{"id":2}, "after":None}),
    (4, 2, None),
]
target, last = {}, {}

def apply(offset, key, value):
    if offset <= last.get(key, -1):
        return
    if value is None or value["op"] == "d":
        target.pop(key, None)
    elif value["op"] in {"r", "c", "u"}:
        assert value["after"]["id"] == key
        target[key] = value["after"]["amount"]
    else:
        raise ValueError("Loại sự kiện chưa hỗ trợ")
    last[key] = offset

for event in events:
    apply(*event)
    print(event[0], dict(target))
for event in events:
    apply(*event)
assert target == {1: 120} and last == {1: 2, 2: 4}
```

Tổng tiền sau mỗi bước là **100, 180, 200, 120, 120**. Khóa 2 đã bị xóa nhưng vẫn cần nhớ phiên bản để không hồi sinh bản ghi cũ. Thử `apply(1, 2, events[1][2])` sau vòng lặp. Nếu xóa bộ nhớ phiên bản của khóa 2 trước khi thử, đơn cũ sẽ quay lại.

Trong hệ thật cần lưu trạng thái bền vững và phối hợp ghi đích với đánh dấu đã xử lý. Không so offset của partition khác nhau. Offset Kafka còn có thể thay đổi nếu cùng sự kiện nguồn được xuất lại thành bản tin mới. Khi đó cần định danh sự kiện nguồn hoặc phiên bản nghiệp vụ đáng tin cậy.

## Thực hành 2 · Xem sự kiện thật bằng Debezium

Tùy chọn nâng cao dùng Docker Compose v2, curl và Bash. Tạo `compose.yaml` trong thư mục trống. Lab chỉ dùng mật khẩu thử trong mạng Docker riêng. Tài khoản khởi tạo có quyền quản trị để đơn giản hóa lab. Khi triển khai cần tài khoản replication có phạm vi quyền phù hợp.

```yaml
name: review19cdc
services:
  pg:
    image: postgres:16
    command: ["postgres", "-c", "wal_level=logical"]
    environment:
      POSTGRES_PASSWORD: lab_only
      POSTGRES_DB: shop
  kafka:
    image: apache/kafka:3.9.1
    environment:
      KAFKA_NODE_ID: 1
      KAFKA_PROCESS_ROLES: broker,controller
      KAFKA_LISTENERS: PLAINTEXT://:9092,CONTROLLER://:9093
      KAFKA_ADVERTISED_LISTENERS: PLAINTEXT://kafka:9092
      KAFKA_CONTROLLER_LISTENER_NAMES: CONTROLLER
      KAFKA_LISTENER_SECURITY_PROTOCOL_MAP: CONTROLLER:PLAINTEXT,PLAINTEXT:PLAINTEXT
      KAFKA_CONTROLLER_QUORUM_VOTERS: 1@kafka:9093
      KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR: 1
      KAFKA_TRANSACTION_STATE_LOG_REPLICATION_FACTOR: 1
      KAFKA_TRANSACTION_STATE_LOG_MIN_ISR: 1
  connect:
    image: quay.io/debezium/connect:3.1
    ports: ["127.0.0.1:18083:8083"]
    environment:
      BOOTSTRAP_SERVERS: kafka:9092
      GROUP_ID: review19
      CONFIG_STORAGE_TOPIC: review_configs
      OFFSET_STORAGE_TOPIC: review_offsets
      STATUS_STORAGE_TOPIC: review_status
      CONFIG_STORAGE_REPLICATION_FACTOR: 1
      OFFSET_STORAGE_REPLICATION_FACTOR: 1
      STATUS_STORAGE_REPLICATION_FACTOR: 1
```

Chạy `docker compose up -d pg kafka`. Chờ `docker compose exec pg pg_isready -h 127.0.0.1 -U postgres` báo sẵn sàng và `docker compose exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:9092 --list` chạy thành công. Sau đó tạo bảng và bật Connect.

```bash
docker compose exec -T pg psql -U postgres -d shop -c 'CREATE TABLE orders(id int PRIMARY KEY, amount int); INSERT INTO orders VALUES (1,100);'
docker compose up -d connect
```

Chờ `curl -fsS http://localhost:18083/connector-plugins` có PostgresConnector. Nếu chưa sẵn sàng, xem `docker compose logs --tail=40 connect`. Đăng ký cấu hình qua REST.

```bash
curl -fsS -X PUT http://localhost:18083/connectors/shop/config \
  -H 'Content-Type: application/json' -d '{
    "connector.class":"io.debezium.connector.postgresql.PostgresConnector",
    "database.hostname":"pg","database.port":"5432",
    "database.user":"postgres","database.password":"lab_only",
    "database.dbname":"shop","plugin.name":"pgoutput",
    "topic.prefix":"demo","table.include.list":"public.orders",
    "slot.name":"review19_slot","publication.name":"review19_pub",
    "publication.autocreate.mode":"filtered","snapshot.mode":"initial"
  }'
curl -fsS http://localhost:18083/connectors/shop/status
```

Chờ connector và task đều RUNNING. Trong terminal thứ hai ở cùng thư mục, chạy lệnh sau. Chờ bản ghi đầu có `"op":"r"` trước khi thay đổi dữ liệu. Tìm trường op trong payload của JSON.

```bash
docker compose exec kafka /opt/kafka/bin/kafka-console-consumer.sh \
  --bootstrap-server kafka:9092 --topic demo.public.orders --from-beginning \
  --property print.key=true
```

Tại terminal đầu, chạy các lệnh SQL qua psql.

```bash
docker compose exec -T pg psql -U postgres -d shop <<'SQL'
INSERT INTO orders VALUES (2,80);
UPDATE orders SET amount=120 WHERE id=1;
DELETE FROM orders WHERE id=2;
SELECT * FROM orders;
SELECT slot_name, active, confirmed_flush_lsn FROM pg_replication_slots;
SQL
```

Đối chiếu chuỗi c, u, d rồi tombstone với mô phỏng. DB chỉ còn đơn 1 giá 120. Dừng consumer bằng Ctrl+C. Dọn bằng `docker compose down -v` **chỉ trong dự án lab này** khi đã xem xong, lệnh xóa dữ liệu thử trong các volume liên quan.

[Tài liệu Debezium PostgreSQL](https://debezium.io/documentation/reference/3.1/connectors/postgresql.html)

---

[← CI/CD](./18-CI-CD.md) · [Danh sách 20 bài](./) · [Apache Flink →](./20-Apache-Flink.md)
