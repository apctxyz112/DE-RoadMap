# 15 · Apache Kafka

**Ưu tiên 9/10** · Gửi và đọc sự kiện, giải thích offset, nhóm tiêu thụ và khả năng đọc lại.

## Theo dấu một sự kiện

Một producer ghi bản tin gồm key, value và metadata vào topic. Mỗi topic chia thành partition. Broker lưu log, mỗi bản ghi có offset trong partition của nó. Consumer nhận dữ liệu và có thể lưu vị trí đọc cho consumer group.

| Câu hỏi | Câu trả lời cần nắm |
|---|---|
| Thứ tự được giữ ở đâu? | Trong một partition. Dùng order_id làm key để gom sự kiện cùng đơn với cách phân vùng ổn định. Tăng số partition có thể đổi ánh xạ key. |
| Ai đọc được cùng dữ liệu? | Hai group độc lập đọc cùng log. Trong một group thông thường, mỗi partition được giao tối đa một consumer tại một thời điểm. |
| Đọc xong có mất bản tin? | Chính sách retention quản lý thời gian hoặc dung lượng giữ log. Compaction giữ giá trị mới theo khóa theo thời gian, có thể còn nhiều phiên bản trước khi dọn. |
| Offset commit là gì? | Vị trí group sẽ đọc tiếp khi khôi phục. Lag thường tính bằng log end offset trừ committed offset trên mỗi partition. |
| Broker hỏng thì sao? | Partition có leader và có thể có replica. Replication factor 1 trong lab không chịu được mất bản sao duy nhất. |

## Thực hành · Một đơn cập nhật hai lần

Dùng Bash và Docker. Mọi CLI chạy bên trong container. Lab dùng **một partition** để nhìn rõ thứ tự và không mở cổng ra máy host.

```bash
docker run -d --rm --name review-kafka apache/kafka:3.9.1
kafka_cli() {
  local program="$1"
  shift
  docker exec -i review-kafka "/opt/kafka/bin/kafka-$program.sh" \
    --bootstrap-server localhost:9092 "$@"
}
docker logs --tail 15 review-kafka
```

Chờ broker khởi động rồi chạy tiếp trong cùng terminal. Nếu báo chưa kết nối được, xem `docker logs review-kafka` và chạy lại bước tạo topic sau khi broker sẵn sàng.

```bash
kafka_cli topics --create --if-not-exists --topic orders --partitions 1 --replication-factor 1
kafka_cli topics --describe --topic orders
printf '101:created\n102:created\n101:paid\n' | \
  kafka_cli console-producer --topic orders --property parse.key=true --property key.separator=:
kafka_cli console-consumer --topic orders --group reporting --from-beginning \
  --max-messages 3 --timeout-ms 15000 --property print.key=true \
  --property print.partition=true --property print.offset=true
```

Trên topic mới, mong đợi 3 sự kiện có offset 0, 1, 2. Trạng thái mới nhất của 101 là paid, của 102 là created. Đếm sự kiện sẽ ra 3, đếm mã đơn khác nhau chỉ ra 2.

```bash
kafka_cli consumer-groups --describe --group reporting
kafka_cli console-consumer --topic orders --group audit --from-beginning \
  --max-messages 3 --timeout-ms 15000 --property print.key=true
```

Nhóm audit vẫn đọc được 3 sự kiện. Nếu reporting đã commit đủ, CURRENT-OFFSET và LOG-END-OFFSET đều bằng 3, LAG bằng 0. Nếu chưa thấy offset, kiểm tra thời điểm commit của consumer. `--from-beginning` được dùng khi không có offset hợp lệ, không tự đặt lại offset đã lưu của group.

## Suy luận khi consumer gặp lỗi

- Commit trước khi ghi đích, rồi tiến trình dừng, có thể mất xử lý. Đây là rủi ro của at-most-once.
- Ghi đích xong nhưng chết trước commit, bản tin có thể tới lại. Với at-least-once, dùng event_id duy nhất hoặc cặp khóa và phiên bản để ghi lặp an toàn.
- Giao dịch Kafka có thể phối hợp đọc, ghi topic và offset. Khi ghi ra database ngoài Kafka, vẫn cần cơ chế phối hợp hoặc chống trùng ở đích.
- Thử tính lag khi log end là 120 và committed là 95. Còn **25 vị trí offset**. Kiểm tra tải từng partition, độ trễ ghi đích và số lần rebalance trước khi tăng số consumer. Với 3 partition, consumer thứ tư cùng group có thể rảnh.

Kết thúc bằng `docker stop review-kafka`. Container thực hành tự xóa, log trong container sẽ mất.

[Kafka Quickstart](https://kafka.apache.org/39/getting-started/quickstart/)

---

[← AWS](./14-AWS.md) · [Danh sách 20 bài](./) · [Apache Iceberg →](./16-Apache-Iceberg.md)
