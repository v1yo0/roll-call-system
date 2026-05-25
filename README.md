# Hệ thống điểm danh bằng mã vạch thẻ sinh viên

Ứng dụng Flask cho phép:

- Tải danh sách sinh viên từ Excel (.xls) và lưu vào bộ nhớ.
- Lưu trạng thái điểm danh vào SQLite.
- Quét ảnh thẻ sinh viên, phát hiện vùng mã vạch (YOLO) và giải mã barcode (pyzbar) để đối chiếu MSSV.
- Xuất báo cáo điểm danh ra Excel (.xlsx).

## 1) Kiến trúc nhanh

- Backend: Flask (app.py).
- Lưu trữ: SQLite (data/attendance.db).
- Xử lý file: pandas (đọc .xls), openpyxl (ghi .xlsx).
- Thị giác máy tính:
  - YOLO (ultralytics) phát hiện vùng barcode trên ảnh.
  - pyzbar giải mã barcode trong vùng được cắt ra.

Endpoints chính:

- GET /                   → Trang giao diện đơn giản.
- POST /upload_excel      → Tải file Excel danh sách SV (.xls).
- GET  /get_students      → Trả JSON danh sách + trạng thái.
- POST /mark_attendance   → Ghi điểm danh theo MSSV.
- GET  /get_stats         → Thống kê số lượng.
- GET  /export_full       → Tải báo cáo điểm danh (.xlsx).
- POST /reset_data        → Xóa dữ liệu.
- POST /scan              → Nhận ảnh, phát hiện/giải mã barcode, trả MSSV.

## 2) Yêu cầu hệ thống

- Windows 64-bit, Python 3.9–3.11 (khuyến nghị dùng Conda).
- Môi trường mạng để cài gói.
- Tệp mô hình YOLO: my_model.pt (đặt cạnh app.py).

Lưu ý Excel:

- File .xls với header ở dòng 13 (tức header=12 trong pandas).
- Cột tối thiểu: STT, MSSV, Ho_dem, Ten, Gioi_tinh, Ngay_sinh.
- ![1764263856952](image/README/1764263856952.png)

## 3) Cài đặt

Tạo môi trường (Conda, Windows) hoặc không:

```powershell
conda create -n roll_call_system python=3.10 -y
conda activate roll_call_system
```

Cài gói Python. Do cần đọc .xls bằng pandas + xlrd cũ:

```powershell
pip install -r requirements.txt
```

## 4) Chạy ứng dụng

```powershell
python app.py
```

Mặc định chạy tại http://127.0.0.1:5000/

## 5) Sử dụng

### 1. Tải danh sách sinh viên (.xls)

   - Trên giao diện trang chủ, tại khu vực **“Tải danh sách”**, nhấn **Chọn file**.
   - Chọn file `.xls` theo mẫu nhà trường.
   - ![Chọn file Excel mẫu](image/README/1.jpg)
   - Nhấn **Tải lên**.
   - Ứng dụng đọc dữ liệu bắt đầu từ dòng 13 (`header=12`), các cột sẽ được map: **STT, MSSV, Ho_dem, Ten, Gioi_tinh, Ngay_sinh**.
   - Danh sách sinh viên sẽ được hiển thị ngay bên dưới, gồm các cột: **MSSV, Họ tên, Giới tính, Ngày sinh, Trạng thái**.

### 2. Quét thẻ sinh viên để điểm danh

**Có 3 cách để điểm danh:**

   - **Cách 1: Dùng camera trực tiếp**
     - Tại phần “Quét thẻ sinh viên”, nhấn **Bật camera**.
     - Đưa thẻ sinh viên vào khung camera để hệ thống nhận dạng barcode.
     - Nếu nhận diện được, trạng thái sinh viên sẽ tự động chuyển thành **Có mặt**.
  - ![Ảnh camara trực tiếp](image/README/10.jpg)

   - **Cách 2: Tải ảnh thẻ sinh viên**
     - Nhấn **Chọn ảnh**
     - Chọn ảnh thẻ có barcode
     - Nhấn **Upload** để quét
     - Hệ thống tự đọc barcode và điểm danh.
  - ![Tải ảnh thẻ](image/README/9.jpg)

   - **Cách 3: Điểm danh thủ công trên Web** (trường hợp quên thẻ hoặc thẻ hư):
     - Tại mỗi dòng sinh viên có thể nhấn nút **Điểm danh** để:
       - Ghi trạng thái **“Có mặt”**
       - Ghi thời gian hiện tại (`dd/MM/yyyy HH:mm:ss`)
    - ![Điểm danh thủ công](image/README/8.jpg)

