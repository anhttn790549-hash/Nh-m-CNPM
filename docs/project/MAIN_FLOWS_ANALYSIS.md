# PHÂN TÍCH MAIN FLOW PHÂN HỆ PROJECT

## Thông tin tài liệu

- Dự án: Odoo 19 - Nhóm CNPM
- Jira Task: CNPM12345-1
- Module: erp_project_student
- Phân hệ: Project
- Trạng thái: Đang phân tích

## 1. Mục tiêu

Phân tích 7 main flow của phân hệ Project
trên nền tảng Odoo 19.0.

Xác định những chức năng Odoo đã hỗ trợ,
những chức năng cần tùy chỉnh và các
chức năng AI cần xây dựng.

## 2. Danh sách Main Flow

| Mã | Tên chức năng |
|---|---|
| PRJ-MF-01 | Khởi tạo dự án và phân quyền |
| PRJ-MF-02 | Phân rã công việc và lập kế hoạch |
| PRJ-MF-03 | Theo dõi tiến độ và xử lý công việc bị chặn |
| PRJ-MF-04 | Nghiệm thu milestone |
| PRJ-MF-05 | Đóng dự án |
| PRJ-MF-06 | AI đề xuất WBS |
| PRJ-MF-07 | AI nhận diện rủi ro tiến độ |

## 3. Phạm vi triển khai

### Odoo Native
- project.project
- project.task

### Custom Module
- erp_project_student

### Chức năng AI
- PRJ-AI-01: Đề xuất WBS có truy vết phạm vi.
- PRJ-AI-02: Nhận diện rủi ro tiến độ dự án.

## 4. Công việc tiếp theo

- Phân tích chi tiết từng main flow.
- Xác định đầu vào và đầu ra.
- Phân tích trường hợp ngoại lệ.
- Đối chiếu yêu cầu và Acceptance Criteria.
- Kiểm tra model, field và chức năng Odoo thực tế.
- Xây dựng ma trận truy vết yêu cầu.

## 5. Phân tích chi tiết Main Flow

### 5.1. PRJ-MF-01: Khởi tạo dự án và phân quyền

#### Mục tiêu
Cho phép người quản lý tạo dự án, thiết lập thông tin
và phân quyền truy cập cho các thành viên.

#### Tác nhân
- Quản trị viên hệ thống.
- Người quản lý dự án.
- Thành viên dự án.

#### Tiền điều kiện
- Người dùng đã đăng nhập Odoo.
- Người dùng có quyền tạo dự án.
- Module Project đã được cài đặt.

#### Dữ liệu đầu vào
- Tên dự án.
- Mô tả dự án.
- Người quản lý dự án.
- Thành viên tham gia.
- Thời gian dự kiến.
- Phạm vi truy cập dự án.

#### Luồng chính
1. Người quản lý đăng nhập Odoo.
2. Truy cập ứng dụng Project.
3. Chọn chức năng tạo dự án mới.
4. Nhập thông tin dự án.
5. Cấu hình phạm vi truy cập.
6. Thêm thành viên tham gia dự án.
7. Lưu thông tin dự án.
8. Hệ thống hiển thị dự án vừa tạo.

#### Luồng ngoại lệ
- E01: Thiếu tên dự án, hệ thống yêu cầu bổ sung.
- E02: Người dùng không có quyền tạo dự án.
- E03: Thành viên không có quyền truy cập dự án riêng tư.
- E04: Thao tác lưu thất bại, không được báo tạo thành công.

#### Hậu điều kiện
- Dự án được tạo thành công.
- Thông tin dự án được lưu.
- Thành viên được truy cập theo quyền được cấp.
- Người không có quyền không được xem dữ liệu riêng tư.

#### Acceptance Criteria đề xuất
- AC01: Người có quyền được phép tạo dự án.
- AC02: Người không có quyền bị từ chối tạo dự án.
- AC03: Dự án được lưu với đầy đủ thông tin bắt

