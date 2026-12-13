# HƯỚNG DẪN TRIỂN KHAI CỤM PHÂN TÁN 5 MÁY QUA ZEROTIER

**Học phần:** Cơ sở dữ liệu nâng cao (CTH574T) — Cao học K33, Đại học Cần Thơ
**Hệ thống:** Thương mại Điện tử Phân tán Đa mô hình (MySQL Group Replication + MongoDB Replica Set)

---

## 1. THÔNG TIN MẠNG NHÓM (CỐ ĐỊNH MẠNG)

Nhóm sử dụng mạng LAN ảo **ZeroTier** để 5 máy giữ **IP cố định vĩnh viễn**, không bị đổi IP khi chuyển giữa Wi-Fi nhà, 4G Hotspot và Wi-Fi trường, đồng thời có thể ghép cụm test từ xa ngay tại nhà:

* **Tên mạng ZeroTier:** `TMDT-Cluster`
* **Mã Network ID (16 ký tự):** **`8d1c312afae8219d`**
* **IP cố định của PC1 (Trưởng nhóm):** **`10.179.137.150`**
* **Địa chỉ Web Nexus Store (truy cập từ cả 5 máy):** `http://10.179.137.150:5000`
* **Mật khẩu thống nhất cho MySQL (`root` và `repl`):** **`Abc@123456`**

---

## 2. PHÂN CÔNG 5 MÁY (MỖI THÀNH VIÊN CHỈ CÀI ĐÚNG 1 CSDL)

```
                       [PC1: Trưởng nhóm]
                   IP ZeroTier: 10.179.137.150
                 Host Web (5000) + MySQL + MongoDB
                        /               \
                       /                 \
        [Cụm MySQL Group Replication]   [Cụm MongoDB Replica Set rs0]
          (Single-Primary - Paxos)        (3 Data-Bearing Nodes - Raft)
               /             \                  /             \
         [PC2: TV2]       [PC3: TV3]      [PC4: TV4]       [PC5: TV5]
        (Chỉ MySQL)      (Chỉ MySQL)     (Chỉ MongoDB)    (Chỉ MongoDB)
       10.179.137.xxx   10.179.137.xxx   10.179.137.xxx   10.179.137.xxx
```

|     Máy     | Thành viên         | Phần mềm cần cài đặt                              | Ghi chú IP ZeroTier *(điền sau khi Auth)* |
| :-----------: | :------------------- | :------------------------------------------------------ | :--------------------------------------------- |
| **PC1** | TV1 (Trưởng nhóm) | ZeroTier + MySQL 8.0 + MongoDB + Python `.venv`       | `10.179.137.150` *(đã xong)*             |
| **PC2** | TV2                  | ZeroTier + **MySQL Server 8.0**                   | `10.179.137.____`                            |
| **PC3** | TV3                  | ZeroTier + **MySQL Server 8.0**                   | `10.179.137.____`                            |
| **PC4** | TV4                  | ZeroTier + **MongoDB Community Server & Compass** | `10.179.137.____`                            |
| **PC5** | TV5                  | ZeroTier + **MongoDB Community Server & Compass** | `10.179.137.____`                            |

---

## 3. HƯỚNG DẪN CHO 4 THÀNH VIÊN (LÀM TẠI NHÀ — MẤT ~5 PHÚT)

### Bước 1: Cài đặt ZeroTier One và Join mạng nhóm (Cả 4 bạn)

1. Tải và cài **ZeroTier One** (Windows): https://www.zerotier.com/download/
2. Cài xong, bấm mũi tên **`^`** ở góc phải dưới thanh taskbar Windows -> click biểu tượng **ZeroTier** màu cam -> chọn **Join New Network...**
3. Dán mã **`8d1c312afae8219d`** -> bấm **Join** (nếu Windows hỏi *Allow PC to be discoverable* -> bấm **Yes**).
4. Nhắn vào nhóm để Trưởng nhóm bấm duyệt (**Authorize**).

### Bước 2: Cài CSDL và chạy file mở tường lửa (Theo vai trò)

Nhận thư mục **`deploy/`** từ Trưởng nhóm, giải nén ra máy rồi thực hiện:

* **Tất cả 4 máy (PC2, PC3, PC4, PC5):**

  - Click chuột phải vào **`deploy/setup_firewall.bat`** -> chọn **Run as administrator**.