### 3. Xem danh sách sinh viên

   - Sau khi upload Excel, danh sách sinh viên hiển thị ở phần **“Danh sách điểm danh”**, gồm:
     - MSSV
     - Họ tên
     - Giới tính
     - Ngày sinh
     - Trạng thái (**Có mặt** / **Vắng mặt**)
     - Thời gian điểm danh
   - ![Danh sách sinh viên](image/README/2.jpg)
   - Khi có người được quét thành công, hệ thống cập nhật **real-time**.

### 4. Xem thống kê điểm danh

   - Khu vực **“Thống kê”** ở cuối trang cho biết:
     - Tổng số sinh viên
     - Số đã điểm danh
     - Số vắng
   - ![Thống kê điểm danh](image/README/3.jpg)

### 5. Quản lý, Tìm kiếm và Lọc danh sách

   - **Ô tìm kiếm:** Nhập tên, mã số sinh viên, giới tính, ngày sinh để tìm nhanh một người cụ thể.

     ![Giao diện ô tìm kiếm](image/README/7.jpg)

   - **Bộ lọc trạng thái:** Sử dụng menu thả xuống để hiển thị danh sách theo tiêu chí **“Có mặt”** hoặc **“Vắng mặt”**.

     Lọc danh sách sinh viên vắng mặt:
     
     ![Lọc danh sách vắng mặt](image/README/5.jpg)

     Lọc danh sách sinh viên có mặt:
     
     ![Lọc danh sách có mặt](image/README/6.jpg)

### 6. Xuất báo cáo điểm danh (.xlsx)

   - Nhấn **Xuất Excel**, hệ thống sẽ tạo file:

     ```
     danh_sach_diem_danh.xlsx
     ```

   - **File bao gồm các cột:**
     - MSSV
     - Họ tên
     - Giới tính
     - Ngày sinh
     - Trạng thái
     - Thời gian điểm danh
  - ![File báo cáo](image/README/4.jpg)

## 6) Ghi chú quan trọng

- Chỉ nên upload .xls khi đang dùng pandas==2.3.3+ xlrd==2.0.2
- Nếu muốn hỗ trợ .xlsx, cần sửa app.py để đọc bằng engine="openpyxl".
- pyzbar trên Windows bắt buộc có libzbar-64.dll và libiconv.dll. Nếu lỗi “Could not find module 'libzbar-64.dll'”:
  - Kiểm tra lại vị trí DLL, đúng kiến trúc (64-bit) và thêm os.add_dll_directory nếu cần.
- Thư mục data phải tồn tại trước khi chạy để SQLite tạo file DB.
- Route /start_camera không có trong app.py. Nếu frontend gọi route đó sẽ nhận 404.

## 7) Kiểm thử nhanh

- Sau khi Upload Excel:
  ```powershell
  curl http://127.0.0.1:5000/get_stats
  curl http://127.0.0.1:5000/get_students
  ```
- Quét ảnh:
  ```powershell
  curl -F "image=@D:\test\card.jpg" http://127.0.0.1:5000/scan
  ```

## 8) Cấu hình

- CONF_THRESH trong app.py: ngưỡng tin cậy của YOLO khi xác định vùng barcode.
- my_model.pt: mô hình YOLO tùy biến để phát hiện barcode. Nếu chưa có, có thể dùng ảnh cắt tay vùng barcode và gọi thẳng pyzbar.decode lên toàn ảnh (chất lượng có thể kém hơn).

---

Mọi thắc mắc khi cài gói, lỗi đọc Excel (.xls) hay lỗi DLL của pyzbar/ZBar, hãy kiểm tra lại “Ghi chú quan trọng” và phần cài đặDLL.

## 9) Video demo

![Demo](demo.gif)
