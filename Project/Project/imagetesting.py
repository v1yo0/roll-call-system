from ultralytics import YOLO
from pyzbar.pyzbar import decode
import cv2
import os
import uuid

# --- Đường dẫn mô hình YOLO ---
model_path = r"D:\Projects\roll_call_system\Project\Project\my_model\my_model.pt"
model = YOLO(model_path)

# --- Ảnh đầu vào ---
image_path = r"D:\Projects\roll_call_system\uploads\the_sinh_vien_kiki.jpg"
img = cv2.imread(image_path)
if img is None:
    print("❌ Không tìm thấy ảnh:", image_path)
    exit()

# --- Dự đoán YOLO ---
results = model.predict(source=img)
boxes = results[0].boxes
result_img = results[0].plot()

# --- Duyệt qua từng vùng phát hiện ---
for box in boxes:
    x1, y1, x2, y2 = map(int, box.xyxy[0])
    roi = img[y1:y2, x1:x2]

    # Lưu vùng ảnh tạm để decode
    temp_filename = f"temp_{uuid.uuid4().hex}.png"
    cv2.imwrite(temp_filename, roi)

    # Decode barcode
    decoded_objects = decode(cv2.imread(temp_filename))
    os.remove(temp_filename)

    # Xử lý kết quả
    if decoded_objects:
        for obj in decoded_objects:
            data = obj.data.decode('utf-8')
            print("📦 Nội dung barcode:", data)

            # Vẽ khung
            cv2.rectangle(result_img, (x1, y1), (x2, y2), (0, 255, 0), 2)

            # Nền bán trong suốt phía trên khung
            overlay = result_img.copy()
            cv2.rectangle(overlay, (x1, y1 - 35), (x2, y1), (0, 0, 0), -1)
            alpha = 0.5
            cv2.addWeighted(overlay, alpha, result_img, 1 - alpha, 0, result_img)

            # Ghi text nổi bật trên nền
            cv2.putText(result_img, f"{data}", (x1 + 5, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2, cv2.LINE_AA)
    else:
        print("⚠️ Không decode được barcode trong vùng:", (x1, y1, x2, y2))

        # Vẽ khung đỏ
        cv2.rectangle(result_img, (x1, y1), (x2, y2), (0, 0, 255), 2)

        # Nền bán trong suốt cho chữ cảnh báo
        overlay = result_img.copy()
        cv2.rectangle(overlay, (x1, y1 - 35), (x2, y1), (0, 0, 0), -1)
        alpha = 0.5
        cv2.addWeighted(overlay, alpha, result_img, 1 - alpha, 0, result_img)

        # Ghi cảnh báo
        cv2.putText(result_img, "⚠️ Không đọc được", (x1 + 5, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2, cv2.LINE_AA)

# --- Hiển thị kết quả ---
cv2.imshow("YOLO + pyzbar Barcode Detection", result_img)
cv2.waitKey(0)
cv2.destroyAllWindows()
