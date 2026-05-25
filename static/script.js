let ALL_STUDENTS = [];
let videoStream = null;
let scanning = false;
let lastScanTime = 0;

// Toast thông báo
function toast(message, type = "success") {
  const el = document.getElementById("toast");
  if (!el) {
    alert(message);
    return;
  }
  const icon = el.querySelector(".toast-icon");
  const msg = el.querySelector(".toast-message");

  msg.textContent = message;

  if (type === "success") {
    icon.className = "toast-icon fas fa-check-circle";
    el.style.backgroundColor = "#2ecc71";
  } else {
    icon.className = "toast-icon fas fa-times-circle";
    el.style.backgroundColor = "#e74c3c";
  }

  el.classList.add("show");
  setTimeout(() => el.classList.remove("show"), 3000);
}

// Highlight sinh viên
function highlightRow(mssv) {
  const rows = document.querySelectorAll("#studentTableBody tr");
  rows.forEach(row => {
    const cell = row.querySelector("td:nth-child(2)");
    if (cell && cell.textContent.trim() === mssv) {
      row.classList.add("highlight");
      row.scrollIntoView({ behavior: "smooth", block: "center" });
      setTimeout(() => {
        row.classList.remove("highlight");
      }, 3000);
    }
  });
}

// Xử lý kết quả quét
function onScanResult(mssv, found = true) {
  const now = Date.now();
  if (now - lastScanTime < 3000) return;
  lastScanTime = now;

  if (found) {
    highlightRow(mssv);
    toast(`✅ Sinh viên ${mssv} đã điểm danh!`, "success");
  } else {
    toast(`❌ Mã sinh viên ${mssv} không tồn tại!`, "error");
  }
}

// Helper
function $(sel) { return document.querySelector(sel); }

// DOMContentLoaded
document.addEventListener("DOMContentLoaded", async () => {
  try {
    const res = await fetch("/reset_data", { method: "POST" });
    const data = await res.json();
    if (!res.ok) {
      console.error("Reset failed:", data.error);
    }
  } catch (e) {
    console.error("Reset error:", e);
  }

  $("#excelFile")?.addEventListener("change", function () {
    $("#file-name").textContent = this.files[0] ? this.files[0].name : "";
  });

  $("#uploadExcelForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      const res = await fetch("/upload_excel", { method: "POST", body: fd });
      const text = await res.text();
      toast(text, res.ok ? "success" : "error");
      if (res.ok) await refreshUI();
    } catch (err) {
      console.error(err);
      toast("❌ Lỗi khi tải lên file Excel", "error");
    }
  });

  const startBtn = $("#start-camera");
  const stopBtn = $("#stop-camera");

  startBtn?.addEventListener("click", () => {
    if (!scanning) {
      toggleCamera(true);
      startBtn.disabled = true;
      stopBtn.disabled = false;
    }
  });

  stopBtn?.addEventListener("click", () => {
    toggleCamera(false);
    startBtn.disabled = false;
    stopBtn.disabled = true;
  });

  $("#exportBtn")?.addEventListener("click", () => {
    window.location.href = "/export_full";
  });

  $("#search-input")?.addEventListener("input", applyFilter);
  $("#filter-status")?.addEventListener("change", applyFilter);

  // Thêm event cho upload ảnh
  $("#imageFile")?.addEventListener("change", function () {
    $("#image-file-name").textContent = this.files[0] ? this.files[0].name : "Chọn ảnh thẻ sinh viên";
  });

  // *** HÀM UPLOAD ẢNH ĐÃ ĐƯỢC CẬP NHẬT ***
  $("#upload-image")?.addEventListener("click", async () => {
    const imageFile = $("#imageFile").files[0];
    if (!imageFile) {
      toast("❌ Vui lòng chọn ảnh trước", "error");
      return;
    }

    const formData = new FormData();
    formData.append("image", imageFile);

    try {
      const res = await fetch("/scan", {
        method: "POST",
        body: formData
      });
      const data = await res.json();
      if (data.status === "present") {
        onScanResult(data.student_id, true);
        markAttendance(data.student_id);
      } else if (data.status === "not_found") {
        onScanResult(data.student_id, false);
      } else if (data.status === "no_barcode") {
        toast("❌ Không phát hiện barcode trong ảnh", "error");
      } else {
        toast(`❌ Lỗi: ${data.message}`, "error");
      }
    } catch (err) {
      console.error("Upload error:", err);
      toast("❌ Lỗi khi upload ảnh", "error");
    } finally {
      // <-- THÊM KHỐI LỆNH NÀY
      // Reset input file sau khi xử lý xong
      $("#imageFile").value = null;
      $("#image-file-name").textContent = "Chọn ảnh thẻ sinh viên";
    }
  });

  await refreshUI();
});

