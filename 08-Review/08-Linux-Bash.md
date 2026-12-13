# 08 · Linux / Bash

**Ưu tiên 9.5/10** · Đọc log, nối lệnh và viết một bước kiểm tra đầu vào có mã thoát rõ ràng.

## Các thao tác một Data Engineer thường dùng

Dùng terminal Bash trên Linux, Codespaces hoặc WSL. Nếu chạy Windows, mở Bash để cú pháp biến, pipe và quyền thực thi giống ví dụ.

| Mục tiêu | Lệnh và cách đọc |
|---|---|
| Xác định vị trí | `pwd` in thư mục hiện tại, `ls -lah` xem tệp ẩn và kích thước, `cd ..` lên một cấp. Đường dẫn bắt đầu bằng / là tuyệt đối. |
| Xem mẫu và theo dõi | `head -n 3 file`, `tail -n 5 file`, `tail -f job.log`. Dùng Ctrl+C để dừng theo dõi. |
| Tìm kiếm | `find . -name '*.csv'` tìm tệp, `grep -n 'ERROR' job.log` tìm dòng và số dòng. |
| Đếm và nhóm | `wc -l` đếm ký tự xuống dòng. `sort \| uniq -c` đưa giá trị giống nhau về cạnh nhau rồi đếm. |
| Tài nguyên | `df -h .` xem dung lượng ổ còn trống, `du -sh .` xem dung lượng thư mục, `ps -ef` xem tiến trình. |
| Quyền | r đọc, w ghi, x chạy hoặc đi qua thư mục. `chmod u+x check.sh` thêm quyền chạy cho chủ sở hữu. |

Dòng vào chuẩn là stdin. `|` chuyển stdout sang stdin lệnh sau. `>` ghi đè, `>>` nối thêm, `2>` tách stderr. Bash dùng mã 0 cho thành công. Đọc `$?` ngay sau lệnh cần kiểm tra. Luôn trích dẫn biến đường dẫn như `"$file"`.

## Thực hành · Tạo bước kiểm tra trước khi nạp

Dán cả khối. Dữ liệu minh họa là ba trường đơn giản, không chứa dấu phẩy trong trường hay xuống dòng giữa một bản ghi.

```bash
work=$(mktemp -d)
cd "$work" || exit 1
printf 'id,status,amount\n1,paid,100\n2,cancelled,40\n3,paid,80\n' > orders.csv
printf 'INFO start\nERROR missing_file\nINFO retry\nERROR missing_file\n' > job.log
grep 'ERROR' job.log | sort | uniq -c
cat > check.sh <<'BASH'
#!/usr/bin/env bash
set -euo pipefail
file=${1:-}
if [[ ! -s "$file" ]]; then
  echo "Thiếu tệp hoặc tệp rỗng" >&2
  exit 2
fi
awk -F, '
  NR==1 { if ($0!="id,status,amount") bad=1; next }
  NF!=3 || $3 !~ /^[0-9]+$/ { bad=1; next }
  $2=="paid" { n++; sum+=$3 }
  END {
    if (bad || NR<2) { print "Sai cấu trúc hoặc số tiền" > "/dev/stderr"; exit 3 }
    print n+0, sum+0
  }
' "$file"
BASH
chmod u+x check.sh
./check.sh orders.csv > result.txt 2> errors.log
cat result.txt
./check.sh missing.csv 2>> errors.log || echo "Mã lỗi $?"
printf '4,paid,abc\n' >> orders.csv
./check.sh orders.csv 2>> errors.log || echo "Mã lỗi $?"
cat errors.log
```

Bạn phải thấy lỗi missing_file xuất hiện **2** lần, kết quả tốt là **2 180**, sau đó mã **2** và **3**. `result.txt` vẫn chứa kết quả tốt vì hai lần sau chỉ chuyển hướng stderr.

## Hiểu vì sao script dừng

- `set -u` phát hiện biến chưa gán. `${1:-}` cho giá trị trống nếu thiếu đối số. `set -e` dừng với nhiều trường hợp lệnh thất bại, ngoại trừ một số ngữ cảnh như kiểm tra if hoặc vế trái của `||`.
- `pipefail` làm cả pipeline báo lỗi nếu một mắt xích thất bại. Ví dụ grep trả 1 khi không tìm thấy. Nếu việc không có ERROR là bình thường, cần xử lý riêng trường hợp này.
- Thử thêm cột mới ở tiêu đề. Script phải trả 3. Nếu tệp từ Windows có CRLF, kiểm tra bằng `cat -A orders.csv`. Với CSV có trường trích dẫn phức tạp, dùng thư viện csv.
- Khi job tự động thất bại nhưng chạy tay được, kiểm tra `pwd`, `whoami`, `command -v python3` và quyền đọc tệp. Tránh in toàn bộ biến môi trường vào log.

[Hướng dẫn Bash](https://www.gnu.org/software/bash/manual/bash.html)

---

[← Git / GitHub](./07-Git-GitHub.md) · [Danh sách 20 bài](./) · [Docker →](./09-Docker.md)
