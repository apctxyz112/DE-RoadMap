# 07 · Git / GitHub

**Ưu tiên 10/10** · Tách thay đổi trên nhánh, kiểm tra phần sắp commit và hoàn tác an toàn.

## Hiểu dữ liệu đang ở đâu

Git lưu lịch sử cục bộ. GitHub lưu repository từ xa và hỗ trợ review, issue, pull request (PR) và kiểm thử. Một commit có thể chứa đồng thời SQL, kiểm thử và cập nhật tài liệu cho cùng một thay đổi nghiệp vụ.

| Vị trí | Xem gì? | Lệnh |
|---|---|---|
| Working tree | Nội dung đã sửa nhưng chưa đưa vào staging | `git diff`, `git status -sb` |
| Staging area | Phần sẽ vào commit tiếp theo | `git add <file>`, `git diff --cached` |
| HEAD | Commit đang đứng trên nhánh hiện tại | `git log -1`, `git show HEAD` |
| Remote tracking | Mốc từ xa được ghi nhận lần gần nhất | `git fetch origin`, `git log HEAD..origin/main` |

Nhánh là một con trỏ tới commit. Merge kết hợp lịch sử. Rebase phát lại commit trên nền mới và đổi mã commit, nên thận trọng với lịch sử đã chia sẻ. `pull --ff-only` chỉ cho phép tiến thẳng khi hai lịch sử chưa phân kỳ.

## Thực hành · Sửa lỗi tính cả đơn hủy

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

## Chuyển sang quy trình GitHub

1. Ở repo thật, cập nhật main, tạo nhánh và đẩy nhánh sửa lỗi. Mở PR với **base** là nhánh nhận và **compare** là nhánh chứa thay đổi.
2. Trong Files changed, kiểm tra có vô tình đưa tệp dữ liệu, khóa truy cập hay log vào không. Ghi ví dụ kiểm thử “paid 100, cancelled 50 → kỳ vọng 100”. Kiểm tra CI trước khi merge.
3. Khi có xung đột lúc merge, Current là nội dung phía đang đứng, Incoming là phía đang nhập. Đọc cả hai phiên bản, sửa thành logic đúng, bỏ dấu phân cách, chạy test, `git add sales.sql` rồi `git merge --continue`. Có thể hủy lần merge đang dở bằng `git merge --abort`.

## Bài tự kiểm tra

- Sửa file rồi add nhầm. `git restore --staged sales.sql` bỏ khỏi staging, giữ nội dung đang sửa. `git restore sales.sql` có thể làm mất sửa đổi chưa stage.
- Trong repo tạm, chạy `git revert --no-edit fix/paid-only` khi đang ở main sau merge. Lệnh tạo commit đảo thay đổi của commit sửa lỗi. Kiểm tra truy vấn và lịch sử. Với merge commit, cần phân biệt các parent trước khi revert.
- `.gitignore` không gỡ tệp đã theo dõi. Nếu lỡ công khai thông tin xác thực, ưu tiên thu hồi và thay khóa.

[Sách Pro Git](https://git-scm.com/book/en/v2)

---

[← ETL / ELT](./06-ETL-ELT.md) · [Danh sách 20 bài](./) · [Linux / Bash →](./08-Linux-Bash.md)