### 5.2. PRJ-MF-02: Phân rã công việc và lập kế hoạch

#### Mục tiêu
Cho phép người quản lý phân rã dự án thành các công việc,
xây dựng cấu trúc WBS và thiết lập quan hệ phụ thuộc
để xác định trình tự thực hiện.

#### Tác nhân
- Người quản lý dự án.
- Thành viên được phân công công việc.

#### Tiền điều kiện
- Dự án đã được tạo.
- Người dùng có quyền quản lý công việc.
- Các thành viên tham gia đã được xác định.

#### Dữ liệu đầu vào
- Dự án cần lập kế hoạch.
- Danh sách công việc.
- Tên và mô tả từng công việc.
- Người phụ trách.
- Thời gian bắt đầu và hạn hoàn thành.
- Công việc cha và công việc con.
- Quan hệ phụ thuộc giữa các công việc.

#### Luồng chính
1. Người quản lý mở dự án cần lập kế hoạch.
2. Xác định các nhóm công việc chính.
3. Tạo các task thuộc từng nhóm công việc.
4. Phân rã task lớn thành các sub-task.
5. Gán người phụ trách cho từng task.
6. Thiết lập thời gian và hạn hoàn thành.
7. Xác định quan hệ phụ thuộc giữa các task.
8. Kiểm tra tính hợp lệ của cấu trúc WBS.
9. Lưu kế hoạch thực hiện.
10. Hệ thống hiển thị danh sách công việc.

#### Luồng ngoại lệ
- E01: Thiếu tên công việc bắt buộc.
- E02: Người dùng không có quyền tạo hoặc sửa task.
- E03: Task được thiết lập phụ thuộc chính nó.
- E04: Các task tạo thành quan hệ phụ thuộc vòng.
- E05: Task tham chiếu đến công việc không hợp lệ.
- E06: Kế hoạch có dữ liệu thời gian không hợp lệ.

#### Hậu điều kiện
- Danh sách task được lưu thành công.
- Các task có thể được phân công cho thành viên.
- Cấu trúc công việc cha và con được xác định.
- Quan hệ phụ thuộc được lưu hợp lệ.
- Không tồn tại quan hệ phụ thuộc vòng.

#### Acceptance Criteria đề xuất
- AC01: Người có quyền

### 5.3. PRJ-MF-03: Theo dõi tiến độ và xử lý công việc bị chặn

#### Mục tiêu
Cho phép thành viên cập nhật tiến độ công việc và
người quản lý theo dõi tình trạng thực hiện dự án.

Hệ thống cần nhận diện công việc đang bị chặn,
quá hạn hoặc có nguy cơ ảnh hưởng đến kế hoạch.

#### Tác nhân
- Người quản lý dự án.
- Thành viên dự án.

#### Tiền điều kiện
- Dự án đã được tạo.
- Các task đã được phân công.
- Người dùng có quyền truy cập công việc.

#### Dữ liệu đầu vào
- Dự án cần theo dõi.
- Danh sách task.
- Trạng thái thực hiện.
- Người phụ trách.
- Deadline.
- Quan hệ phụ thuộc.
- Ghi chú tiến độ.
- Thông tin công việc bị chặn.

#### Luồng chính
1. Thành viên đăng nhập Odoo.
2. Mở dự án được phân công.
3. Xem danh sách công việc.
4. Chọn task cần cập nhật.
5. Kiểm tra trạng thái và dependency.
6. Cập nhật tiến độ thực hiện.
7. Ghi nhận khó khăn hoặc nguyên nhân bị chặn.
8. Lưu thay đổi.
9. Người quản lý xem tình trạng các task.
10. Người quản lý xử lý hoặc phân công người hỗ trợ.

#### Luồng ngoại lệ
- E01: Người dùng không có quyền sửa task.
- E02: Task đang bị chặn bởi công việc trước đó.
- E03: Task quá hạn nhưng chưa hoàn thành.
- E04: Dữ liệu cập nhật không hợp lệ.
- E05: Thao tác lưu thất bại.