// Fetch data
async function loadStudents() {
  const res = await fetch("/get_students");
  ALL_STUDENTS = await res.json();
}

async function loadStats() {
  const res = await fetch("/get_stats");
  const s = await res.json();
  const totalEl = $("#totalCount");
  const presentEl = $("#presentCount");
  const absentEl = $("#absentCount");

  if (s.no_data) {
    totalEl.textContent = "-";
    presentEl.textContent = "-";
    absentEl.textContent = "-";
    totalEl.title = "Chưa có dữ liệu sinh viên";
    presentEl.title = "Chưa có dữ liệu sinh viên";
    absentEl.title = "Chưa có dữ liệu sinh viên";
  } else {
    totalEl.textContent = s.total ?? 0;
    presentEl.textContent = s.present ?? 0;
    absentEl.textContent = s.absent ?? 0;
    totalEl.title = "";
    presentEl.title = "";
    absentEl.title = "";
  }
}

async function refreshUI() {
  await loadStudents();
  renderStudents(ALL_STUDENTS);
  await loadStats();
}

// Render table
function renderStudents(list) {
  const tbody = $("#studentTableBody");
  if (!tbody) return;

  if (!list || list.length === 0) {
    tbody.innerHTML = `
      <tr class="empty-state">
        <td colspan="8">
          <div class="empty-content">
            <i class="fas fa-inbox"></i>
            <p>Chưa có dữ liệu sinh viên</p>
            <small>Vui lòng tải lên file Excel danh sách lớp</small>
          </div>
        </td>
      </tr>`;
    return;
  }

  tbody.innerHTML = list.map(s => {
    const isPresent = (s["Trạng thái"] || "").toLowerCase().includes("có mặt");
    const btn = isPresent
      ? `<button class="btn btn-secondary" disabled>Đã điểm danh</button>`
      : `<button class="btn btn-accent" onclick="markAttendance('${s.MSSV}')">Điểm danh</button>`;
    return `
      <tr>
        <td>${s.STT ?? ""}</td>
        <td>${s.MSSV ?? ""}</td>
        <td>${s["Họ và tên"] ?? ""}</td>
        <td>${s["Giới tính"] ?? ""}</td>
        <td>${s["Ngày sinh"] ?? ""}</td>
        <td><span class="status-badge ${isPresent ? "status-present" : "status-absent"}">
            ${s["Trạng thái"] ?? ""}
        </span></td>
        <td>${s["Thời gian"] || "-"}</td>
        <td>${btn}</td>
      </tr>
    `;
  }).join("");
}

// Filter
function applyFilter() {
  const q = ($("#search-input")?.value || "").trim().toLowerCase();
  const status = $("#filter-status")?.value || "all";

  const filtered = ALL_STUDENTS.filter(s => {
    const hay = `${s.MSSV || ""} ${s["Họ và tên"] || ""} ${s["Giới tính"] || ""} ${s["Ngày sinh"] || ""}`.toLowerCase();
    const okSearch = !q || hay.includes(q);

    const st = (s["Trạng thái"] || "").toLowerCase();
    const okStatus =
      status === "all" ||
      (status === "present" && st.includes("có mặt")) ||
      (status === "absent" && st.includes("vắng"));

    return okSearch && okStatus;
  });

  renderStudents(filtered);
}

