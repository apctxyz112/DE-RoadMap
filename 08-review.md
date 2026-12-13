# 08-review

## Tự học Data Engineering trên YouTube

**Nếu mới bắt đầu**, xem [Data Engineering Course for Beginners · freeCodeCamp · khoảng 3 giờ](https://www.youtube.com/watch?v=PHsC_t0j1dU) để hình dung cách SQL, Docker, dbt và Airflow làm việc cùng nhau.

**Cách dùng checklist** — Học link đầu mỗi mục trước. Dấu → dẫn đến bài thực hành hoặc phần học sâu hơn. Các mốc thời gian mở đúng chương trong video. Đánh dấu khi bạn tự làm được bài thử bên dưới.

**Thứ tự thực hành gợi ý** — 01–03 → 07–09 → 04–06 → 10–11 → 17–18 → 12–14 → 16 → 15 → 19–20. Nếu đã biết SQL và Python, có thể bắt đầu bằng dự án API ở mục 06.

> Nếu dùng Codespaces, hãy tận dụng terminal Bash để làm các bài Linux và Docker. Các bài dùng AWS, Snowflake hoặc dịch vụ cloud có thể phát sinh phí. Kiểm tra tài nguyên đang chạy và dọn tài nguyên thử sau buổi học.

## Kiến thức nền và xử lý dữ liệu

- [ ] 01. SQL
  - [SQL từ cơ bản đến nâng cao · Data with Baraa · 30 giờ](https://www.youtube.com/watch?v=SSKVgrwhzus)
  - [JOIN 02:47:57](https://www.youtube.com/watch?v=SSKVgrwhzus&t=10077s) · [Window functions 08:50:11](https://www.youtube.com/watch?v=SSKVgrwhzus&t=31811s) · [CTE 14:18:08](https://www.youtube.com/watch?v=SSKVgrwhzus&t=51488s) · [Execution plan 20:20:31](https://www.youtube.com/watch?v=SSKVgrwhzus&t=73231s)
  - **Tự làm** — Tính doanh thu theo ngày, giữ cả ngày không có đơn và kiểm tra tổng sau khi JOIN.

- [ ] 02. Python
  - [Python từ số 0 · Data with Baraa · 13 giờ](https://www.youtube.com/watch?v=Rq5gJVxz55Q) → [Python cho Data Engineer · Data with Jay](https://www.youtube.com/watch?v=XMmfJFS_MFQ)
  - [Đọc tệp 2:21:31](https://www.youtube.com/watch?v=XMmfJFS_MFQ&t=8491s) · [Pandas 4:29:37](https://www.youtube.com/watch?v=XMmfJFS_MFQ&t=16177s) · [Xử lý lỗi và log 5:37:48](https://www.youtube.com/watch?v=XMmfJFS_MFQ&t=20268s) · [Database và API 6:50:06](https://www.youtube.com/watch?v=XMmfJFS_MFQ&t=24606s)
  - **Tự làm** — Đọc API phân trang, chuẩn hóa JSON, tách dòng lỗi và nạp dữ liệu sạch vào PostgreSQL.

- [ ] 03. PostgreSQL & Database
  - [PostgreSQL Full Course · Amigoscode trên freeCodeCamp](https://www.youtube.com/watch?v=qw--VYLpxG4) → [Index và cách đọc kế hoạch truy vấn · Dev Portal](https://www.youtube.com/watch?v=whHvqayU38c)
  - [Ràng buộc 0:49:12](https://www.youtube.com/watch?v=qw--VYLpxG4&t=2952s) · [Khóa ngoại 3:19:48](https://www.youtube.com/watch?v=qw--VYLpxG4&t=11988s) · [Xuất CSV 3:47:27](https://www.youtube.com/watch?v=qw--VYLpxG4&t=13647s)
  - **Tự làm** — Tạo bảng khách và đơn hàng, thử chèn sai khóa ngoại rồi so sánh kế hoạch truy vấn trước và sau khi tạo index.

- [ ] 04. Data Modeling
  - [Nhập môn Star Schema · Kahan Data Solutions](https://www.youtube.com/watch?v=gRE3E7VUzRU) → [Data Modeling Masterclass · Ansh Lamba](https://www.youtube.com/watch?v=K7C1sWKQU-o)
  - [Fact và dimension 1:45:58](https://www.youtube.com/watch?v=K7C1sWKQU-o&t=6358s) · [SCD 1 và 2 2:41:14](https://www.youtube.com/watch?v=K7C1sWKQU-o&t=9674s) · [Đào sâu 100 tình huống thiết kế · sthithapragna](https://www.youtube.com/watch?v=NI0NoSSlfdk)
  - **Tự làm** — Vẽ mô hình sao, giải thích một dòng fact biểu diễn gì và lưu lịch sử khách chuyển địa chỉ.

- [ ] 05. Data Warehouse
  - [Xây kho dữ liệu SQL từ đầu · Data with Baraa](https://www.youtube.com/watch?v=9GVqKuTVANE)
  - [Bronze 1:13:14](https://www.youtube.com/watch?v=9GVqKuTVANE&t=4394s) · [Silver 1:50:31](https://www.youtube.com/watch?v=9GVqKuTVANE&t=6631s) · [Gold 3:28:09](https://www.youtube.com/watch?v=9GVqKuTVANE&t=12489s)
  - **Tự làm** — Nạp dữ liệu gốc, chuẩn hóa tên và kiểu cột, sau đó tạo bảng báo cáo. Nếu đã làm dự án kho dữ liệu ở cuối khóa SQL, dùng bài này để đối chiếu.

- [ ] 06. ETL / ELT
  - [ETL và ELT qua ví dụ Python · Luke Byrne](https://www.youtube.com/watch?v=wI66LNN9kBM) → [Dự án từ API đến PostgreSQL · Data Network](https://www.youtube.com/watch?v=R0nctNQh-Kg)
  - **Tự làm** — Tách code thành ba bước extract, transform, load. Chạy lại cùng một lô và kiểm tra số đơn không tăng.

- [ ] 07. Git / GitHub
  - [Git & GitHub từ đầu · freeCodeCamp](https://www.youtube.com/watch?v=mAFoROnOfHs)
  - [Branch 0:40:58](https://www.youtube.com/watch?v=mAFoROnOfHs&t=2458s) · [Xử lý xung đột 0:47:43](https://www.youtube.com/watch?v=mAFoROnOfHs&t=2863s) · [Pull request 1:16:48](https://www.youtube.com/watch?v=mAFoROnOfHs&t=4608s)
  - **Tự làm** — Tạo nhánh sửa truy vấn, xem diff, xử lý xung đột rồi mở một pull request trong repo thử.

## Môi trường, điều phối và xử lý phân tán

- [ ] 08. Linux / Bash
  - [50 lệnh Linux thường dùng · freeCodeCamp](https://www.youtube.com/watch?v=ZtqBQ68cfJc) → [Bash Scripting for Beginners · freeCodeCamp](https://www.youtube.com/watch?v=tK9Oc6AEnR4)
  - [Pipe 1:53:52](https://www.youtube.com/watch?v=ZtqBQ68cfJc&t=6832s) · [grep 2:32:10](https://www.youtube.com/watch?v=ZtqBQ68cfJc&t=9130s) · [Mã thoát 41:31](https://www.youtube.com/watch?v=tK9Oc6AEnR4&t=2491s) · [AWK 42:30](https://www.youtube.com/watch?v=tK9Oc6AEnR4&t=2550s)
  - **Tự làm** — Viết script đếm dòng CSV, lưu lỗi vào log và trả mã khác 0 khi thiếu tệp.

- [ ] 09. Docker
  - [Docker Tutorial for Beginners · TechWorld with Nana](https://www.youtube.com/watch?v=3c-iBn73dDE)
  - [Docker Compose 1:29:49](https://www.youtube.com/watch?v=3c-iBn73dDE&t=5389s) · [Dockerfile 1:42:02](https://www.youtube.com/watch?v=3c-iBn73dDE&t=6122s) · [Volume 2:27:26](https://www.youtube.com/watch?v=3c-iBn73dDE&t=8846s)
  - **Tự làm** — Chạy Python và PostgreSQL trong hai container. Kết nối qua tên service rồi tạo lại container DB để kiểm tra dữ liệu vẫn còn.

- [ ] 10. Apache Airflow
  - [Airflow cơ bản với Docker · coder2j · 2 giờ](https://www.youtube.com/watch?v=K9AnJ9_ZAXE) → [Airflow Full Course · Ansh Lamba](https://www.youtube.com/watch?v=IiczxlbQb8s)
  - [XCom 45:04](https://www.youtube.com/watch?v=K9AnJ9_ZAXE&t=2704s) · [TaskFlow API 52:53](https://www.youtube.com/watch?v=K9AnJ9_ZAXE&t=3173s) · [Catchup và backfill 57:56](https://www.youtube.com/watch?v=K9AnJ9_ZAXE&t=3476s) · [Nạp tăng dần 4:40:58](https://www.youtube.com/watch?v=IiczxlbQb8s&t=16858s)
  - **Tự làm** — Viết DAG lấy dữ liệu, kiểm tra và nạp theo ngày. Tìm log, XCom và chạy lại một ngày lỗi. Hai khóa dùng môi trường khác nhau, hãy theo phần cài đặt của một khóa khi thực hành.

- [ ] 11. dbt
  - [dbt cho Data Engineer · Data with Jay](https://www.youtube.com/watch?v=us1rf2iynOY) → [Dự án Airbnb với dbt, Snowflake và AWS · Ansh Lamba](https://www.youtube.com/watch?v=3SZSDKEZqoA)
  - [Materialization 2:51:34](https://www.youtube.com/watch?v=us1rf2iynOY&t=10294s) · [Jinja và macro 3:15:36](https://www.youtube.com/watch?v=us1rf2iynOY&t=11736s) · [Data tests 4:34:59](https://www.youtube.com/watch?v=us1rf2iynOY&t=16499s) · [Snapshot SCD 2 4:48:07](https://www.youtube.com/watch?v=3SZSDKEZqoA&t=17287s)
  - **Tự làm** — Dùng source và ref để nối staging với mart. Thử cho một mã đơn bị trùng để kiểm tra dbt có báo lỗi.

- [ ] 12. Apache Spark / PySpark
  - [PySpark cho Data Engineer · Data with Jay](https://www.youtube.com/watch?v=laP5dL0By84) → [Thực hành và tối ưu qua Spark UI · Ease With Data](https://www.youtube.com/watch?v=5RosqOeJrrs)
  - [Schema 3:13:58](https://www.youtube.com/watch?v=laP5dL0By84&t=11638s) · [Join 4:30:45](https://www.youtube.com/watch?v=laP5dL0By84&t=16245s) · [Window 5:06:37](https://www.youtube.com/watch?v=laP5dL0By84&t=18397s) · [Shuffle 2:38:45](https://www.youtube.com/watch?v=5RosqOeJrrs&t=9525s)
  - **Tự làm** — Đọc CSV với schema cố định, chọn bản ghi mới nhất theo mã đơn, ghi Parquet rồi tìm bước shuffle trong Spark UI.

## Lưu trữ, cloud và truyền sự kiện

- [ ] 13. Data Lake / S3
  - [Amazon S3 cho người mới · Be A Better Dev](https://www.youtube.com/watch?v=L3dYocCSU-E) → [Dựng Data Lake với S3, Glue và Athena · becloudready](https://www.youtube.com/watch?v=QMoGQKZj6ls)
  - [CSV sang Parquet phân vùng 14:00](https://www.youtube.com/watch?v=QMoGQKZj6ls&t=840s) · [So sánh dữ liệu quét 17:30](https://www.youtube.com/watch?v=QMoGQKZj6ls&t=1050s)
  - **Tự làm** — Tách vùng raw và clean, phân vùng theo ngày rồi so sánh lượng dữ liệu Athena quét khi đọc CSV và Parquet.

- [ ] 14. AWS
  - [AWS Data Engineering thực hành · learn by doing it · hơn 7 giờ](https://www.youtube.com/watch?v=qiyBd7oZHPo)
  - [IAM 00:54:29](https://www.youtube.com/watch?v=qiyBd7oZHPo&t=3269s) · [Lambda 01:19:20](https://www.youtube.com/watch?v=qiyBd7oZHPo&t=4760s) · [Glue 02:03:06](https://www.youtube.com/watch?v=qiyBd7oZHPo&t=7386s) · [Athena 04:07:20](https://www.youtube.com/watch?v=qiyBd7oZHPo&t=14840s) · [CloudWatch 05:31:04](https://www.youtube.com/watch?v=qiyBd7oZHPo&t=19864s) · [Kinesis 06:43:29](https://www.youtube.com/watch?v=qiyBd7oZHPo&t=24209s)
  - **Tự làm** — Vẽ luồng từ S3 đến bảng truy vấn, xác định quyền cho từng bước và cách phát hiện một lô bị trễ.

- [ ] 15. Apache Kafka
  - [Kafka và thực hành dòng lệnh · Selenium Express](https://www.youtube.com/watch?v=MkcrLzbu9tc) → [Kafka cho Data Engineer · Data with Jay](https://www.youtube.com/watch?v=wanQj6_-8qQ)
  - [Docker và KRaft 2:05:24](https://www.youtube.com/watch?v=wanQj6_-8qQ&t=7524s) · [Partition 4:26:09](https://www.youtube.com/watch?v=wanQj6_-8qQ&t=15969s) · [Offset 4:56:46](https://www.youtube.com/watch?v=wanQj6_-8qQ&t=17806s) · [Consumer group 6:12:41](https://www.youtube.com/watch?v=wanQj6_-8qQ&t=22361s) · [Commit 7:37:59](https://www.youtube.com/watch?v=wanQj6_-8qQ&t=27479s)
  - **Tự làm** — Gửi ba sự kiện của hai đơn, đọc bằng hai consumer group và giải thích điều gì xảy ra khi consumer khởi động lại.

## Định dạng bảng và chất lượng dữ liệu

- [ ] 16. Apache Iceberg
  - [Iceberg trên S3 và Athena · Johnny Chivers](https://www.youtube.com/watch?v=iGvj1gjbwl0) → [Dựng lakehouse trên máy với Spark và Iceberg · Dremio](https://www.youtube.com/watch?v=X3wfVaSQS_c)
  - [Tạo bảng 13:58](https://www.youtube.com/watch?v=iGvj1gjbwl0&t=838s) · [Time travel 22:43](https://www.youtube.com/watch?v=iGvj1gjbwl0&t=1363s) · [Dọn tài nguyên AWS 27:23](https://www.youtube.com/watch?v=iGvj1gjbwl0&t=1643s)
  - **Tự làm** — Sửa giá một đơn, truy vấn lại snapshot cũ và đối chiếu tổng tiền trước và sau khi sửa. Có thể chọn bài Dremio nếu muốn dùng máy cục bộ.

- [ ] 17. Data Quality
  - [Kiểm thử dữ liệu trong dbt · Juanalytics](https://www.youtube.com/watch?v=bvZ-rJm7uMU) → [Great Expectations với Python · Anuj Syal](https://www.youtube.com/watch?v=oxOj30rl_xs)
  - [Kiểm tra độ mới 2:32](https://www.youtube.com/watch?v=bvZ-rJm7uMU&t=152s) · [Generic tests 3:33](https://www.youtube.com/watch?v=bvZ-rJm7uMU&t=213s) · [Unit tests 6:00](https://www.youtube.com/watch?v=bvZ-rJm7uMU&t=360s)
  - **Tự làm** — Cố tình đưa vào mã trùng, trường bắt buộc bị trống và số tiền âm. Xác định lỗi nào phải chặn xuất báo cáo.

## Tự động hóa và xử lý thời gian thực

- [ ] 18. CI/CD
  - [GitHub Actions cho người mới · GitHub](https://www.youtube.com/watch?v=BQrohJ3PT7I) → [CI/CD, kiểm thử và triển khai · AI Hints](https://www.youtube.com/watch?v=PQ98owrL4rs)
  - [Chạy test và đọc log 28:07](https://www.youtube.com/watch?v=PQ98owrL4rs&t=1687s) · [Sửa bản build lỗi 30:27](https://www.youtube.com/watch?v=PQ98owrL4rs&t=1827s) · [Phụ thuộc giữa các job 49:29](https://www.youtube.com/watch?v=PQ98owrL4rs&t=2969s)
  - **Tự làm** — Tạo workflow chạy kiểm thử Python khi mở pull request. Thử làm sai một phép tính, xem log và sửa cho test đạt.

- [ ] 19. Debezium CDC
  - [Debezium từ đầu, PostgreSQL → Kafka · Khanh Nguyen J · tiếng Việt](https://www.youtube.com/watch?v=updVdEuQvcE) → [Kafka Connect, Debezium và Redis với Docker · Sepahram Data Eng. School](https://www.youtube.com/watch?v=Uxn5pJRhmjM)
  - **Tự làm** — Thêm, sửa và xóa cùng một đơn ở PostgreSQL. Đọc ba sự kiện Kafka, so sánh before và after rồi dựng lại trạng thái cuối.

- [ ] 20. Apache Flink
  - [Flink cho Data Engineer · Data with Jay](https://www.youtube.com/watch?v=Bn9NJRKcdKA) → [Watermark trong Flink SQL · Confluent](https://www.youtube.com/watch?v=PWLjEyJxhg0)
  - [PyFlink Table API 2:52:02](https://www.youtube.com/watch?v=Bn9NJRKcdKA&t=10322s) · [Flink SQL 3:21:37](https://www.youtube.com/watch?v=Bn9NJRKcdKA&t=12097s) · [Cửa sổ và dữ liệu đến trễ 3:49:48](https://www.youtube.com/watch?v=Bn9NJRKcdKA&t=13788s) · [Checkpoint 5:11:52](https://www.youtube.com/watch?v=Bn9NJRKcdKA&t=18712s)
  - **Tự làm** — Tính doanh thu theo cửa sổ 5 phút, gửi một sự kiện muộn và giải thích khi nào kết quả được cập nhật.

## Ba dự án ghép các kỹ năng

| Khi đã học | Video hướng dẫn | Kết quả cần tự làm được |
|---|---|---|
| 01–03, 06, 09–10 | [Dữ liệu thời tiết · Attention Node](https://www.youtube.com/watch?v=w9Ke-BMettc) | Lấy dữ liệu thời tiết bằng Airflow, nạp PostgreSQL và hiển thị trong Metabase. |
| 01–06, 10, 12, 17 | [ShopFlow · FlowForge Lab](https://www.youtube.com/watch?v=5p-wHnqckDQ) | Xử lý dữ liệu đơn hàng bằng Python, SQL và PySpark, kiểm tra chất lượng rồi chạy lại theo ngày trong Airflow. |
| 02, 09–10, 12, 15 | [Realtime Data Streaming · CodeWithYu](https://www.youtube.com/watch?v=GqAcTrqKcrY) | Theo dõi một sự kiện từ API qua Airflow, Kafka và Spark tới Cassandra. |

Khi làm dự án, lưu lại sơ đồ luồng dữ liệu, lệnh chạy, một ví dụ đầu vào và kết quả đối soát. Thử chạy cùng dữ liệu hai lần để kiểm tra đầu ra có bị trùng.