#### Hậu điều kiện
- Trạng thái task được cập nhật hợp lệ.
- Người quản lý có thể theo dõi tiến độ.
- Công việc bị chặn được nhận diện.
- Thông tin xử lý được lưu để truy vết.

#### Acceptance Criteria đề xuất
- AC01: Thành viên có quyền cập nhật task.
- AC02: Người quản lý xem được tiến độ dự án.
- AC03: Task bị chặn không được báo hoàn thành
  chỉ vì chuyển cột Kanban.
- AC04: Có thể xác định công việc quá hạn.
- AC05: Người không có quyền không được sửa task.
- AC06: Hệ thống lưu được thông tin cập nhật.

#### Ví dụ kiểm thử
- Task A chưa hoàn thành.
- Task B phụ thuộc Task A.
- Thành viên cố đưa Task B vào thực hiện.

Kết quả mong đợi:
- Hệ thống áp dụng đúng quy tắc dependency.
- Task B không được bắt đầu khi chưa đủ điều kiện.
- Người quản lý nhận diện được nguyên nhân bị chặn.

#### Phân loại triển khai
- Odoo Native:
  + Kanban và trạng thái task.
  + Quản lý người phụ trách.
  + Task dependency.
  + Theo dõi thông tin dự án.

- Custom:
  + Nhật ký xử lý blocker nếu yêu cầu.
  + Quy tắc tiến độ bổ sung theo đặc tả.
  + Báo cáo và truy vết nghiệp vụ còn thiếu.

- AI:
  + Dữ liệu tiến độ có thể dùng làm đầu vào
    cho PRJ-AI-02.

#### Trạng thái xác minh
- Chưa kiểm thử trên Odoo 19 của nhóm.
- Chưa xác minh các trường trạng thái thực tế.
- Cần đối chiếu PRJ-FR-03 và PRJ-AC-03.


### 5.4. PRJ-MF-04: Nghiệm thu mốc bàn giao

#### Mục tiêu
Cho phép người quản lý kiểm tra và nghiệm thu
các mốc bàn giao của dự án.

Việc nghiệm thu phải dựa trên kết quả thực hiện
và các bằng chứng phù hợp.

#### Tác nhân
- Người quản lý dự án.
- Thành viên thực hiện.
- Người có thẩm quyền nghiệm thu.

#### Tiền điều kiện
- Dự án đã có kế hoạch.
- Milestone đã được xác định.
- Có kết quả hoặc tài liệu cần nghiệm thu.

#### Dữ liệu đầu vào
- Dự án.
- Milestone cần nghiệm thu.
- Danh sách task liên quan.
- Kết quả thực hiện.
- Tài liệu hoặc minh chứng.
- Người nghiệm thu.
- Kết luận nghiệm thu.

#### Luồng chính
1. Người quản lý mở dự án.
2. Chọn milestone cần nghiệm thu.
3. Kiểm tra các task liên quan.
4. Kiểm tra kết quả thực hiện.
5. Xem tài liệu và bằng chứng bàn giao.
6. Đối chiếu với tiêu chí nghiệm thu.
7. Ghi nhận kết quả kiểm tra.
8. Chấp nhận hoặc yêu cầu bổ sung.
9. Lưu kết quả nghiệm thu.
10. Thông báo kết quả cho thành viên.

#### Luồng ngoại lệ
- E01: Milestone chưa đủ điều kiện nghiệm thu.
- E02: Thiếu tài liệu hoặc bằng chứng.
- E03: Tài liệu không đúng phiên bản yêu cầu.
- E04: Người dùng không có quyền nghiệm thu.
- E05: Kết quả kiểm tra không đạt.

#### Hậu điều kiện
- Có kết quả nghiệm thu được lưu.
- Xác định được người thực hiện nghiệm thu.
- Xác định được minh chứng và phiên bản liên quan.
- Trường hợp chưa đạt có yêu cầu xử lý tiếp.

