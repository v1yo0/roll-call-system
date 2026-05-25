from flask import Flask, request, jsonify, send_file, render_template
import pandas as pd
import sqlite3
import os
from datetime import datetime
import cv2
import numpy as np
# import imutils # Không cần thiết
from ultralytics import YOLO
from pyzbar.pyzbar import decode

app = Flask(__name__)

DB_FILE = "data/attendance.db"
student_data = []
original_excel = "original.xls"

# Khởi tạo YOLO
CONF_THRESH = 0.5
model_path = "my_model.pt"
model = YOLO(model_path)
last_id = None

# Khởi tạo database
def init_db():
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                mssv TEXT PRIMARY KEY,
                timestamp TEXT
            )
        """)
        conn.commit()

init_db()

# Helpers
def get_attended_mssv():
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT mssv FROM attendance")
        rows = cursor.fetchall()
    return {row[0] for row in rows}

def get_absent_students():
    attended_mssv = get_attended_mssv()
    return [s for s in student_data if s["MSSV"] not in attended_mssv]

# Routes
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/upload_excel", methods=["POST"])
def upload_excel():
    global student_data, original_excel
    if "excel_file" not in request.files:
        return "❌ Vui lòng chọn file Excel", 400
    file = request.files["excel_file"]
    if not file.filename.endswith((".xls", ".xlsx")):
        return "❌ File phải có định dạng .xls hoặc .xlsx", 400
    original_excel = "original.xls"
    file.save(original_excel)

    try:
        df = pd.read_excel(original_excel, engine="xlrd", header=12)
        df.columns = ["STT", "MSSV", "Ho_dem", "Ten", "Gioi_tinh", "Ngay_sinh"] + \
                     [f"Col{i}" for i in range(6, len(df.columns))]

        student_data = []
        for _, row in df.iterrows():
            try:
                ngay_sinh = row["Ngay_sinh"]
                if pd.notna(ngay_sinh):
                    ngay_sinh = pd.to_datetime(ngay_sinh).strftime("%d/%m/%Y")
                else:
                    ngay_sinh = ""
            except Exception:
                ngay_sinh = ""

            student_data.append({
                "STT": int(row["STT"]),
                "MSSV": str(row["MSSV"]).strip(),
                "Ho_dem": str(row["Ho_dem"]).strip(),
                "Ten": str(row["Ten"]).strip(),
                "Gioi_tinh": str(row["Gioi_tinh"]).strip(),
                "Ngay_sinh": ngay_sinh,
                "Trang_thai": "Vắng",
                "Thoi_gian": "",
            })

        return "✅ File Excel đã được tải lên thành công!"
    except Exception as e:
        return f"❌ Lỗi khi xử lý file Excel: {str(e)}", 500

@app.route("/get_students")
def get_students():
    attended = get_attended_mssv()
    data = []
    for idx, s in enumerate(student_data, start=1):
        status = "Có mặt" if s["MSSV"] in attended else "Vắng mặt"
        timestamp = None
        if status == "Có mặt":
            with sqlite3.connect(DB_FILE) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT timestamp FROM attendance WHERE mssv=?", (s["MSSV"],))
                row = cursor.fetchone()
                timestamp = datetime.strptime(row[0], "%Y-%m-%d %H:%M:%S").strftime("%d/%m/%Y %H:%M:%S") if row else ""

        data.append({
            "STT": idx,
            "MSSV": s["MSSV"],
            "Họ và tên": f"{s['Ho_dem']} {s['Ten']}",
            "Giới tính": s["Gioi_tinh"],
            "Ngày sinh": s["Ngay_sinh"],
            "Trạng thái": status,
            "Thời gian": timestamp if timestamp else ""
        })

    return jsonify(data)

@app.route("/mark_attendance", methods=["POST"])
def mark_attendance():
    mssv = request.json.get("mssv")
    if not mssv:
        return jsonify({"error": "Thiếu MSSV"}), 400

    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT OR REPLACE INTO attendance (mssv, timestamp) VALUES (?, ?)",
                (mssv, now_iso)
            )
            conn.commit()

        display_time = datetime.strptime(now_iso, "%Y-%m-%d %H:%M:%S").strftime("%d/%m/%Y %H:%M:%S")
        return jsonify({"success": True, "timestamp": display_time})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/get_stats")
def get_stats():
    if not student_data:
        return jsonify({"total": 0, "present": 0, "absent": 0, "no_data": True})
    
    attended = get_attended_mssv()
    total = len(student_data)
    present = len(attended)
    absent = total - present
    return jsonify({"total": total, "present": present, "absent": absent, "no_data": False})

@app.route("/export_full")
def export_full():
    attended = get_attended_mssv()
    records = []

    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        for s in student_data:
            cursor.execute("SELECT timestamp FROM attendance WHERE mssv=?", (s["MSSV"],))
            row = cursor.fetchone()
            status = "Có mặt" if s["MSSV"] in attended else "Vắng mặt"
            timestamp = ""
            if row and row[0]:
                timestamp = datetime.strptime(row[0], "%Y-%m-%d %H:%M:%S").strftime("%d/%m/%Y %H:%M:%S")

            records.append({
                "MSSV": s["MSSV"],
                "Họ và tên": f"{s['Ho_dem']} {s['Ten']}",
                "Giới tính": s["Gioi_tinh"],
                "Ngày sinh": s["Ngay_sinh"],
                "Trạng thái": status,
                "Thời gian điểm danh": timestamp
            })

    df = pd.DataFrame(records)
    output_file = "danh_sach_diem_danh.xlsx"
    df.to_excel(output_file, index=False)
    return send_file(output_file, as_attachment=True)

@app.route("/reset_data", methods=["POST"])
def reset_data():
    global student_data, original_excel
    try:
        student_data = []
        if os.path.exists(original_excel):
            os.remove(original_excel)
        with sqlite3.connect(DB_FILE) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM attendance")
            conn.commit()
        return jsonify({"success": True, "message": "Dữ liệu đã được reset"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/scan", methods=["POST"])
def scan_barcode():
    global last_id
    try:
        file = request.files["image"]
        npimg = np.frombuffer(file.read(), np.uint8)
        frame = cv2.imdecode(npimg, cv2.IMREAD_COLOR)
        frame = cv2.resize(frame, (640, 480))
        results = model.predict(source=frame)
        boxes = results[0].boxes
        
        for box in boxes:
            conf = float(box.conf[0])
            if conf < CONF_THRESH:
                continue
                
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            roi = frame[y1:y2, x1:x2]
            
            if roi.size == 0:
                continue
            decoded_objects = decode(roi)
            
            if decoded_objects:
                for obj in decoded_objects:
                    text = obj.data.decode('utf-8').strip()
                    
                    if text and text != last_id:
                        last_id = text
                        found = any(s["MSSV"] == text for s in student_data)
                        
                        student_name = ""
                        if found:
                            student_name = next(f"{s['Ho_dem']} {s['Ten']}" for s in student_data if s["MSSV"] == text)
                        return jsonify({
                            "status": "present" if found else "not_found",
                            "student_id": text,
                            "name": student_name
                        })

        return jsonify({"status": "no_barcode"})
    
    except Exception as e:
        print(f"!!! Lỗi nghiêm trọng trong /scan: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True)