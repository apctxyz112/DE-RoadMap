# 08 · Linux / Bash

**Ưu tiên 9.5/10** · Đọc log, nối lệnh và viết một bước kiểm tra đầu vào có mã thoát rõ ràng.

Job chạy được khi gõ tay nhưng lại lỗi lúc chạy theo lịch. Những khác biệt thường nằm ở thư mục hiện hành, người chạy, biến môi trường, quyền truy cập hoặc mã thoát bị bỏ qua. Hãy học Bash như công cụ quan sát và điều khiển pipeline.

Dùng Bash trên Linux hoặc Codespaces với GNU coreutils, awk, grep và Python 3. Sau khối thực hành đầu tiên, mở **một terminal Bash mới**, chạy bài 1 rồi tiếp tục theo thứ tự trong cùng terminal. Mọi tệp sẽ nằm trong thư mục tạm riêng.

## Mục lục

- [Nền tảng và ví dụ có hướng dẫn](#nền-tảng-và-ví-dụ-có-hướng-dẫn)
- [Bài tập theo chủ đề](#bài-tập-theo-chủ-đề)
- [Dự án cuối bài](#dự-án-cuối-bài)

1. [Đường dẫn tuyệt đối và vị trí chạy](#1-đường-dẫn-tuyệt-đối-và-vị-trí-chạy)
2. [Trích dẫn, biến và glob](#2-trích-dẫn-biến-và-glob)
3. [Quyền và tài khoản thực thi](#3-quyền-và-tài-khoản-thực-thi)
4. [Luồng chuẩn và thứ tự chuyển hướng](#4-luồng-chuẩn-và-thứ-tự-chuyển-hướng)
5. [Lọc log và nhóm nguyên nhân](#5-lọc-log-và-nhóm-nguyên-nhân)
6. [Mã thoát của pipeline](#6-mã-thoát-của-pipeline)
7. [Ghép nhiều tệp có tiêu đề](#7-ghép-nhiều-tệp-có-tiêu-đề)
8. [Biến môi trường và shell con](#8-biến-môi-trường-và-shell-con)
9. [Tiến trình nền và chờ kết quả](#9-tiến-trình-nền-và-chờ-kết-quả)
10. [Nén và kiểm tra tính toàn vẹn](#10-nén-và-kiểm-tra-tính-toàn-vẹn)
11. [Dung lượng, inode và tệp lớn](#11-dung-lượng-inode-và-tệp-lớn)
12. [Lịch chạy và khóa chống chạy chồng](#12-lịch-chạy-và-khóa-chống-chạy-chồng)

## Nền tảng và ví dụ có hướng dẫn

### Các thao tác một Data Engineer thường dùng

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

### Thực hành · Tạo bước kiểm tra trước khi nạp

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

### Hiểu vì sao script dừng

- `set -u` phát hiện biến chưa gán. `${1:-}` cho giá trị trống nếu thiếu đối số. `set -e` dừng với nhiều trường hợp lệnh thất bại, ngoại trừ một số ngữ cảnh như kiểm tra if hoặc vế trái của `||`.
- `pipefail` làm cả pipeline báo lỗi nếu một mắt xích thất bại. Ví dụ grep trả 1 khi không tìm thấy. Nếu việc không có ERROR là bình thường, cần xử lý riêng trường hợp này.
- Thử thêm cột mới ở tiêu đề. Script phải trả 3. Nếu tệp từ Windows có CRLF, kiểm tra bằng `cat -A orders.csv`. Với CSV có trường trích dẫn phức tạp, dùng thư viện csv.
- Khi job tự động thất bại nhưng chạy tay được, kiểm tra `pwd`, `whoami`, `command -v python3` và quyền đọc tệp. Tránh in toàn bộ biến môi trường vào log.

[Hướng dẫn Bash](https://www.gnu.org/software/bash/manual/bash.html)

## Bài tập theo chủ đề

### 1. Đường dẫn tuyệt đối và vị trí chạy

Một đường dẫn tương đối được giải theo thư mục làm việc. Dấu chấm là thư mục hiện tại, hai chấm là thư mục cha, HOME trỏ thư mục cá nhân. Script theo lịch có thể khởi động ở thư mục khác.

**Bài 1 · Đơn giản**

Tạo thư mục làm việc và một tệp có khoảng trắng trong tên. Đọc bằng đường dẫn tuyệt đối từ một thư mục khác.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
root=$(mktemp -d)
cd "$root" || exit 1
mkdir -p incoming out logs
printf 'id,amount\n1,100\n2,80\n' > "incoming/day one.csv"
file="$root/incoming/day one.csv"
( cd out && head -n 2 "$file" )
pwd
```

Thấy tiêu đề và 1,100. Cặp ngoặc tròn chạy trong subshell, lệnh cd bên trong không làm mất vị trí thư mục gốc ở shell cha.

</details>

### 2. Trích dẫn, biến và glob

Dấu nháy đơn giữ nguyên văn, nháy kép mở rộng biến nhưng giữ ranh giới đối số. Glob nên đặt ngoài nháy quanh phần ký tự đại diện. Tránh lấy danh sách tệp bằng cách tách kết quả ls theo khoảng trắng.

**Bài 2 · Đơn giản**

Đếm số tệp CSV khi có tên chứa khoảng trắng và hiển thị từng tên an toàn.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
printf 'id,amount\n3,50\n' > incoming/two.csv
files=("$root"/incoming/*.csv)
printf '%s\n' "${#files[@]}"
printf '<%s>\n' "${files[@]}"
```

Có hai phần tử. Khi glob không khớp, Bash mặc định có thể giữ nguyên mẫu. Dùng shopt -s nullglob trong script nếu cần mảng rỗng.

</details>

### 3. Quyền và tài khoản thực thi

Mỗi tệp có owner, group và other. Bit x trên thư mục cho phép đi qua, r cho liệt kê. Xóa tệp phụ thuộc quyền thư mục cha. umask loại bớt quyền khi tạo mới.

**Bài 3 · Đơn giản**

Tạo tệp kết quả chỉ chủ sở hữu đọc ghi, nhóm được đọc. Kiểm tra chế độ và user hiện tại.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
(umask 027; printf 'ok\n' > out/private.txt)
chmod 640 out/private.txt
stat -c '%a %n' out/private.txt
id -un
```

640 tương ứng rw-, r-- và ---. Nếu job vẫn bị từ chối, kiểm tra quyền đi qua từng thư mục cha và tài khoản chạy. Không mở toàn bộ quyền chỉ để hết lỗi.

</details>

### 4. Luồng chuẩn và thứ tự chuyển hướng

File descriptor 0, 1, 2 thường là stdin, stdout, stderr. Toán tử 2>&1 làm stderr trỏ sang đích stdout ở thời điểm đó. Thứ tự chuyển hướng vì vậy có ý nghĩa.

**Bài 4 · Đơn giản**

Ghi số liệu và cảnh báo ra hai tệp riêng, sau đó thu cả hai vào một log.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
review_emit() { echo 'rows=2'; echo 'retry=1' >&2; }
review_emit > out/stats 2> logs/warn
review_emit > logs/combined 2>&1
wc -l out/stats logs/warn logs/combined
```

Số dòng lần lượt 1, 1, 2. Nếu dùng 2>&1 trước khi đổi stdout sang tệp, stderr vẫn đi tới đích cũ.

</details>

### 5. Lọc log và nhóm nguyên nhân

grep chọn dòng theo mẫu. cut tách theo ký tự đơn. awk hỗ trợ điều kiện và trạng thái tích lũy. uniq cần các giá trị giống nhau liền nhau nên thường kết hợp sort.

**Bài 5 · Đơn giản**

Từ log có nhiều mức độ, đếm số lỗi theo nguyên nhân, sắp từ lớn xuống.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
printf 'INFO start\nERROR timeout\nERROR schema\nERROR timeout\n' > logs/job.log
awk '$1=="ERROR" {print $2}' logs/job.log | sort | uniq -c | sort -nr
```

Hai timeout, một schema. Có thể thử lại timeout trong giới hạn. Với schema sai, lặp lại cùng input thường chỉ lãng phí thời gian.

</details>

### 6. Mã thoát của pipeline

Mặc định trạng thái pipeline thường theo lệnh cuối. Khi bật pipefail, lỗi bên trái có thể khiến cả chuỗi thất bại. PIPESTATUS giữ trạng thái từng lệnh của pipeline vừa chạy. Các lệnh tiếp theo sẽ ghi đè biến này.

**Bài 6 · Trung bình**

Tìm mẫu không có trong log và xem mã của grep cùng wc.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
( set -o pipefail
  if grep 'FATAL' logs/job.log | wc -l; then
    echo found
  else
    echo "mã từng lệnh: ${PIPESTATUS[*]}"
  fi
)
```

Số dòng là 0, mã grep là 1, mã wc là 0. Với grep, không có kết quả là 1, lỗi đọc tệp thường là 2. Không gộp hai tình huống bằng cách bỏ qua mọi lỗi.

</details>

### 7. Ghép nhiều tệp có tiêu đề

Trong awk, NR đếm dòng toàn bộ luồng, FNR đặt lại theo từng tệp. So sánh hai biến giúp bỏ tiêu đề lặp. Ví dụ chỉ áp dụng cho dữ liệu một dòng mỗi bản ghi, không có dấu phẩy bên trong trường.

**Bài 7 · Trung bình**

Ghép hai tệp, giữ một tiêu đề, tính tổng cột tiền.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
awk 'FNR==1 && NR!=1 {next} {print}' incoming/*.csv > out/all.csv
awk -F, 'NR>1 {n++; total+=$2} END {print n,total}' out/all.csv
```

3 dòng dữ liệu, tổng 230. Kiểm tra tên và thứ tự cột trước khi ghép. Đặt đầu ra ở thư mục khác để lần sau không đọc lại chính kết quả cũ.

</details>

### 8. Biến môi trường và shell con

Biến shell chỉ có trong shell hiện tại trừ khi export hoặc gán cho một lệnh. PATH quyết định chương trình nào được gọi. Cron và container có thể không đọc cùng file cấu hình với terminal tương tác.

**Bài 8 · Trung bình**

Truyền ngày chạy cho một tiến trình Python duy nhất, kiểm tra biến còn trong shell cha hay không.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
unset REVIEW_RUN_DAY
REVIEW_RUN_DAY=2026-01-02 python3 -c 'import os; print(os.environ["REVIEW_RUN_DAY"])'
echo "${REVIEW_RUN_DAY:-chua_dat}"
command -v python3
```

Python thấy ngày 02, shell cha in chua_dat. Với job theo lịch nên dùng đường dẫn interpreter của venv và biến cấu hình rõ ràng.

</details>

### 9. Tiến trình nền và chờ kết quả

Dấu & khởi chạy nền. Biến $! chứa PID của tiến trình nền gần nhất. wait nhận mã cuối. Nếu chỉ kiểm tra lệnh khởi chạy, có thể báo thành công khi việc thật còn chưa xong.

**Bài 9 · Trung bình**

Chạy một tác vụ nền trả mã 7, thu mã mà không hủy cả phiên shell.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
( sleep 0.1; exit 7 ) &
pid=$!
if wait "$pid"; then echo ok; else echo "job failed: $?"; fi
```

Kết quả job failed: 7. Nếu có nhiều tiến trình, lưu từng PID, chờ đủ và tổng hợp lỗi. Tránh chạy song song không giới hạn trên Codespaces ít tài nguyên.

</details>

### 10. Nén và kiểm tra tính toàn vẹn

gzip giảm kích thước dữ liệu dạng văn bản. gzip -t kiểm tra luồng nén. Checksum giúp kiểm tra nội dung có thay đổi giữa hai thời điểm. Không thể dùng checksum để kết luận quy tắc nghiệp vụ đúng.

**Bài 10 · Trung bình**

Nén dữ liệu, xác minh và tính tiền trực tiếp từ luồng giải nén.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
gzip -c out/all.csv > out/all.csv.gz
gzip -t out/all.csv.gz
sha256sum out/all.csv.gz > out/checksums
sha256sum -c out/checksums
gzip -dc out/all.csv.gz | awk -F, 'NR>1{s+=$2}END{print s}'
```

Kiểm tra báo OK và tổng 230. Nén lại cùng dữ liệu có thể sinh tệp nhị phân khác do metadata. Chọn kiểm tra bản nén hay nội dung giải nén theo mục đích.

</details>

### 11. Dung lượng, inode và tệp lớn

df mô tả filesystem, du đo đường dẫn đang nhìn thấy. Nhiều tệp rất nhỏ có thể hết inode trước khi hết byte. Tệp đã bỏ tên nhưng còn được process mở vẫn có thể chiếm dung lượng.

**Bài 11 · Trung bình**

Kiểm tra dung lượng, inode và ba tệp lớn nhất trong lab, không xóa dữ liệu.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
df -h .
df -i .
du -sh incoming out logs
find . -type f -printf '%s %p\n' | sort -nr | head -n 3
```

Kết quả phụ thuộc máy. Đọc cột Available, IFree và so với kích thước thực tế. Nếu có rất nhiều tệp nhỏ, xem cách phân vùng và chính sách lưu log.

</details>

### 12. Lịch chạy và khóa chống chạy chồng

Cron năm trường lần lượt là phút, giờ, ngày trong tháng, tháng, thứ. Múi giờ tùy scheduler. Một job chạy 90 phút theo lịch mỗi giờ có thể chồng lấn. flock trên filesystem hỗ trợ khóa giúp chỉ một tiến trình vào vùng ghi.

**Bài 12 · Trung bình**

Nếu scheduler theo UTC, 8 giờ sáng Việt Nam tương ứng lịch nào? Thử giữ khóa và yêu cầu cùng khóa từ một tiến trình khác.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
(
  exec 9>out/job.lock
  flock -n 9
  if flock -n out/job.lock echo running; then echo acquired; else echo busy; fi
)
```

Kết quả busy trên Linux có util-linux. Lịch tương ứng 0 1 * * *. Khóa tự giải phóng khi file descriptor đóng. Với nhiều host cần cơ chế khóa chung phù hợp, tệp cục bộ không đủ.

</details>

## Dự án cuối bài

### Tạo job tổng hợp có kiểm tra và công bố an toàn

Yêu cầu nhận đường dẫn CSV và đích. Dòng số tiền sai phải làm job thất bại, log đi stderr và bản tốt trước đó còn nguyên. CSV mẫu có đúng hai cột đơn giản. Lưu script thành `publish.sh` bằng khối sau.

```bash
cat > publish.sh <<'SCRIPT'
#!/usr/bin/env bash
set -euo pipefail
src=${1:?Thieu tep nguon}
dest=${2:?Thieu tep dich}
[[ -r "$src" ]] || { echo "Khong doc duoc nguon" >&2; exit 2; }
tmp=$(mktemp "${dest}.XXXXXX")
trap 'rm -f -- "$tmp"' EXIT
awk -F, '
  NR==1 { if ($0!="id,amount") bad=1; next }
  NF!=2 || $1!~/^[0-9]+$/ || $2!~/^[0-9]+$/ || seen[$1]++ {bad=1; next}
  {n++; total+=$2}
  END {
    if (bad || !n) {print "Du lieu khong hop le" > "/dev/stderr"; exit 3}
    print "rows,total"
    print n "," total
  }
' "$src" > "$tmp"
mv -- "$tmp" "$dest"
SCRIPT
mkdir -p out
printf 'id,amount\n1,100\n2,80\n' > demo.csv
bash publish.sh demo.csv out/result.csv
cat out/result.csv
printf '3,abc\n' >> demo.csv
bash publish.sh demo.csv out/result.csv || echo "exit=$?"
cat out/result.csv
```

<details>
<summary>Kết quả và cách tự kiểm tra</summary>

Bản đầu có tiêu đề rows,total và dòng 2,180. Lần hai trả 3. Đích vẫn là 2,180. Tệp tạm cùng thư mục đích nên thao tác đổi tên diễn ra trong cùng filesystem. trap dọn tệp tạm khi script thoát bình thường hoặc do lỗi được xử lý.

Thử thêm một dòng trùng id thay cho abc. Mảng seen trong awk đếm số lần gặp khóa, lần thứ hai làm cờ bad bật. Bộ nhớ sẽ tăng theo số mã khác nhau. Với tệp lớn, cân nhắc sort ngoài bộ nhớ hoặc staging có ràng buộc khóa.

</details>

**Tự đánh giá.** Giải thích vì sao chuyển hướng thẳng vào result.csv có thể làm mất bản tốt trước cả khi awk chạy. Chỉ ra hai giả định về cấu trúc CSV cần thay nếu trường được phép chứa dấu phẩy.

[↑ Mục lục](#mục-lục)

---

[← Git / GitHub](./07-Git-GitHub.md) · [Danh sách 20 bài](./) · [Docker →](./09-Docker.md)
