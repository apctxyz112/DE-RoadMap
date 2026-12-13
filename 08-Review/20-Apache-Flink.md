# 20 · Apache Flink

**Ưu tiên 8/10** · Gom sự kiện theo thời gian phát sinh, phân tích dữ liệu đến muộn và kiểm tra kết quả cửa sổ.

## Đặt đúng câu hỏi về thời gian

Một giao dịch phát sinh lúc 10 giờ 04 nhưng tới hệ thống lúc 10 giờ 07. Khi tổng hợp doanh thu theo giờ mua, phải đưa nó vào cửa sổ chứa thời điểm phát sinh nếu cửa sổ vẫn nhận dữ liệu.

| Khái niệm | Ý nghĩa |
|---|---|
| Event time | Thời điểm nghiệp vụ gắn trên sự kiện. |
| Processing time | Thời điểm hệ thống thực sự xử lý. Khi phát lại có thể khác lần đầu. |
| Watermark | Tín hiệu tiến độ event time. Hệ thống dùng nó để quyết định khi nào có thể phát kết quả cửa sổ. |
| Keyed state | Trạng thái theo khóa, ví dụ tổng tiền cho mỗi shop. `keyBy` định tuyến cùng khóa về cùng subtask của toán tử. |
| Checkpoint | Điểm khôi phục nhất quán cho state và vị trí nguồn có hỗ trợ. Savepoint thường được tạo chủ động để nâng cấp hoặc chuyển job. |
| Backpressure | Bước sau xử lý chậm khiến bước trước không thể tiếp tục phát nhanh như cũ. Kiểm tra sink, độ lệch khóa, tải và thời gian checkpoint. |

**Tumbling** chia khoảng cố định không chồng nhau, ví dụ mỗi 5 phút. **Sliding/Hop** có thể chồng nhau, ví dụ tính 10 phút gần nhất sau mỗi 5 phút. **Session** nhóm sự kiện theo khoảng im lặng, hữu ích để nhận diện phiên truy cập.

## Thực hành 1 · Dự đoán sự kiện muộn

Dùng Python 3, lưu `window.py` và chạy `python3 window.py`. Mốc 0 là 10 giờ 00. Quy ước mô phỏng một nguồn, watermark cập nhật sau từng dòng bằng phút lớn nhất đã thấy trừ 2. Đóng cửa sổ khi watermark đạt biên cuối, không cho phép cập nhật sau đóng. Đầu vào theo **thứ tự tới**.

```python
events = [(1, 100), (6, 80), (4, 50), (8, 20), (3, 30), (10, 60)]
watermark = float("-inf")
pending, finished, late = {}, {}, []

def close(mark):
    for start in sorted(list(pending)):
        if start + 5 <= mark:
            finished[start] = pending.pop(start)

for minute, amount in events:
    start = minute // 5 * 5
    if start + 5 <= watermark:
        late.append((minute, amount))
    else:
        pending[start] = pending.get(start, 0) + amount
    watermark = max(watermark, minute - 2)
    close(watermark)
    print(minute, watermark, dict(pending), dict(finished))

close(float("inf"))  # Chỉ áp dụng vì đây là tập hữu hạn
print(finished, late)
assert finished == {0: 150, 5: 100, 10: 60}
assert late == [(3, 30)]
```

- Sau phút 6, watermark là 4. Dòng phút 4 đến sau nhưng cửa sổ `[0,5)` chưa đóng nên tổng lên 150.
- Sau phút 8, watermark là 6, cửa sổ đầu đã đóng. Dòng phút 3 đến lúc này bị tách ra. Phút 10 thuộc cửa sổ mới.
- Đổi độ trễ từ 2 thành 6 rồi tự cập nhật assert. Kỳ vọng cửa sổ đầu **180**, không còn dòng muộn. Đổi lại, hệ thống chờ lâu hơn và giữ state lâu hơn.

Trong Flink thật, watermark có thể phát định kỳ. Toán tử nhiều đầu vào thường tiến theo watermark nhỏ nhất của các đầu vào đang hoạt động. Một partition im lặng có thể làm chậm cả job. Xem cấu hình idleness, chính sách nhận muộn và khả năng cập nhật kết quả ở sink.

## Thực hành 2 · Chạy Flink SQL trên dữ liệu hữu hạn

Dùng Docker Compose v2. Trong thư mục trống, tạo `compose.yaml`. Bài này kiểm tra cách chia cửa sổ bằng batch SQL, nên tất cả bản ghi đều được tính.

```yaml
name: review20flink
services:
  jobmanager:
    image: flink:1.20.6-scala_2.12
    command: jobmanager
    environment:
      FLINK_PROPERTIES: |
        jobmanager.rpc.address: jobmanager
        rest.address: jobmanager
  taskmanager:
    image: flink:1.20.6-scala_2.12
    command: taskmanager
    depends_on: [jobmanager]
    environment:
      FLINK_PROPERTIES: |
        jobmanager.rpc.address: jobmanager
        taskmanager.numberOfTaskSlots: 2
```

```bash
docker compose up -d
docker compose logs --tail=15 taskmanager
docker compose exec jobmanager ./bin/sql-client.sh
```

Chờ TaskManager đăng ký thành công rồi dán vào SQL Client.

```sql
SET 'execution.runtime-mode' = 'batch';
SET 'parallelism.default' = '1';
SET 'sql-client.execution.result-mode' = 'tableau';
CREATE TEMPORARY VIEW sales AS
SELECT * FROM (VALUES
 (TIMESTAMP '2026-01-01 10:01:00',100),
 (TIMESTAMP '2026-01-01 10:06:00',80),
 (TIMESTAMP '2026-01-01 10:04:00',50),
 (TIMESTAMP '2026-01-01 10:08:00',20),
 (TIMESTAMP '2026-01-01 10:03:00',30),
 (TIMESTAMP '2026-01-01 10:10:00',60)
) AS t(event_ts,amount);
SELECT window_start, window_end, SUM(amount) AS revenue
FROM TABLE(TUMBLE(TABLE sales, DESCRIPTOR(event_ts), INTERVAL '5' MINUTES))
GROUP BY window_start, window_end
ORDER BY window_start;
```

Kết quả theo thứ tự là **180, 100, 60**. Chênh 30 so với lần mô phỏng đầu vì batch tính cả dòng phút 3. Thoát bằng `QUIT;` rồi chạy `docker compose down`.

## Tự kiểm tra trước khi vận hành

- Muốn dùng SQL streaming, khai báo cột thời gian và watermark trên nguồn, ví dụ `WATERMARK FOR event_ts AS event_ts - INTERVAL '2' MINUTE`. Xác định rõ dữ liệu muộn sẽ được bỏ, ghi luồng riêng hay tính bù.
- Nếu job khởi động lại từ checkpoint, một số bản tin có thể được xử lý lại. Để kết quả đầu cuối không trùng cần nguồn đọc lại được và sink có giao dịch phối hợp hoặc ghi theo khóa idempotent như (shop, window_start).
- Khi đầu ra ngừng cập nhật, phân biệt việc không có sự kiện, watermark không tiến, và sink ghi chậm. So sánh tốc độ vào/ra, watermark, trạng thái checkpoint và backlog của nguồn.

[Flink Window TVF](https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/dev/table/sql/queries/window-tvf/) · [Flink trên Docker](https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/deployment/resource-providers/standalone/docker/)

---

[← Debezium CDC](./19-Debezium-CDC.md) · [Danh sách 20 bài](./)