#### Acceptance Criteria đề xuất
- AC01: Người có quyền xem được milestone.
- AC02: Có thể kiểm tra task liên quan.
- AC03: Minh chứng nghiệm thu được truy vết.
- AC04: Người không có quyền không được phê duyệt.
- AC05: Milestone chưa đạt không bị ghi nhận
  là đã nghiệm thu thành công.
- AC06: Kết quả nghiệm thu được lưu lại.

#### Ví dụ kiểm thử
Milestone: Hoàn thành chức năng quản lý task.

Dữ liệu:
- Task lập trình đã hoàn thành.
- Test case đã được thực hiện.
- Có tài liệu bàn giao đúng phiên bản.

Kết quả mong đợi:
- Người nghiệm thu kiểm tra minh chứng.
- Hệ thống lưu kết quả nghiệm thu hợp lệ.

Trường hợp thiếu minh chứng:
- Không chấp nhận nghiệm thu theo quy tắc custom.

#### Phân loại triển khai
- Odoo Native:
  + Milestone.
  + Liên kết milestone với task.
  + Theo dõi tình trạng milestone.

- Custom:
  + Biên bản nghiệm thu.
  + Người phê duyệt.
  + Kiểm tra phiên bản tài liệu.
  + Quy tắc nghiệm thu theo yêu cầu môn học.

- AI:
  + Không áp dụng trực tiếp.

#### Trạng thái xác minh
- Chưa kiểm thử trên Odoo 19 của nhóm.
- Chưa xác nhận cơ chế lưu minh chứng.
- Cần đối chiếu PRJ-FR-04 và PRJ-AC-04.


### 5.5. PRJ-MF-05: Đóng dự án và tổng hợp kết quả

#### Mục tiêu
Cho phép người quản lý kết thúc dự án khi
các điều kiện bàn giao được đáp ứng.

Hệ thống cần bảo toàn dữ liệu, tài liệu
và lịch sử thực hiện phục vụ truy vết.

#### Tác nhân
- Người quản lý dự án.
- Người có quyền phê duyệt đóng dự án.

#### Tiền điều kiện
- Dự án đã được tạo.
- Các công việc đã được kiểm tra.
- Kết quả bàn giao đã được đánh giá.

#### Dữ liệu đầu vào
- Dự án cần đóng.
- Danh sách task.
- Trạng thái milestone.
- Kết quả nghiệm thu.
- Tài liệu bàn giao.
- Danh sách vấn đề còn tồn đọng.

#### Luồng chính
1. Người quản lý mở dự án cần kết thúc.
2. Kiểm tra trạng thái các task.
3. Kiểm tra các milestone bắt buộc.
4. Kiểm tra kết quả nghiệm thu.
5. Tổng hợp công việc đã hoàn thành.
6. Tổng hợp các vấn đề còn tồn đọng.
7. Kiểm tra điều kiện đóng dự án.
8. Ghi nhận kết luận đóng dự án.
9. Lưu thông tin tổng kết.
10. Bảo toàn lịch sử để tra cứu.

#### Luồng ngoại lệ
- E01: Còn task bắt buộc chưa hoàn thành.
- E02: Milestone chưa đạt nghiệm thu.
- E03: Thiếu tài liệu bàn giao.
- E04: Người dùng không có quyền đóng dự án.
- E05: Có vấn đề tồn đọng chưa được xử lý.
- E06: Thao tác đóng dự án thất bại.

#### Hậu điều kiện
- Dự án được ghi nhận đã kết thúc hợp lệ.
- Có thông tin tổng kết.
- Dữ liệu lịch sử của dự án được bảo toàn.
- Các vấn đề còn tồn đọng được ghi nhận.

#### Acceptance Criteria đề xuất
- AC01: Chỉ người có quyền được đóng dự án.
- AC02: Điều kiện đóng dự án được kiểm tra.
- AC03: Không đóng thành công khi thiếu
  điều kiện bắt buộc.
