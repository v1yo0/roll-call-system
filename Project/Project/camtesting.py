from ultralytics import YOLO
import cv2
from pyzbar.pyzbar import decode

# Load mô hình YOLO đã train
model = YOLO(r"D:\Projects\roll_call_system\Project\Project\my_model\my_model.pt")

# Mở webcam
cap = cv2.VideoCapture(0)

while True:
    ret, frame = cap.read()
    if not ret:
        break

    # Dự đoán trên từng frame từ webcam
    results = model(frame)

    # Vẽ bounding box YOLO
    annotated_frame = results[0].plot()

    # Giải mã barcode trong frame
    decoded_objects = decode(frame)
    for obj in decoded_objects:
        data = obj.data.decode("utf-8")
        (x, y, w, h) = obj.rect
        cv2.putText(annotated_frame, f"Barcode: {data}", (x, y - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.rectangle(annotated_frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

        print("Nội dung barcode:", data)

    # Hiển thị kết quả
    cv2.imshow("YOLO Barcode Detection", annotated_frame)

    # Bấm 'q' để thoát
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
