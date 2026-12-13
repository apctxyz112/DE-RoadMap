# 07 · Git / GitHub

**Ưu tiên 10/10** · Tách thay đổi trên nhánh, kiểm tra phần sắp commit và hoàn tác an toàn.

Một thay đổi nhỏ ở bộ lọc paid có thể sửa báo cáo hôm nay nhưng làm lệch số liệu lịch sử. Git giúp bạn xác định chính xác dòng nào đổi, lý do, ai đã xem và cách trở về phiên bản tốt.

Dùng terminal Bash. Các bài thực hành tiếp nối **repo tạm shop** của ví dụ đầu. Sau khi chạy khối tạo repo, ở lại thư mục shop, chạy `git push origin main` rồi bắt đầu bài 1. Hoãn phần tự thử revert ban đầu đến khi xong các bài dưới. Mọi lệnh chỉ dành cho repo tạm.

## Mục lục

- [Nền tảng và ví dụ có hướng dẫn](#nền-tảng-và-ví-dụ-có-hướng-dẫn)
- [Bài tập theo chủ đề](#bài-tập-theo-chủ-đề)
- [Dự án cuối bài](#dự-án-cuối-bài)

1. [Đường đi từ tệp tới commit](#1-đường-đi-từ-tệp-tới-commit)
2. [Bỏ stage và khôi phục tệp](#2-bỏ-stage-và-khôi-phục-tệp)
3. [Lịch sử và nguồn gốc một dòng](#3-lịch-sử-và-nguồn-gốc-một-dòng)
4. [Ignore và tệp đã theo dõi](#4-ignore-và-tệp-đã-theo-dõi)
5. [Nhánh và fast forward](#5-nhánh-và-fast-forward)
6. [Remote, fetch và xác định nhánh đi trước](#6-remote-fetch-và-xác-định-nhánh-đi-trước)
7. [Stash khi phải chuyển công việc](#7-stash-khi-phải-chuyển-công-việc)
8. [Xung đột khi hợp nhất](#8-xung-đột-khi-hợp-nhất)
9. [Rebase trên nhánh cá nhân](#9-rebase-trên-nhánh-cá-nhân)
10. [Chuyển một bản sửa bằng cherry pick](#10-chuyển-một-bản-sửa-bằng-cherry-pick)
11. [Revert và điều tra sự cố](#11-revert-và-điều-tra-sự-cố)
12. [Review PR và phát hành](#12-review-pr-và-phát-hành)

## Nền tảng và ví dụ có hướng dẫn

### Hiểu dữ liệu đang ở đâu

Git lưu lịch sử cục bộ. GitHub lưu repository từ xa và hỗ trợ review, issue, pull request (PR) và kiểm thử. Một commit có thể chứa đồng thời SQL, kiểm thử và cập nhật tài liệu cho cùng một thay đổi nghiệp vụ.

| Vị trí | Xem gì? | Lệnh |
|---|---|---|
| Working tree | Nội dung đã sửa nhưng chưa đưa vào staging | `git diff`, `git status -sb` |
| Staging area | Phần sẽ vào commit tiếp theo | `git add <file>`, `git diff --cached` |
| HEAD | Commit đang đứng trên nhánh hiện tại | `git log -1`, `git show HEAD` |
| Remote tracking | Mốc từ xa được ghi nhận lần gần nhất | `git fetch origin`, `git log HEAD..origin/main` |

Nhánh là một con trỏ tới commit. Merge kết hợp lịch sử. Rebase phát lại commit trên nền mới và đổi mã commit, nên thận trọng với lịch sử đã chia sẻ. `pull --ff-only` chỉ cho phép tiến thẳng khi hai lịch sử chưa phân kỳ.

### Thực hành · Sửa lỗi tính cả đơn hủy

Cần Bash và Git 2.28+. Dán cả khối vào terminal. Thư mục tạm và cấu hình danh tính chỉ phục vụ repo thử. Bài tạo một remote trên đĩa để bạn thực hành push mà không cần tài khoản.

```bash
lab=$(mktemp -d)
cd "$lab" || exit 1
git init --bare -b main remote.git
git init -b main shop
cd shop || exit 1
git config user.name 'DE Lab'
git config user.email 'lab@example.invalid'
git remote add origin ../remote.git
printf '.env\n*.parquet\n.venv/\n' > .gitignore
echo 'SELECT SUM(amount) FROM orders;' > sales.sql
git add .gitignore sales.sql
git commit -m 'Tạo truy vấn doanh thu'
git push -u origin main
git switch -c fix/paid-only
echo "SELECT SUM(amount) FROM orders WHERE status='paid';" > sales.sql
git diff
git add sales.sql
git diff --cached
git commit -m 'Loại đơn chưa thanh toán khỏi doanh thu'
git push -u origin fix/paid-only
git diff main...HEAD
git switch main
git merge --no-ff fix/paid-only -m 'Gộp quy tắc doanh thu'
git log --oneline --graph --all
cat sales.sql
git status -sb
```

Kết quả cuối có điều kiện `status='paid'`. Cây làm việc sạch nhưng main cục bộ vẫn đi trước origin/main vì chưa đẩy kết quả merge. Chạy `git push origin main` trong repo tạm rồi kiểm tra lại `git status -sb`.

### Chuyển sang quy trình GitHub

1. Ở repo thật, cập nhật main, tạo nhánh và đẩy nhánh sửa lỗi. Mở PR với **base** là nhánh nhận và **compare** là nhánh chứa thay đổi.
2. Trong Files changed, kiểm tra có vô tình đưa tệp dữ liệu, khóa truy cập hay log vào không. Ghi ví dụ kiểm thử “paid 100, cancelled 50 → kỳ vọng 100”. Kiểm tra CI trước khi merge.
3. Khi có xung đột lúc merge, Current là nội dung phía đang đứng, Incoming là phía đang nhập. Đọc cả hai phiên bản, sửa thành logic đúng, bỏ dấu phân cách, chạy test, `git add sales.sql` rồi `git merge --continue`. Có thể hủy lần merge đang dở bằng `git merge --abort`.

### Bài tự kiểm tra

- Sửa file rồi add nhầm. `git restore --staged sales.sql` bỏ khỏi staging, giữ nội dung đang sửa. `git restore sales.sql` có thể làm mất sửa đổi chưa stage.
- Trong repo tạm, chạy `git revert --no-edit fix/paid-only` khi đang ở main sau merge. Lệnh tạo commit đảo thay đổi của commit sửa lỗi. Kiểm tra truy vấn và lịch sử. Với merge commit, cần phân biệt các parent trước khi revert.
- `.gitignore` không gỡ tệp đã theo dõi. Nếu lỡ công khai thông tin xác thực, ưu tiên thu hồi và thay khóa.

[Sách Pro Git](https://git-scm.com/book/en/v2)

## Bài tập theo chủ đề

### 1. Đường đi từ tệp tới commit

Một đường dẫn có thể có ba nội dung khác nhau trong HEAD, index và thư mục làm việc. git add chụp nội dung tại lúc gọi. Các sửa đổi sau add không tự vào staging.

**Bài 1 · Đơn giản**

Tạo notes.txt có một dòng đã stage và một dòng còn ngoài staging. Kiểm tra cả hai rồi commit đủ hai dòng.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
printf 'batch 1\n' > notes.txt
git add notes.txt
printf 'batch 2\n' >> notes.txt
git status --short
git diff --cached
git diff
git add notes.txt
git commit -m 'Ghi lại hai lô mẫu'
```

Trạng thái AM thể hiện tệp mới đã vào index và tiếp tục sửa ngoài index. Diff đầu chứa batch 1, diff sau chỉ thêm batch 2.

</details>

### 2. Bỏ stage và khôi phục tệp

restore --staged đưa index về nội dung HEAD theo mặc định nhưng giữ bản làm việc. restore không kèm staged thay nội dung làm việc bằng bản trong index. Trước khi bỏ sửa, xem diff và lưu phần cần thiết.

**Bài 2 · Đơn giản**

Thêm một dòng nháp, bỏ stage mà vẫn giữ nội dung. Cuối cùng chỉ bỏ dòng thử vừa tạo.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
echo draft >> notes.txt
git add notes.txt
git restore --staged notes.txt
git diff -- notes.txt
git restore -- notes.txt
git status --short
```

Lần xem diff còn draft. Cuối khối không còn thay đổi. Không áp dụng lệnh restore cuối lên tệp thật nếu còn nội dung chưa lưu.

</details>

### 3. Lịch sử và nguồn gốc một dòng

git log đi qua các commit. git show xem một snapshot hoặc patch. git blame chỉ commit gần nhất chạm vào dòng, không tự nói vì sao logic xuất hiện. Đọc thông điệp và PR liên quan để hiểu bối cảnh.

**Bài 3 · Đơn giản**

Tìm commit đưa chữ paid vào truy vấn. Đọc nội dung trước thay đổi mà không đổi nhánh.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
git log --oneline -S'paid' -- sales.sql
git blame -- sales.sql
git show fix/paid-only^:sales.sql
```

Bản trước chỉ tổng hợp tất cả đơn. Ký hiệu ^ chỉ parent đầu tiên. -S tìm thay đổi số lần xuất hiện chuỗi, -G tìm dòng thay đổi khớp biểu thức.

</details>

### 4. Ignore và tệp đã theo dõi

.gitignore ảnh hưởng tệp chưa theo dõi. Tệp đã commit vẫn được Git ghi nhận. Hãy giữ ví dụ cấu hình giả, tách dữ liệu nặng và thông tin xác thực khỏi lịch sử.

**Bài 4 · Đơn giản**

Tạo .env mẫu cục bộ và một tệp dữ liệu trống rồi xác định quy tắc áp dụng.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
printf 'ENV=lab\n' > .env
touch part.parquet
git check-ignore -v .env part.parquet
git ls-files -- .env part.parquet
```

Lệnh đầu tìm được hai dòng ignore, lệnh cuối không có kết quả. Nếu đã theo dõi nhầm tệp thường, git rm --cached chỉ bỏ theo dõi ở commit tiếp theo. Lịch sử cũ vẫn tồn tại.

</details>

### 5. Nhánh và fast forward

Branch là tên trỏ tới một commit. Tạo nhánh gần như tức thì vì không sao chép toàn bộ tệp. Nếu main chưa tiến kể từ lúc tạo nhánh, fast forward chỉ dịch con trỏ main tới commit mới.

**Bài 5 · Đơn giản**

Tạo nhánh có kiểm tra dữ liệu rồi gộp bằng fast forward.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
git switch -c test/order-id
echo 'SELECT id FROM orders GROUP BY id HAVING COUNT(*)>1;' > check.sql
git add check.sql
git commit -m 'Kiểm tra mã đơn trùng'
git switch main
git merge --ff-only test/order-id
git log -2 --oneline
```

Không tạo merge commit riêng. main và test/order-id cùng trỏ tới commit kiểm tra. --ff-only thất bại nếu hai nhánh đã phân kỳ.

</details>

### 6. Remote, fetch và xác định nhánh đi trước

origin là tên remote thường dùng. origin/main là mốc lưu cục bộ lấy từ remote. Fetch cập nhật mốc mà không tự ghép vào nhánh công việc. Phân biệt hướng của phép so sánh trước khi kéo hay đẩy.

**Bài 6 · Trung bình**

Đếm số commit chỉ có ở main và chỉ có ở origin/main trước và sau push.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
git remote -v
git fetch origin
git rev-list --left-right --count main...origin/main
git log --oneline origin/main..main
git push origin main
git rev-list --left-right --count main...origin/main
```

Nếu làm đúng chuỗi, trước push là 2 và 0 gồm notes và check. Sau push cả hai bằng 0. Diff ba dấu chấm của git diff lại có nghĩa từ merge base tới phía phải.

</details>

### 7. Stash khi phải chuyển công việc

Stash cất tạm thay đổi đang làm. Mặc định tệp untracked không được cất nếu thiếu -u. apply giữ bản stash để kiểm tra. pop thử áp rồi bỏ khỏi danh sách khi thành công.

**Bài 7 · Trung bình**

Cất thay đổi chưa xong gồm cả tệp mới, khôi phục rồi commit.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
echo 'review' >> notes.txt
echo 'amount >= 0' > rules.txt
git stash push -u -m 'Quy tắc tiền'
git status --short
git stash show -p --include-untracked 'stash@{0}'
git stash apply 'stash@{0}'
git add notes.txt rules.txt
git commit -m 'Ghi quy tắc tiền không âm'
git stash drop 'stash@{0}'
```

Sau push cây sạch. Sau apply có cả rules.txt. Lệnh drop chỉ dành cho stash thử vừa kiểm tra và đã commit trong repo tạm.

</details>

### 8. Xung đột khi hợp nhất

Git gộp được nhiều thay đổi không chồng nhau. Khi hai phía sửa cùng dòng, phải quyết định kết quả theo nghiệp vụ. Trong merge thường, Current là nhánh đang đứng, Incoming là nhánh đưa vào. Khi rebase vai trò hiển thị có thể khác kỳ vọng.

**Bài 8 · Trung bình**

Một nhánh loại tiền âm, main thêm điều kiện paid vào cùng tệp. Tạo xung đột và giữ cả hai quy tắc.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
git switch -c rule/refund
echo 'amount >= 0 except refunds' > rules.txt
git commit -am 'Nêu ngoại lệ hoàn tiền'
git switch main
echo 'paid only' > rules.txt
git commit -am 'Giới hạn đơn paid'
git merge rule/refund || git status --short
git show :2:rules.txt
git show :3:rules.txt
printf 'paid only\namount >= 0 except refunds\n' > rules.txt
git add rules.txt
git diff --cached --check
git commit -m 'Làm rõ phạm vi và ngoại lệ'
```

Cần thấy xung đột UU trước khi sửa. :2 và :3 cho hai phía trong index. Quy tắc ở đây chỉ đổi tài liệu. Với mã thật, cần test các trường hợp hoàn trước khi gộp.

</details>

### 9. Rebase trên nhánh cá nhân

Rebase lấy các commit riêng của nhánh rồi phát lại trên nền mới. Mã commit đổi vì parent đổi. Hạn chế dùng với nhánh đã chia sẻ khi người khác còn dựa vào lịch sử đó.

**Bài 9 · Trung bình**

Tạo hai thay đổi ở tệp khác nhau, rebase nhánh cá nhân lên main mới rồi gộp.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
git switch -c docs/lineage
echo 'orders -> sales' > lineage.txt
git add lineage.txt
git commit -m 'Ghi nguồn báo cáo'
git rev-parse --short HEAD
git switch main
echo 'batch 3' >> notes.txt
git commit -am 'Thêm lô thứ ba'
git switch docs/lineage
git rebase main
git rev-parse --short HEAD
git switch main
git merge --ff-only docs/lineage
```

Hai mã HEAD khác nhau, nội dung lineage vẫn còn. Nếu rebase vướng xung đột, sửa, add rồi rebase --continue hoặc rebase --abort để hủy lần đang dở.

</details>

### 10. Chuyển một bản sửa bằng cherry pick

Cherry-pick áp thay đổi của một commit lên nền khác. Hữu ích khi chỉ cần một bản sửa từ nhánh có nhiều công việc. Kiểm tra phụ thuộc trước khi lấy vì commit có thể cần file được thêm trước đó.

**Bài 10 · Trung bình**

Thử lấy riêng kiểm tra trùng mã sang nhánh xuất phát từ bản paid-only.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
git switch -c support/report fix/paid-only
git cherry-pick test/order-id
git ls-files
git switch main
```

check.sql xuất hiện nhưng notes.txt không có ở nhánh support. Nếu muốn lấy một dải commit, rà soát thứ tự và chạy test sau khi áp.

</details>

### 11. Revert và điều tra sự cố

Revert tạo thay đổi ngược trong một commit mới. Lịch sử vẫn thể hiện nguyên nhân và thời điểm sửa. Reset dịch con trỏ nhánh và có thể tác động index, bản làm việc tùy tham số. Reflog ghi chuyển động tham chiếu cục bộ trong thời hạn lưu.

**Bài 11 · Trung bình**

Tạo commit cố ý sai, hoàn tác bằng một commit tiếp theo rồi kiểm tra lại mã SQL.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
echo 'SELECT 0;' > sales.sql
git commit -am 'Thử thay đổi sai trong lab'
git revert --no-edit HEAD
cat sales.sql
git log -2 --oneline
git reflog -3
```

Truy vấn paid được phục hồi. Hai commit gần nhất là bản sai và bản đảo. Revert không tự chạy lại các báo cáo mà code sai đã tạo.

</details>

### 12. Review PR và phát hành

PR so sánh thay đổi của head với base. Review cần xem logic, kết quả kiểm thử và phạm vi dữ liệu phải nạp bù. Tag có chú thích đánh dấu phiên bản có thể dùng để đối chiếu. Tag cục bộ không tự thành bản phát hành trên GitHub.

**Bài 12 · Trung bình**

Xem thay đổi so với remote rồi tạo tag cục bộ cho bản thử. Không gửi dữ liệu lên GitHub.

<details>
<summary>Xem cách làm và kết quả</summary>

```bash
git fetch origin
git diff --stat origin/main...HEAD
git diff --check origin/main...HEAD
git tag -a review-v1 -m 'Bản thử doanh thu'
git show --no-patch review-v1
```

Kiểm tra danh sách tệp, khoảng trắng và tag. Trên GitHub thật chọn đúng base, xem Files changed, Checks và yêu cầu review. Nếu đổi logic lịch sử, mô tả rõ ngày cần tính lại.

</details>

## Dự án cuối bài

### Tìm commit làm hỏng doanh thu bằng bisect

Dùng thư mục tạm riêng và Python 3. Quy tắc bắt buộc là tổng paid bằng 100, không tính đơn hủy 40. Tạo chuỗi 5 phiên bản, trong đó có một commit đầu tiên làm thay đổi kết quả. Mục tiêu là tìm nó mà không tự mở từng commit.

```bash
cd "$(mktemp -d)" || exit 1
git init -b main
git config user.name Lab
git config user.email lab@example.invalid
echo 'print(sum(v for s,v in [("paid",100),("cancelled",40)] if s=="paid"))' > job.py
git add job.py
git commit -m 'Tổng đúng'
git tag good
echo '# orders' >> job.py
git commit -am 'Ghi chú'
echo 'print(sum(v for s,v in [("paid",100),("cancelled",40)]))' > job.py
git commit -am 'Bỏ bộ lọc trạng thái'
echo '# v2' >> job.py
git commit -am 'Cập nhật ghi chú'
echo '# v3' >> job.py
git commit -am 'Thêm mô tả'
```

<details>
<summary>Cách cho Git tìm tự động</summary>

```bash
git bisect start HEAD good
git bisect run bash -c 'test "$(python3 job.py)" = 100'
git bisect reset
git status --short
```

Git chọn mốc giữa, lệnh trả 0 khi đúng và 1 khi sai. Commit đầu tiên gây lỗi mang thông điệp **Bỏ bộ lọc trạng thái**. Kết thúc bisect trả về nhánh ban đầu, không sửa lỗi. Thử sửa trên nhánh riêng và chạy lại test. Nếu một phiên bản không thể kiểm tra do thiếu môi trường, bisect hỗ trợ mã thoát 125 để bỏ qua mốc đó.

</details>

**Mẫu nội dung PR.** Mô tả lỗi, ví dụ đầu vào, kết quả cũ 140 và mới 100, test đã chạy, ngày cần tính bù, kế hoạch hoàn tác và cách xác nhận báo cáo sau phát hành.

[↑ Mục lục](#mục-lục)

---

[← ETL / ELT](./06-ETL-ELT.md) · [Danh sách 20 bài](./) · [Linux / Bash →](./08-Linux-Bash.md)
