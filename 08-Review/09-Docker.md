# 09 · Docker

**Ưu tiên 9.5/10** · Chạy cơ sở dữ liệu trong container, kiểm tra kết nối và chứng minh dữ liệu còn sau khi tạo lại container.

## Nắm đúng các thành phần

| Thành phần | Vai trò | Ví dụ |
|---|---|---|
| Dockerfile | Công thức dựng image | FROM chọn nền, WORKDIR đặt thư mục, COPY chép tệp, RUN chạy lúc build, CMD đặt lệnh mặc định |
| Image | Mẫu có các lớp chỉ đọc | `postgres:16`. Ghim phiên bản để kiểm soát nâng cấp. |
| Container | Một lần chạy image với lớp ghi riêng | Khi xóa container, dữ liệu chỉ ở lớp ghi sẽ mất. |
| Named volume | Dữ liệu do Docker quản lý | Lưu thư mục dữ liệu PostgreSQL qua nhiều lần tạo lại. |
| Bind mount | Ánh xạ đường dẫn máy chạy Docker vào container | Gắn thư mục mã nguồn để sửa nhanh. Có thể dùng chế độ chỉ đọc `:ro`. |
| Network | Kết nối các service bằng tên | Trong cùng mạng Compose, ứng dụng gọi `db:5432`. |

`docker build` tạo image, `docker run` tạo và khởi động container, `docker exec` chạy thêm lệnh trong container đang hoạt động. Compose mô tả cả nhóm service, mạng và volume trong YAML.

## Thực hành · Container thay mới, dữ liệu còn không?

Dùng Docker có Compose v2 và Bash. Trong **thư mục trống riêng**, tạo `compose.yaml`. Tên dự án riêng giúp các lệnh bên dưới chỉ tác động đến bài này. Mật khẩu mẫu chỉ dùng cục bộ.

```yaml
name: review09shop
services:
  db:
    image: postgres:16
    environment:
      POSTGRES_USER: student
      POSTGRES_PASSWORD: lab_only
      POSTGRES_DB: shop
    ports:
      - "127.0.0.1:55432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -h 127.0.0.1 -U student -d shop"]
      interval: 3s
      timeout: 3s
      retries: 20
  client:
    image: postgres:16
    depends_on:
      db:
        condition: service_healthy
    environment:
      PGPASSWORD: lab_only
    command: ["psql", "-h", "db", "-U", "student", "-d", "shop", "-c", "SELECT 1"]
volumes:
  pgdata:
```

```bash
docker compose config --quiet
docker compose up -d --wait db
docker compose ps
docker compose run --rm client
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U student -d shop <<'SQL'
CREATE TABLE IF NOT EXISTS orders(id int PRIMARY KEY, amount int);
INSERT INTO orders VALUES (1,100),(2,80) ON CONFLICT DO NOTHING;
SELECT COUNT(*), SUM(amount) FROM orders;
SQL
docker compose down
docker compose up -d --wait db
docker compose exec -T db psql -U student -d shop -c 'SELECT COUNT(*),SUM(amount) FROM orders'
docker compose down
```

Client trả **1** rồi thoát thành công. Trước và sau khi dựng lại db, kết quả đều là **2 dòng, tổng 180**. `down` mặc định giữ named volume này. Lệnh `docker compose down -v` xóa cả volume của bài, chỉ dùng trong thư mục thử khi đã quyết định bỏ dữ liệu.

## Tự xử lý sự cố

- Máy host dùng `127.0.0.1:55432`. Container client dùng `db:5432`. localhost bên trong client trỏ lại chính client. Hãy thử thay host của client bằng localhost rồi đọc lỗi.
- Nếu cổng host bị chiếm, đổi 55432 thành 55433. Với Codespaces, host ở đây là máy Codespace. Cổng chuyển tiếp về Windows có thể khác, xem thẻ Ports.
- Service Up nhưng unhealthy? Dựng lại db, xem `docker compose logs --tail=50 db` và `docker inspect --format '{{json .State.Health}}' "$(docker compose ps -q db)"`. Đọc lệnh kiểm tra và đầu ra thực tế.
- Lỗi “undefined volume” thường do thiếu khai báo `pgdata` ở cấp gốc. Đổi biến mật khẩu sau khi volume đã khởi tạo không tự đổi mật khẩu trong DB.

**Tự kiểm tra.** Hãy giải thích vì sao client chạy một lần rồi thoát là bình thường, còn db thoát thì cần điều tra. Khi viết image Python, chép tệp dependencies và cài trước khi chép mã để tận dụng cache lúc chỉ sửa code.

[Docker Compose và mạng](https://docs.docker.com/compose/how-tos/networking/)

---

[← Linux / Bash](./08-Linux-Bash.md) · [Danh sách 20 bài](./) · [Apache Airflow →](./10-Apache-Airflow.md)
