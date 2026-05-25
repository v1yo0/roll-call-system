from ultralytics import YOLO
import cv2

# Load mô hình bạn đã train
model = YOLO(r"D:\Projects\roll_call_system\Project\Project\my_model\my_model.pt")

# 1. Dự đoán trên 1 ảnh
#results = model.predict(source=r"C:\Users\atmda\OneDrive\Desktop\ComputerVision\Project\Dataset\images\2ae5f01a-12.jpg", show=True)


# 2. Dự đoán trên webcam (camera laptop)
results = model.predict(source=0, show=True)


# Lấy ảnh kết quả (numpy array)
result_img = results[0].plot()

# Hiển thị thủ công
cv2.imshow("Result", result_img)
cv2.waitKey(0)
cv2.destroyAllWindows()