* **Riêng TV2 (PC2) & TV3 (PC3) — Nhánh MySQL:**

  1. Cài **MySQL Server 8.0**, đặt mật khẩu `root` là **`Abc@123456`**.
  2. Click chuột phải vào **`deploy/enable_mysql_group_replication.bat`** -> chọn **Run as administrator**:
     - Nhập số thứ tự Node: **PC2 nhập `2`**, **PC3 nhập `3`**.
     - IP máy mình: bấm **Enter** (script tự động chọn đúng IP ZeroTier `10.179.137.xxx`).
     - Danh sách IP tất cả máy MySQL: nhập **`10.179.137.150,IP_PC2,IP_PC3`** -> bấm `Y` để xác nhận.
     - Script tự sao lưu `my.ini`, cấu hình Group Replication, mở quyền `root@'%'`, `repl@'%'` và tự restart `MySQL80`.
* **Riêng TV4 (PC4) & TV5 (PC5) — Nhánh MongoDB:**

  1. Cài **MongoDB Community Server (8.0 hoặc 9.0)** + **MongoDB Compass** (bấm Next mặc định).
  2. Click chuột phải vào **`deploy/enable_mongo_replica_set.bat`** -> chọn **Run as administrator**.
     - Script tự mở `bindIp: 0.0.0.0`, bật `replSetName: rs0` và tự restart dịch vụ `MongoDB`.

---

## 4. HƯỚNG DẪN CHO TRƯỞNG NHÓM (PC1 — GHÉP CỤM & DEMO)

Sau khi đã bấm **Authorize** cho cả 4 máy trên https://my.zerotier.com và ghi lại 4 IP ZeroTier:

### A. Ghép cụm MongoDB Replica Set (PC1, PC4, PC5)

*(PC1 hiện đã là `PRIMARY` tại `10.179.137.150:27017`)*

1. Nhấp đúp **`deploy/quan_ly_cum_mongo.bat`**.
2. Chọn **`[2] Thêm một máy mới vào cụm`** -> nhập IP ZeroTier của **PC4**, rồi lặp lại nhập IP của **PC5**.
3. Chọn **`[1] Xem trạng thái cụm`** -> xác nhận đủ 3 nút (`1 PRIMARY`, `2 SECONDARY`, tất cả `ALIVE`).
4. Chọn **`[3] Kiểm thử sao chép sang tất cả các máy`** -> chụp ảnh màn hình kết quả Replication Lag.

### B. Ghép cụm MySQL Group Replication (PC1, PC2, PC3)

1. Click chuột phải **`deploy/enable_mysql_group_replication.bat`** -> **Run as administrator**:
   - Node = `1`, IP = `10.179.137.150`, Group Seeds = `10.179.137.150,IP_PC2,IP_PC3`.
2. Nhấp đúp **`deploy/quan_ly_cum_mysql.bat`**:
   - Chọn **`[5]`** kiểm tra thông mạng LAN (Port 3306 & 33061 của PC2, PC3 phải `OPEN`).
   - Chọn **`[2]`** để Bootstrap Node 1 (PC1 lên `PRIMARY`).
   - Chọn **`[3]`** nhập **`IP_PC2,IP_PC3`** để gia nhập đồng thời PC2 và PC3.
   - Chọn **`[1]`** xác nhận cả 3 nút `MEMBER_STATE = ONLINE` -> chụp ảnh màn hình cho báo cáo.
   - Chọn **`[4]`** kiểm thử sao chép đơn hàng ACID sang PC2 và PC3 và đo MySQL Replication Lag.

### C. Khởi động Web & Đo kiểm Failover lấy số liệu Báo cáo

1. Nhấp đúp **`run_app.bat`** trên PC1 -> mở `http://10.179.137.150:5000`.
2. Đo Failover MongoDB (xuất tự động ra `tests/failover/failover_results.csv`):
   ```powershell
   .\.venv\Scripts\python.exe tests/failover/test_mongo_failover.py --nodes 10.179.137.150,IP_PC4,IP_PC5 --mode stepdown
   ```
3. Đo Failover MySQL (tắt dịch vụ `MySQL80` trên PC1 khi script yêu cầu):
   ```powershell
   .\.venv\Scripts\python.exe tests/failover/test_mysql_failover.py --nodes 10.179.137.150,IP_PC2,IP_PC3
   ```

---

## 5. LƯU Ý KHI TẮT MÁY

* **KHÔNG cần cài lại** ZeroTier, Firewall, MySQL hay MongoDB.
* Khi mở 5 máy lên:
  1. Kiểm tra ZeroTier đã xanh (tự giữ nguyên 5 IP cố định cũ).
  2. Nếu MongoDB máy nào vừa khởi động chưa kịp nhận mạng, vào Windows Services -> **Restart `MongoDB`**.
  3. Trên PC1 mở **`deploy/quan_ly_cum_mysql.bat`** -> bấm `2` rồi `3` (mất 10 giây) để bật lại cụm MySQL 3 nút.
  4. Nhấp đúp **`run_app.bat`** để mở web demo.
