# KIỂM THỬ CHỨC NĂNG PROJECT NATIVE

## 1. Môi trường kiểm thử

- Odoo: 19.0
- Database: cnpm_project_dev
- Môi trường: Docker Local
- Dự án: CNPM-TEST-001

## 2. Kết quả kiểm thử

| STT | Chức năng | Kết quả |
|---|---|---|
| 1 | Tạo dự án | Đạt |
| 2 | Tạo Task | Đạt |
| 3 | Tạo giai đoạn Kanban | Đạt |
| 4 | Chuyển giai đoạn công việc | Đạt |
| 5 | Thiết lập Task Dependency | Đạt |
| 6 | Hiển thị trạng thái Waiting | Đạt |
| 7 | Tạo Sub-task | Đạt |
| 8 | Tạo Milestone | Đạt |
| 9 | Liên kết Task với Milestone | Đạt |
| 10 | Đánh dấu Milestone đã đạt | Đạt |
| 11 | Cấu hình dự án riêng tư | Đạt |

## 3. Chức năng cần kiểm thử bổ sung

- Xử lý dependency vòng.
- Mở khóa Task sau khi hoàn thành Task tiền nhiệm.
- Kiểm tra phân quyền bằng tài khoản khác.
- Kiểm tra logic nghiệm thu milestone.
- Đối chiếu yêu cầu Project với đặc tả gốc.

## 4. Nhận xét

Odoo 19 đã hỗ trợ các chức năng quản lý
dự án cơ bản được kiểm tra ở trên.

Chưa đủ căn cứ để kết luận toàn bộ yêu cầu
Project đã được đáp ứng.

Các chức năng cần custom sẽ được xác định
sau khi đối chiếu với REQUIREMENTS.md.