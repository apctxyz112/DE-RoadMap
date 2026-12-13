# 18 · CI/CD

**Ưu tiên 8/10** · Tự động kiểm thử một phép biến đổi và ngăn phát hành khi kết quả sai.

## Quy trình cho một thay đổi logic tính tiền

**Continuous Integration (CI)** kiểm tra thay đổi khi push hoặc mở pull request. **Continuous Delivery** giữ phiên bản đã kiểm tra ở trạng thái có thể phát hành, thường có bước duyệt. **Continuous Deployment** tự triển khai khi tất cả điều kiện đã đạt.

| Giai đoạn | Cần phát hiện |
|---|---|
| Kiểm tra tĩnh | Lỗi cú pháp, định dạng, import, cấu hình hoặc SQL biên dịch sai |
| Unit test | Hàm tính tiền sai với đơn hủy, NULL, số 0 và tập rỗng |
| Integration test | SQL sai dialect, thiếu cột hoặc ghi lại hai lần tạo bản trùng |
| Staging | Hợp đồng schema thay đổi, chênh lệch số dòng, tổng tiền và thời gian chạy |
| Phát hành | Phiên bản nào đang chạy, ai duyệt và cách quay lại khi kiểm tra sau triển khai thất bại |

## Thực hành · Chạy bộ test trên máy

Dùng Python 3.11 và Bash. Mở **thư mục trống** rồi dán cả khối. Đây là dự án thử riêng để hiểu CI.

```bash
cat > revenue.py <<'PY'
def revenue(orders):
    total = 0
    for status, amount in orders:
        if status not in {"paid", "cancelled"}:
            raise ValueError("Sai trạng thái")
        if amount is None or amount < 0:
            raise ValueError("Sai số tiền")
        if status == "paid":
            total += amount
    return total
PY
cat > test_revenue.py <<'PY'
import unittest
from revenue import revenue

class SalesTest(unittest.TestCase):
    def test_paid_only(self):
        self.assertEqual(revenue([("paid",100),("cancelled",40)]), 100)

    def test_empty(self):
        self.assertEqual(revenue([]), 0)

    def test_zero(self):
        self.assertEqual(revenue([("paid",0)]), 0)

    def test_bad_amount(self):
        for amount in [None, -5]:
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                revenue([("paid",amount)])

    def test_bad_status(self):
        with self.assertRaises(ValueError):
            revenue([("pending",10)])
PY
python3 -m compileall -q revenue.py test_revenue.py
python3 -m unittest discover -s . -p 'test_*.py' -v
```

Mong đợi **Ran 5 tests** và **OK**. Thay `if status == "paid":` thành `if True:`. Chạy lại hai lệnh cuối. Biên dịch vẫn qua, test_paid_only thất bại với kết quả 140 thay vì 100. Khôi phục điều kiện và kiểm tra lại. Dùng `echo $?` ngay sau lệnh test để đọc mã thoát.

## Đưa cùng phép kiểm tra lên GitHub Actions

Trong một repo thực hành có hai tệp Python trên ở thư mục gốc, mẫu sau đặt tại `.github/workflows/test.yml`. Đoạn YAML trong tài liệu chỉ là ví dụ, không tự bật workflow.

```yaml
name: Test sales
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read
jobs:
  unit:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with:
          python-version: '3.11'
      - name: Check syntax
        run: python -m compileall -q revenue.py test_revenue.py
      - name: Test revenue
        run: python -m unittest discover -s . -p 'test_*.py' -v
```

Event kích hoạt workflow, runner thực thi job, các step trong job dùng chung thư mục. Xem Actions → Test sales → unit → Test revenue để tìm assertion sai. Muốn chặn merge khi test đỏ, đặt kiểm tra bắt buộc trong quy tắc nhánh. Chỉ có file workflow chưa tự áp đặt điều kiện merge.

## Bài tự làm · Thiết kế bước phát hành

- Nếu thêm trạng thái refunded, thống nhất hoàn toàn phần hay một phần rồi thêm test trước khi đổi code. Ghi rõ ảnh hưởng lên báo cáo lịch sử.
- Tách job triển khai qua `needs: unit`, chỉ cho phép từ nhánh đã duyệt. Dùng environment riêng, quyền tối thiểu và phiên bản artifact gắn với commit. Tránh cấp quyền ghi production cho CI của PR.
- Sau triển khai, kiểm tra một ngày mẫu và tổng nguồn. Nếu sai, dừng công bố, quay lại phiên bản tốt và tính lại đúng phân vùng bị ảnh hưởng. Rollback mã không tự sửa dữ liệu đã ghi.

[GitHub Actions cho Python](https://docs.github.com/en/actions/tutorials/build-and-test-code/python)

---

[← Data Quality](./17-Data-Quality.md) · [Danh sách 20 bài](./) · [Debezium CDC →](./19-Debezium-CDC.md)