- AC04: Dữ liệu lịch sử không bị xóa.
- AC05: Có thể tra cứu kết quả dự án.
- AC06: Có thể xác định trạng thái kết thúc.

#### Ví dụ kiểm thử
Dự án có:
- Tất cả task bắt buộc đã hoàn thành.
- Milestone đã nghiệm thu.
- Tài liệu bàn giao đầy đủ.

Kết quả mong đợi:
- Cho phép thực hiện quy trình đóng dự án.

Trường hợp còn task bắt buộc chưa hoàn thành:
- Từ chối đóng và nêu rõ lý do.

#### Phân loại triển khai
- Odoo Native:
  + Quản lý dự án và task.
  + Tra cứu dữ liệu liên quan.
  + Các khả năng lưu trữ có sẵn cần xác minh.

- Custom:
  + Quy trình đóng dự án có kiểm soát.
  + Điều kiện đóng dự án.
  + Biên bản tổng kết.
  + Quy tắc bảo toàn và truy vết lịch sử.

- AI:
  + Không áp dụng trực tiếp.

#### Trạng thái xác minh
- Chưa xác minh quy trình đóng trên Odoo 19.
- Chưa kiểm tra model và field liên quan.
- Cần đối chiếu PRJ-FR-05 và PRJ-AC-05.


### 5.6. PRJ-MF-06: AI đề xuất phân rã WBS

#### Mục tiêu
Sử dụng mô hình AI được huấn luyện để
đề xuất cấu trúc phân rã công việc WBS
dựa trên mô tả phạm vi dự án.

Kết quả phải có cấu trúc rõ ràng,
truy vết được về yêu cầu đầu vào
và được người có thẩm quyền phê duyệt.

#### Tác nhân
- Người quản lý dự án.
- Hệ thống AI nội bộ.

#### Tiền điều kiện
- Người dùng có quyền sử dụng chức năng.
- Có mô tả phạm vi dự án.
- Model và checkpoint hợp lệ đã được triển khai.
- Dịch vụ AI nội bộ hoạt động.

#### Dữ liệu đầu vào
- Mã dự án.
- Mô tả phạm vi.
- Các yêu cầu nghiệp vụ.
- Ràng buộc dự án.
- Phiên bản model.
- Thông tin người yêu cầu.

#### Luồng chính
1. Người quản lý mở dự án.
2. Chọn chức năng AI đề xuất WBS.
3. Nhập hoặc chọn mô tả phạm vi dự án.
4. Hệ thống kiểm tra dữ liệu và quyền.
5. Hệ thống gửi dữ liệu tới model nội bộ.
6. Model sinh đề xuất WBS có cấu trúc.
7. Hệ thống kiểm tra định dạng kết quả.
8. Kiểm tra cấu trúc cha - con và dependency.
9. Hiển thị đề xuất cùng thông tin truy vết.
10. Người quản lý xem và chỉnh sửa đề xuất.
11. Người quản lý phê duyệt các task cần tạo.
12. Hệ thống lưu các task được phê duyệt.

#### Luồng ngoại lệ
- E01: Thiếu mô tả phạm vi.
- E02: Người dùng không có quyền sử dụng AI.
- E03: Model hoặc checkpoint không khả dụng.
- E04: Model trả về dữ liệu sai định dạng.
- E05: WBS có quan hệ phụ thuộc vòng.
- E06: Đề xuất không truy vết được phạm vi.
- E07: Người quản lý từ chối đề xuất.

#### Hậu điều kiện
- Có đề xuất WBS được ghi nhận.
- Kết quả gắn với phiên bản model.
- Các task chỉ được tạo theo quyết định phê duyệt.
- Có thể truy vết đề xuất về dữ liệu đầu vào.

