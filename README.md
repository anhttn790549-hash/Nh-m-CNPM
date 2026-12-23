# Odoo 19 – Group Project (Nhóm CNPM)

## 1. Giới thiệu
Repository này được tạo nhằm lưu trữ mã nguồn, cấu hình hạ tầng Docker và tài liệu báo cáo của nhóm về chủ đề triển khai hệ thống Odoo 19 ERP, phát triển Custom Module và tổ chức quản lý mã nguồn trong kho lưu trữ Git.

Nội dung thực hiện dựa trên tài liệu *Odoo 19 ERP Docker Custom Module Guide Illustrated* do giảng viên cung cấp.

### Thành viên nhóm
| STT | Họ và Tên | MSSV | Tài khoản GitHub |
| :---: | :--- | :--- | :--- |
| 1 | Hồ Quốc Khương | 091207007303 | `@khuongvnpq10` |
| 2 | Quỳnh Như | 079306000069| `@QuynhNhu201206` |
| 3 | Nguyễn Duy Thiên | 092207005877 | `@thien2212-lab` |
| 4 | Trần Trọng Nhật Anh |079207040549 | `@anhttn790549-hash` |
| 5 | Bùi Nhật Anh |075207021200 | *(Điền GitHub)* |

---

## 2. Mục tiêu
* Tìm hiểu tổng quan về hệ thống Odoo 19 ERP.
* Triển khai môi trường Odoo 19 và PostgreSQL bằng Docker Compose.
* Phân tích cấu trúc và chức năng của các Custom Module (`lab_sale_extension`).
* Xác định những thành phần cần quản lý và loại trừ trong Git (`.gitignore`).
* Tìm hiểu cách tổ chức repository trên GitHub.
* Nắm được quy trình quản lý phiên bản và làm việc nhóm.

---

## 3. Công nghệ và công cụ tìm hiểu
| Công cụ | Mục đích |
| :--- | :--- |
| Odoo 19 | Nền tảng ERP |
| Python | Phát triển Custom Module |
| PostgreSQL | Quản lý cơ sở dữ liệu |
| Docker | Triển khai môi trường |
| Git | Quản lý phiên bản |
| GitHub | Lưu trữ mã nguồn |
| Markdown | Viết tài liệu báo cáo |

---

## 4. Cấu trúc repository
```text
Nh-m-CNPM/
├── compose.yaml
├── .env.example
├── .gitignore
├── README.md
├── config/
│   └── odoo.conf.example
└── addons/
    └── lab_sale_extension/
        ├── __init__.py
        ├── __manifest__.py
        ├── models/
        │   ├── __init__.py
        │   └── sale_order.py
        └── views/
            └── sale_order_views.xml