// Điểm danh
async function markAttendance(mssv) {
  try {
    const res = await fetch("/mark_attendance", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mssv })
    });
    const data = await res.json();
    if (res.ok && data.success) {
      toast(`✅ Điểm danh MSSV ${mssv} lúc ${data.timestamp}`);
      await refreshUI();
    } else {
      toast(`❌ Lỗi: ${data.error || "Không rõ nguyên nhân"}`, "error");
    }
  } catch (e) {
    console.error(e);
    toast("❌ Lỗi mạng khi điểm danh", "error");
  }
}

// Camera control
async function toggleCamera(start = true) {
  try {
    if (start) {
      await startVideo();
      startFrameSender();
      toast("📷 Camera đã bật, sẵn sàng quét thẻ!");
    } else {
      stopFrameSender();
      stopVideo();
      toast("👋 Đã tắt camera");
    }
  } catch (e) {
    console.error(e);
    toast(`❌ Lỗi khi ${start ? "bật" : "tắt"} camera: ${e.message}`, "error");
  }
}

// Khởi động video stream
async function startVideo() {
  const video = $("#video");
  if (video.srcObject) {
    console.log("Stopping existing video stream before starting new one");
    stopVideo();
  }
  try {
    videoStream = await navigator.mediaDevices.getUserMedia({
      video: { width: 640, height: 480, facingMode: "environment" }
    });
    video.srcObject = videoStream;
    if (video.paused || video.ended) {
      await video.play();
      console.log("Camera started successfully, resolution:", {
        width: video.videoWidth,
        height: video.videoHeight
      });
    } else {
      console.log("Video already playing");
    }
  } catch (e) {
    console.error("Error accessing camera:", e);
    toast("❌ Không thể truy cập camera: " + e.message, "error");
    throw e;
  }
}

function stopVideo() {
  if (videoStream) {
    videoStream.getTracks().forEach(track => track.stop());
    videoStream = null;
    const video = $("#video");
    video.srcObject = null;
    console.log("Video stream stopped");
  }
}

// Gửi frame đến backend
let frameSenderInterval = null;

function startFrameSender() {
  if (scanning) {
    console.error("Đang quét, không thể khởi động lại");
    toast("❌ Đang quét, không thể khởi động lại", "error");
    return;
  }

  const video = $("#video");
  if (!video.srcObject || video.videoWidth === 0 || video.videoHeight === 0) {
    console.error("Video stream chưa sẵn sàng");
    toast("❌ Video stream chưa sẵn sàng, vui lòng thử lại", "error");
    return;
  }

  scanning = true;
  const canvas = document.createElement("canvas");
  const ctx = canvas.getContext("2d");

  frameSenderInterval = setInterval(() => {
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    ctx.drawImage(video, 0, 0);
    canvas.toBlob(blob => {
      const formData = new FormData();
      formData.append("image", blob, "frame.jpg");
      fetch("/scan", {
        method: "POST",
        body: formData
      })
      .then(response => response.json())
      .then(data => {
        if (data.status === "present") {
          onScanResult(data.student_id, true);
          markAttendance(data.student_id);
        } else if (data.status === "not_found") {
          onScanResult(data.student_id, false);
        } else if (data.status === "no_barcode") {
          // Không làm gì cả, cứ quét tiếp
        } else {
          toast(`❌ Lỗi: ${data.message}`, "error");
        }
      })
      .catch(err => {
        console.error("Fetch error:", err);
        toast("❌ Lỗi kết nối server", "error");
      });
    }, "image/jpeg", 0.8);
  }, 1000); // Gửi mỗi 1 giây
}

function stopFrameSender() {
  scanning = false;
  if (frameSenderInterval) {
    clearInterval(frameSenderInterval);
    frameSenderInterval = null;
    console.log("Frame sender stopped");
  }
}