#### Acceptance Criteria đề xuất
- AC01: Model được huấn luyện và có checkpoint.
- AC02: Đề xuất WBS có cấu trúc hợp lệ.
- AC03: Các task có thể truy vết về phạm vi.
- AC04: Dependency không tạo vòng lặp.
- AC05: Người quản lý có quyền phê duyệt
  hoặc từ chối đề xuất.
- AC06: AI không tự ý tạo task chưa được duyệt.
- AC07: Có kết quả đánh giá model riêng.

#### Ví dụ kiểm thử
Đầu vào:
Xây dựng hệ thống quản lý bán hàng.

Đầu ra kỳ vọng:
- Phân tích yêu cầu.
- Thiết kế hệ thống.
- Phát triển chức năng.
- Kiểm thử.
- Bàn giao.

Các công việc có quan hệ cha - con
và liên kết về yêu cầu nguồn.

Lưu ý:
Ví dụ này chỉ minh họa cấu trúc mong đợi,
không thay thế kết quả của model được huấn luyện.

#### Phân loại triển khai
- Odoo Native:
  + Lưu dự án và task.

- Custom:
  + Giao diện yêu cầu AI.
  + Kiểm tra cấu trúc WBS.
  + Quy trình phê duyệt.
  + Lưu kết quả và thông tin truy vết.

- AI:
  + PRJ-AI-01.
  + Model đề xuất WBS được huấn luyện nội bộ.
  + Có checkpoint, baseline, ablation và metric.

#### Trạng thái xác minh
- Chưa huấn luyện model.
- Chưa có kết quả đánh giá thực tế.
- Chưa chạy kiểm thử tích hợp.
- Cần đối chiếu PRJ-FR-06 và PRJ-AC-06.


### 5.7. PRJ-MF-07: AI nhận diện rủi ro tiến độ

#### Mục tiêu
Sử dụng mô hình AI được huấn luyện để
nhận diện nguy cơ trễ tiến độ dự án
dựa trên dữ liệu snapshot.

Model đưa ra kết quả dự đoán,
nhưng không tự ý thay đổi kế hoạch dự án.

#### Tác nhân
- Người quản lý dự án.
- Hệ thống AI nội bộ.

#### Tiền điều kiện
- Dự án có dữ liệu tiến độ hợp lệ.
- Người dùng có quyền sử dụng chức năng.
- Model và checkpoint đã được triển khai.
- Có cơ chế tạo hoặc đọc snapshot dự án.

#### Dữ liệu đầu vào
- Mã dự án.
- Thời điểm snapshot.
- Danh sách task.
- Trạng thái task.
- Thời gian dự kiến.
- Deadline.
- Quan hệ dependency.
- Tiến độ và lịch sử cập nhật.
- Phiên bản model.

#### Luồng chính
1. Người quản lý mở dự án.
2. Chọn chức năng phân tích rủi ro tiến độ.
3. Hệ thống thu thập snapshot hợp lệ.
4. Kiểm tra quyền truy cập dữ liệu.
5. Kiểm tra dữ liệu thiếu hoặc bất thường.
6. Gửi dữ liệu tới model AI nội bộ.
7. Model dự đoán nguy cơ trễ tiến độ.
8. Hệ thống hiển thị điểm hoặc xác suất rủi ro.
9. Hiển thị các yếu tố ảnh hưởng được xác định.
10. Người quản lý xem xét kết quả.
11. Người quản lý quyết định biện pháp xử lý.
12. Lưu kết quả dự đoán và phiên bản model.

#### Luồng ngoại lệ
- E01: Thiếu dữ liệu snapshot.
- E02: Người dùng không có quyền truy cập.
- E03: Model không khả dụng.
- E04: Dữ liệu đầu vào không hợp lệ.
- E05: Kết quả dự đoán không hợp lệ.
- E06: Snapshot không đủ thông tin để dự đoán.

#### Hậu điều kiện
- Kết quả phân tích rủi ro được lưu.
- Có thể xác định snapshot dùng để dự đoán.
- Có thể truy vết phiên bản model.
- Kế hoạch dự án không bị AI tự ý thay đổi.

