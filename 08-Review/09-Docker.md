# 09 · Docker

**Ưu tiên 9.5/10** · Chạy cơ sở dữ liệu trong container, kiểm tra kết nối và chứng minh dữ liệu còn sau khi tạo lại container.

Mục tiêu là tự dựng môi trường cho một job Python, biết tệp nào nằm ở máy host, tệp nào ở container và tệp nào phải còn sau khi tạo lại dịch vụ. Dùng Bash và Docker Compose v2 trong Codespaces hoặc Linux. Kiểm tra `docker version` và `docker compose version` trước khi chạy.

Sau ví dụ đầu tiên, giữ tệp compose.yaml trong thư mục riêng. Chạy `docker compose up -d --wait db` để thực hành tiếp. Các lệnh có tên cố định chỉ dùng khi bạn chưa có container cùng tên. Mật khẩu mẫu dành cho lab cục bộ.

## Mục lục

- [Nền tảng và ví dụ có hướng dẫn](#nền-tảng-và-ví-dụ-có-hướng-dẫn)
- [Bài tập theo chủ đề](#bài-tập-theo-chủ-đề)
- [Dự án cuối bài](#dự-án-cuối-bài)

1. [Client, daemon và môi trường thực thi](#1-client-daemon-và-môi-trường-thực-thi)
2. [Image, tag, digest và kiến trúc](#2-image-tag-digest-và-kiến-trúc)
3. [Vòng đời và exit code](#3-vòng-đời-và-exit-code)
4. [Lớp ghi và dữ liệu tồn tại](#4-lớp-ghi-và-dữ-liệu-tồn-tại)
5. [Bind mount chỉ đọc và đầu ra](#5-bind-mount-chỉ-đọc-và-đầu-ra)
6. [Dockerfile và build context](#6-dockerfile-và-build-context)
7. [Cache build và tách dependencies](#7-cache-build-và-tách-dependencies)
8. [DNS dịch vụ và cổng](#8-dns-dịch-vụ-và-cổng)
9. [Biến khi render và biến khi chạy](#9-biến-khi-render-và-biến-khi-chạy)
10. [Healthcheck và thứ tự khởi động](#10-healthcheck-và-thứ-tự-khởi-động)
11. [Dung lượng, CPU và bộ nhớ](#11-dung-lượng-cpu-và-bộ-nhớ)
12. [Compose và quy trình triển khai thay đổi](#12-compose-và-quy-trình-triển-khai-thay-đổi)

## Nền tảng và ví dụ có hướng dẫn

### Nắm đúng các thành phần

| Thành phần | Vai trò | Ví dụ |
|---|---|---|
| Dockerfile | Công thức dựng image | FROM chọn nền, WORKDIR đặt thư mục, COPY chép tệp, RUN chạy lúc build, CMD đặt lệnh mặc định |
| Image | Mẫu có các lớp chỉ đọc | `postgres:16`. Ghim phiên bản để kiểm soát nâng cấp. |
| Container | Một lần chạy image với lớp ghi riêng | Khi xóa container, dữ liệu chỉ ở lớp ghi sẽ mất. |
| Named volume | Dữ liệu do Docker quản lý | Lưu thư mục dữ liệu PostgreSQL qua nhiều lần tạo lại. |
| Bind mount | Ánh xạ đường dẫn máy chạy Docker vào container | Gắn thư mục mã nguồn để sửa nhanh. Có thể dùng chế độ chỉ đọc `:ro`. |
| Network | Kết nối các service bằng tên | Trong cùng mạng Compose, ứng dụng gọi `db:5432`. |

`docker build` tạo image, `docker run` tạo và khởi động container, `docker exec` chạy thêm lệnh trong container đang hoạt động. Compose mô tả cả nhóm service, mạng và volume trong YAML.

### Thực hành · Container thay mới, dữ liệu còn không?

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

### Tự xử lý sự cố

- Máy host dùng `127.0.0.1:55432`. Container client dùng `db:5432`. localhost bên trong client trỏ lại chính client. Hãy thử thay host của client bằng localhost rồi đọc lỗi.
- Nếu cổng host bị chiếm, đổi 55432 thành 55433. Với Codespaces, host ở đây là máy Codespace. Cổng chuyển tiếp về Windows có thể khác, xem thẻ Ports.
- Service Up nhưng unhealthy? Dựng lại db, xem `docker compose logs --tail=50 db` và `docker inspect --format '{{json .State.Health}}' "$(docker compose ps -q db)"`. Đọc lệnh kiểm tra và đầu ra thực tế.
- Lỗi “undefined volume” thường do thiếu khai báo `pgdata` ở cấp gốc. Đổi biến mật khẩu sau khi volume đã khởi tạo không tự đổi mật khẩu trong DB.

**Tự kiểm tra.** Hãy giải thích vì sao client chạy một lần rồi thoát là bình thường, còn db thoát thì cần điều tra. Khi viết image Python, chép tệp dependencies và cài trước khi chép mã để tận dụng cache lúc chỉ sửa code.

[Docker Compose và mạng](https://docs.docker.com/compose/how-tos/networking/)

## Bài tập theo chủ đề

### 1. Client, daemon và môi trường thực thi

Docker CLI gửi yêu cầu tới daemon của context đang chọn. Image và container thuộc daemon. Khi VS Code nối Codespaces, terminal từ xa có thể điều khiển Docker của Codespace. Lệnh trong PowerShell cục bộ có thể đang nói chuyện với daemon khác.

**Bài 1 · Đơn giản**

Kiểm tra context, phiên bản client và server, sau đó liệt kê container của dự án hiện hành.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
docker context show
docker version
docker compose ls
docker compose ps -a
```

Có thông tin Client mà thiếu Server thường là vấn đề daemon, quyền hoặc context. Nếu thấy dự án khác, kiểm tra thư mục hiện hành và tên project trước khi sửa compose.

</details>

### 2. Image, tag, digest và kiến trúc

Tên image gồm registry, repository và tag hoặc digest. Tag có thể trỏ đến bản build khác theo thời gian. Digest xác định nội dung. Image đa kiến trúc có thể chứa nhiều biến thể cho các CPU khác nhau.

**Bài 2 · Đơn giản**

Tải Python, kiểm tra phiên bản trình thông dịch và kiến trúc nền.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
docker pull python:3.11-slim
docker image inspect python:3.11-slim --format '{{.Os}} {{.Architecture}} {{.RepoDigests}}'
docker run --rm python:3.11-slim python --version
```

Phiên bản thuộc nhánh 3.11. Ghi lại digest nếu cần tái lập chính xác. Nếu gặp exec format error, kiểm tra kiến trúc image và cách tạo tệp thực thi.

</details>

### 3. Vòng đời và exit code

Container chạy trong thời gian tiến trình chính còn tồn tại. Job batch hoàn tất với mã 0 là bình thường. Dịch vụ lẽ ra chạy liên tục mà exited thì xem exit code và logs. run tạo container, start dùng lại container đã dừng, exec cần container đang chạy.

**Bài 3 · Đơn giản**

Tạo job in một dòng rồi dừng có chủ đích với mã 4. Đọc lại log trước khi dọn.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
docker run --name review09-exit python:3.11-slim python -c 'print("bad batch"); raise SystemExit(4)' || echo "exit=$?"
docker inspect --format '{{.State.Status}} {{.State.ExitCode}}' review09-exit
docker logs review09-exit
docker rm review09-exit
```

Thấy exited 4 và bad batch. Nếu dùng --rm, container bị dọn ngay sau chạy, logs theo tên container sẽ không còn để kiểm tra.

</details>

### 4. Lớp ghi và dữ liệu tồn tại

Hai container từ cùng image có lớp ghi riêng. Tệp tạo trong một container không tự xuất hiện ở container khác. Khởi động lại cùng container khác với tạo container mới.

**Bài 4 · Đơn giản**

Ghi một tệp trong container tạm, sau đó dùng container mới cùng image để kiểm tra.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
docker run --rm python:3.11-slim sh -c 'echo 180 >/tmp/revenue; cat /tmp/revenue'
docker run --rm python:3.11-slim sh -c 'test ! -e /tmp/revenue && echo absent'
```

Lần đầu 180, lần sau absent. Muốn truyền đầu ra giữa các lần chạy, dùng mount hoặc kho lưu trữ bên ngoài.

</details>

### 5. Bind mount chỉ đọc và đầu ra

Bind mount ánh xạ đường dẫn trên máy daemon. Gắn vào thư mục có sẵn trong image sẽ che nội dung phía dưới tại điểm gắn. Cờ ro hạn chế container ghi nhầm nguồn. Trên Linux nên chú ý UID và GID khi tạo tệp cho host.

**Bài 5 · Đơn giản**

Gắn thư mục input chỉ đọc, output có quyền ghi. Ghi số dòng dữ liệu và xem từ host.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
mkdir -p lab09/in lab09/out
printf 'amount\n100\n80\n' > lab09/in/orders.csv
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD/lab09/in:/in:ro" -v "$PWD/lab09/out:/out" python:3.11-slim sh -c 'tail -n +2 /in/orders.csv | wc -l > /out/count'
cat lab09/out/count
```

Tệp count ghi 2. Nếu Permission denied, kiểm tra quyền thư mục output, UID bên trong container và chế độ gắn, không mở toàn bộ quyền một cách mặc định.

</details>

### 6. Dockerfile và build context

FROM đặt nền, WORKDIR định vị, COPY chỉ lấy tệp từ build context, RUN chạy khi build. ENTRYPOINT chọn chương trình thực thi, CMD cung cấp lệnh hoặc đối số mặc định. Dùng dạng mảng để truyền đối số rõ ràng.

**Bài 6 · Trung bình**

Tạo image tính tổng tiền từ CSV. Context là lab09 và chỉ đóng gói chương trình.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
cat > lab09/main.py <<'PY'
import csv, sys
with open(sys.argv[1], newline="", encoding="utf-8") as f:
    print(sum(int(r["amount"]) for r in csv.DictReader(f)))
PY
cat > lab09/Dockerfile <<'DOCKER'
FROM python:3.11-slim
WORKDIR /job
COPY main.py .
ENTRYPOINT ["python","main.py"]
CMD ["/in/orders.csv"]
DOCKER
printf 'in/\nout/\n.env\n.venv/\n' > lab09/.dockerignore
docker build -t review09-job:v1 lab09
docker run --rm -v "$PWD/lab09/in:/in:ro" review09-job:v1
```

Kết quả 180. Sửa mã trong main.py cần build lại vì tệp được COPY. Sửa dữ liệu trong thư mục in có tác dụng ngay lần chạy mới vì được mount.

</details>

### 7. Cache build và tách dependencies

Thay đổi một lớp có thể làm các bước sau phải chạy lại. Với dự án dùng pip, thường COPY requirements.txt rồi RUN pip install trước khi COPY mã hay sửa. Gói chỉ cần lúc build có thể tách sang stage khác.

**Bài 7 · Trung bình**

Đổi dữ liệu đầu vào thành 120 và 80 rồi build lại cùng image. Tìm bước được dùng lại, thử ghi đè đối số CMD.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
printf 'amount\n120\n80\n' > lab09/in/new.csv
docker build --progress=plain -t review09-job:v1 lab09
docker run --rm -v "$PWD/lab09/in:/in:ro" review09-job:v1 /in/new.csv
```

Kết quả 200. Vì in nằm trong .dockerignore và không được COPY, thay CSV không cần dựng image. Đối số sau tên image thay CMD nhưng vẫn giữ ENTRYPOINT.

</details>

### 8. DNS dịch vụ và cổng

Mạng mặc định Compose cho phép tra cứu service theo tên. Port mapping có dạng địa chỉ host, cổng host, cổng container. Container cùng mạng không cần đi qua cổng đã publish. EXPOSE chỉ mô tả cổng dự kiến.

**Bài 8 · Trung bình**

Tìm cổng db đã chuyển ra host và xác minh kết nối bằng một client cùng mạng.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
docker compose port db 5432
docker compose run --rm client psql -h db -U student -d shop -c 'SELECT current_database(),inet_server_port();'
```

Host 127.0.0.1:55432 và máy chủ bên trong dùng 5432. Nếu 8080 bị ứng dụng Windows giữ, thay cổng chuyển tiếp trong VS Code hoặc dùng cổng khác ở host tương ứng. Không đổi nhầm port nội bộ.

</details>

### 9. Biến khi render và biến khi chạy

Compose thay thế biểu thức trong YAML từ shell hoặc tệp cấu hình. Container nhận biến từ environment hoặc env_file. Một biến hiện diện khi render chưa chắc được chuyển vào container. Dùng dấu dollar kép để trì hoãn nội suy trong command Compose khi cần.

**Bài 9 · Trung bình**

Đọc tên database đã truyền vào db và kiểm tra danh sách service. Không in tất cả biến môi trường.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
docker compose config --services
docker compose exec -T db sh -c 'printf "%s\n" "$POSTGRES_DB"'
docker compose exec -T db psql -U student -d shop -c 'SELECT current_user;'
```

Có db, client, tên shop và user student. Thay đổi environment của container đang tồn tại thường cần tạo lại service. Biến khởi tạo PostgreSQL chỉ áp dụng khi thư mục dữ liệu trống.

</details>

### 10. Healthcheck và thứ tự khởi động

Trạng thái running chỉ cho biết tiến trình chính còn sống. Healthcheck thực thi trong container và lưu kết quả theo interval, timeout, retries, start_period. depends_on với service_healthy kiểm tra lúc khởi động, ứng dụng vẫn cần phục hồi nếu DB ngắt sau đó.

**Bài 10 · Trung bình**

Đọc lệnh kiểm tra và ba dòng log gần nhất. Nếu psql đăng nhập được nhưng unhealthy, bắt đầu ở đâu?

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
cid=$(docker compose ps -q db)
docker inspect --format '{{json .Config.Healthcheck}}' "$cid"
docker inspect --format '{{json .State.Health}}' "$cid"
docker compose logs --tail 3 db
```

Đọc ExitCode và Output, thử lại đúng câu healthcheck bên trong service. Tìm hostname sai, CLI thiếu, user sai hoặc thời gian chờ quá ngắn. Healthcheck không tự khởi động lại mọi container unhealthy.

</details>

### 11. Dung lượng, CPU và bộ nhớ

Image, layer, cache build và volume tiêu thụ ổ đĩa theo vòng đời khác nhau. OOMKilled cho biết tiến trình bị dừng do thiếu bộ nhớ theo trạng thái Docker. Mã 137 một mình chưa đủ kết luận OOM.

**Bài 11 · Trung bình**

Xem số liệu mà không xóa cache hay volume.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
docker stats --no-stream "$(docker compose ps -q db)"
docker system df
docker inspect --format '{{.State.OOMKilled}} {{json .Mounts}}' "$(docker compose ps -q db)"
```

Kiểm tra volume thật gắn đúng đường dẫn và so sánh RAM với hạn mức Codespace. Nếu phát hiện nhiều volume, xác định dự án sở hữu trước khi dọn. Tránh dọn toàn cục trên máy dùng chung.

</details>

### 12. Compose và quy trình triển khai thay đổi

restart dừng và khởi động lại cùng container. up có thể tạo lại khi cấu hình hoặc image thay đổi. build dựng image. down gỡ container và mạng theo dự án. Sử dụng tên project ổn định nếu cần gắn đúng volume.

**Bài 12 · Trung bình**

Ghi lại ID container, tạo lại riêng db rồi xác minh dữ liệu PostgreSQL của lab đầu vẫn còn.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
docker compose ps -q db
docker compose up -d --wait --force-recreate db
docker compose ps -q db
docker compose exec -T db psql -U student -d shop -c 'SELECT COUNT(*), SUM(amount) FROM orders;'
docker compose down
```

Hai ID khác nhau, dữ liệu vẫn có 2 đơn tổng 180 khi làm đầy đủ phần đầu. Nếu bảng biến mất, kiểm tra tên project, volume và database kết nối.

</details>

## Dự án cuối bài

### Đóng gói job thành dịch vụ chạy một lần

Dùng lại thư mục lab09 của bài 6. Yêu cầu image chỉ chứa code, cho phép thay tệp đầu vào, trả mã khác 0 nếu không có tệp và giữ nguồn chỉ đọc. Tạo file `lab09/compose.yaml`.

```yaml
name: review09batch
services:
  sum:
    build: .
    image: review09-job:v1
    read_only: true
    environment:
      PYTHONDONTWRITEBYTECODE: "1"
    volumes:
      - ./in:/in:ro
```

```bash
docker compose -f lab09/compose.yaml config --quiet
docker compose -f lab09/compose.yaml build
docker compose -f lab09/compose.yaml run --rm sum
docker compose -f lab09/compose.yaml run --rm sum /in/new.csv
docker compose -f lab09/compose.yaml run --rm sum /in/missing.csv || echo "Mã thoát $?"
docker compose -f lab09/compose.yaml down
```

<details>
<summary>Đối chiếu ba lần chạy</summary>

| Đầu vào | Kết quả | Nguyên nhân |
|---|---|---|
| Mặc định | 180 | CMD chọn orders.csv |
| Đường dẫn new.csv | 200 | Ghi đè đối số của ENTRYPOINT |
| Đường dẫn missing.csv | FileNotFoundError, mã khác 0 | Tệp không có trong mount |

Nếu build báo COPY không tìm thấy main.py, xác minh context và .dockerignore. Nếu chương trình không mở được CSV, xác minh đường dẫn trong container. Nếu không khởi động được container, xem daemon, image và cấu hình trước.

</details>

**Tự làm thêm.** Đổi main.py để kết thúc với thông báo riêng khi thiếu cột amount. Build lại, thử một tệp sai tiêu đề và xác minh lỗi được chuyển về terminal. Không cần khởi động DB để chạy dịch vụ sum.

[↑ Mục lục](#mục-lục)

---

[← Linux / Bash](./08-Linux-Bash.md) · [Danh sách 20 bài](./) · [Apache Airflow →](./10-Apache-Airflow.md)