#### Acceptance Criteria đề xuất
- AC01: Model có checkpoint được huấn luyện.
- AC02: Kết quả gắn với snapshot cụ thể.
- AC03: Có thông tin nhận diện mức độ rủi ro.
- AC04: Có dữ liệu giải thích hoặc yếu tố ảnh hưởng
  theo phương pháp được nhóm lựa chọn.
- AC05: Xử lý được hoặc từ chối an toàn
  trường hợp dữ liệu thiếu.
- AC06: AI không tự động sửa deadline hoặc task.
- AC07: Có baseline, ablation và metric riêng.
- AC08: Người không có quyền không đọc được
  kết quả phân tích thuộc dự án bị hạn chế.

#### Ví dụ kiểm thử
Dữ liệu:
- Dự án có nhiều task chưa hoàn thành.
- Một số task gần đến deadline.
- Có task đang bị chặn bởi dependency.

Kết quả kỳ vọng:
- Model trả về kết quả đánh giá rủi ro.
- Kết quả gắn với snapshot và phiên bản model.
- Người quản lý quyết định cách xử lý.

Lưu ý:
Không gán trước một xác suất giả làm kết quả
của mô hình khi chưa huấn luyện và đánh giá.

#### Phân loại triển khai
- Odoo Native:
  + Dữ liệu dự án.
  + Task, deadline và dependency.
  + Theo dõi thông tin tiến độ có sẵn.

- Custom:
  + Tạo và quản lý snapshot.
  + Giao diện phân tích rủi ro.
  + Lưu kết quả dự đoán.
  + Truy vết phiên bản và kiểm tra quyền.

- AI:
  + PRJ-AI-02.
  + Model dự đoán nguy cơ trễ tiến độ.
  + Huấn luyện nội bộ và đánh giá độc lập.

#### Trạng thái xác minh
- Chưa huấn luyện model.
- Chưa đánh giá dữ liệu thực tế.
- Chưa kiểm thử tích hợp với Odoo.
- Cần đối chiếu PRJ-FR-07 và PRJ-AC-07.


## 6. Ma trận truy vết yêu cầu sơ bộ

| Main Flow | Yêu cầu liên quan | AC cần đối chiếu | Phụ trách |
|---|---|---|---|
| PRJ-MF-01 | PRJ-FR-01 | PRJ-AC-01 | TV1 |
| PRJ-MF-02 | PRJ-FR-02 | PRJ-AC-02 | TV1 |
| PRJ-MF-03 | PRJ-FR-03 | PRJ-AC-03 | TV1 |
| PRJ-MF-04 | PRJ-FR-04 | PRJ-AC-04 | TV1 |
| PRJ-MF-05 | PRJ-FR-05 | PRJ-AC-05 | TV1 |
| PRJ-MF-06 | PRJ-FR-06 | PRJ-AC-06 | TV1 + TV2 |
| PRJ-MF-07 | PRJ-FR-07 | PRJ-AC-07 | TV1 + TV2 |

Ghi chú:
- Ma trận này là bản ánh xạ sơ bộ.
- Cần xác nhận mã và nội dung trong REQUIREMENTS.md gốc.
- TV1 phụ trách phân tích và tích hợp nghiệp vụ Project.
- TV2 phụ trách huấn luyện các model AI Project.


## 7. Danh sách việc cần xác minh

- [ ] Kiểm tra phiên bản Odoo 19 đang chạy.
- [ ] Kiểm tra module Project đã được cài đặt.
- [ ] Xác nhận model và field thực tế.
- [ ] Xác nhận quyền tạo và xem dự án.
- [ ] Kiểm thử task dependency.
- [ ] Kiểm thử trạng thái công việc bị chặn.
- [ ] Kiểm thử milestone.
- [ ] Xác định cơ chế đóng dự án.
- [ ] Đối chiếu FR, MF và AC với tài liệu gốc.
- [ ] Leader review tài liệu.