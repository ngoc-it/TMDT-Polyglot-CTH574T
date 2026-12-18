# KỊCH BẢN HỌP NHÓM CHẠY THỬ 5 MÁY ONLINE & THU THẬP KẾT QUẢ BÁO CÁO
**Thời lượng dự kiến:** 20 phút (khi cả 5 thành viên cùng bật máy tính)
**Mục tiêu buổi họp:** Xác thực 5/5 máy hoạt động cùng lúc, chụp đủ bộ ảnh minh chứng thực tế, đo 2 chỉ số Failover tự động và cập nhật bảng số liệu hoàn chỉnh cho Báo cáo Word & Slide.

---

## CHUẨN BỊ TRƯỚC GIỜ HỌP (5 PHÚT)

Mỗi thành viên kiểm tra nhanh trên máy mình trước khi vào cuộc gọi:

| Thành viên | Máy | Kiểm tra bắt buộc trước khi bắt đầu |
| :--- | :---: | :--- |
| **Kim Ngọc** | **PC1** (`10.179.137.150`) | Bật ZeroTier (`TMDT-Cluster`); kiểm tra dịch vụ `MySQL80` và `MongoDB` đang chạy; mở web IBookStore (`run_app.bat`). |
| **Quốc Huy** | **PC2** (`10.179.137.14`) | Bật ZeroTier; kiểm tra dịch vụ `MySQL80` đang chạy; mở sẵn trình duyệt và MySQL Workbench. |
| **Minh Đức** | **PC3** (`10.179.137.70`) | Bật ZeroTier; kiểm tra dịch vụ `MySQL80` đang chạy; mở sẵn MySQL Workbench. |
| **Cẩm Ký** | **PC4** (`10.179.137.99`) | Bật ZeroTier; kiểm tra dịch vụ `MongoDB` (bản 9.0) đang chạy; chuẩn bị sẵn 1 ảnh bất kỳ để test đánh giá sách. |
| **Tấn Lộc** | **PC5** (`10.179.137.231`) | Bật ZeroTier; kiểm tra dịch vụ `MongoDB` (bản 9.0) đang chạy; mở sẵn MongoDB Compass (chuỗi `mongodb://localhost:27017/?directConnection=true&readPreference=secondaryPreferred`). |

---

## GIAI ĐOẠN 1: KẾT NỐI ĐỦ 5/5 MÁY & CHỤP ẢNH HẠ TẦNG (Phút 1 – 4)

1. **Kim Ngọc (PC1):**
   - Kiểm tra cả 3 máy MySQL (`PC1, PC2, PC3`) đã `ONLINE` trong Group Replication.
   - Ghép lại đủ 3 máy MongoDB (`PC1, PC4, PC5`) vào cụm Replica Set `rs0` (nếu PC4/PC5 đang ở trạng thái chờ `STANDBY`).
2. **Chụp 2 ảnh minh chứng hạ tầng:**
   - **Ảnh 1 (`Hinh_1.2_ZeroTier`):** Kim Ngọc mở trang `my.zerotier.com` chụp danh sách đủ **5 thiết bị `Authorized`** với 5 IP khác nhau.
   - **Ảnh 2 (`Hinh_3.2_GiamSat5May`):** Kim Ngọc mở `http://localhost:5000/admin/clustermonitor` (đăng nhập `admin / 123`) chụp màn hình hiển thị **5/5 máy đèn Xanh `ONLINE`**, bảng MySQL đủ **3/3 `ONLINE`** và bảng MongoDB đủ **3/3 `HEALTHY (1.0)`**.

---

## GIAI ĐOẠN 2: THỰC NGHIỆM ĐỒNG BỘ ĐA MÔ HÌNH TRỰC TIẾP (Phút 5 – 9)

### Kịch bản 2A — Kiểm chứng đồng bộ MySQL (Đặt hàng ACID)
1. **Quốc Huy (PC2):** Mở trình duyệt vào `http://10.179.137.150:5000`, đăng nhập tài khoản khách (`nguyenvana` / `123`), thêm 1 cuốn sách vào giỏ và bấm **Đặt hàng**.
2. **Minh Đức (PC3):** Ngay sau khi Quốc Huy đặt xong, mở MySQL Workbench trên máy PC3 chạy 2 câu lệnh:
   ```sql
   SELECT MEMBER_HOST, MEMBER_PORT, MEMBER_STATE, MEMBER_ROLE
   FROM performance_schema.replication_group_members;

   SELECT Id, OrderCode, CustomerName, TotalMoney, CreatedDate
   FROM ecommerce_db.Orders ORDER BY Id DESC LIMIT 5;
   ```
   - **Ảnh 3 (`Hinh_DongBo_MySQL_PC3`):** Minh Đức chụp màn hình chứng minh 3 nút `ONLINE` và đơn hàng Quốc Huy vừa đặt đã tự động đồng bộ sang PC3.

### Kịch bản 2B — Kiểm chứng đồng bộ MongoDB (Đánh giá kèm ảnh thật)
1. **Cẩm Ký (PC4):** Mở `http://10.179.137.150:5000/Home/Detail/1`, kéo xuống mục Đánh giá, chọn 5 sao, viết nhận xét và **chọn 1 tệp ảnh từ máy tính** rồi bấm **Gửi đánh giá**.
2. **Kim Ngọc (PC1):** F5 trang chi tiết sách $\rightarrow$ **Chụp Ảnh 4 (`Hinh_3.1_ChiTietSach_Polyglot`)** hiển thị đầy đủ thông tin sách (MySQL) và bài đánh giá kèm ảnh vừa đăng (MongoDB).
3. **Tấn Lộc (PC5):** Mở MongoDB Compass trên máy PC5, chọn `ecommerce_nosql` $\rightarrow$ `book_reviews` $\rightarrow$ bấm nút **Refresh** $\rightarrow$ **Chụp Ảnh 5 (`Hinh_DongBo_Mongo_PC5`)** chứng minh bài đánh giá và mảng `Images[]` đã tự động sao chép sang PC5.

---

## GIAI ĐOẠN 3: ĐO CHỊU LỖI TỰ ĐỘNG (FAILOVER) TRÊN CẢ 2 CỤM (Phút 10 – 15)

*(Lưu ý: Chỉ chạy bước này khi cả 3 nút của cụm đó đều đang `ONLINE / HEALTHY`)*

### Kịch bản 3A — Đo Failover Cụm MySQL Group Replication (PC1 + PC2 + PC3)
1. **Kim Ngọc (PC1)** mở PowerShell tại thư mục dự án và chạy đúng 1 lệnh tự động:
   ```powershell
   .\.venv\Scripts\python.exe tests/failover/test_mysql_failover.py --nodes 10.179.137.150,10.179.137.14,10.179.137.70 --auto
   ```
2. Script sẽ tự động: ghi đơn kiểm chứng `FO_PRE` $\rightarrow$ ngắt Primary PC1 $\rightarrow$ bấm giờ PC2/PC3 bầu Primary mới $\rightarrow$ kiểm tra không mất dữ liệu (`RPO = 0`) $\rightarrow$ ghi đơn mới lên Primary mới $\rightarrow$ đưa PC1 quay lại cụm và trả lại quyền Primary cho PC1.
3. **Chụp Ảnh 6a (`Hinh_3.3a_Failover_MySQL`)** và ghi lại 2 thông số:
   - Nút Primary mới được bầu: `[PC2 hay PC3]`
   - Thời gian chuyển đổi: `[... ms]`

### Kịch bản 3B — Đo Failover Cụm MongoDB Replica Set `rs0` (PC1 + PC4 + PC5)
1. **Kim Ngọc (PC1)** chạy lệnh đo:
   ```powershell
   .\.venv\Scripts\python.exe tests/failover/test_mongo_failover.py
   ```
2. Khi màn hình báo bắt đầu theo dõi, **Kim Ngọc** mở *Services* (hoặc PowerShell Admin) bấm **Stop** dịch vụ `MongoDB` trên PC1 (`Stop-Service MongoDB`).
3. Chờ khoảng 10–12 giây để PC4 và PC5 bầu xong Primary mới và script in kết quả `RPO = 0` + ghi mới thành công.
4. **Chụp Ảnh 6b (`Hinh_3.3b_Failover_MongoDB`)** và ghi lại 2 thông số:
   - Nút Primary mới được bầu: `[PC4 hay PC5]`
   - Thời gian chuyển đổi: `[... ms]`
5. Bật lại dịch vụ MongoDB trên PC1 (`Start-Service MongoDB`) — PC1 sẽ tự đồng bộ lại và tự nhận lại quyền Primary (do có `priority = 2`).

---

## GIAI ĐOẠN 4: ĐO LẠI BENCHMARK ĐỦ 5 MÁY (Phút 16 – 18)

**Kim Ngọc (PC1)** chạy lại lệnh đo hiệu năng tổng hợp (mất khoảng 30–40 giây) để cập nhật bảng đo đầy đủ cả PC2, PC3, PC4 và PC5:
```powershell
.\.venv\Scripts\python.exe -u tests/benchmark/benchmark_cluster.py
```
Kết quả tự động lưu vào bảng số liệu `benchmark_results.csv` để Tấn Lộc cập nhật biểu đồ cột cho Chương 3.2 Báo cáo và Slide 8.

---

## GIAI ĐOẠN 5: TỔNG HỢP KẾT QUẢ ĐƯA VÀO BÁO CÁO & SLIDE (Phút 19 – 20)

Mọi người gửi toàn bộ ảnh chụp vào nhóm chat theo bảng kiểm sau để hoàn thiện bản Word/PDF cuối cùng:

| STT | Tên ảnh minh chứng | Người chụp | Vị trí chèn trong Báo cáo (3 Chương) |
| :-: | :--- | :--- | :--- |
| 1 | `Hinh_1.2_ZeroTier` (5 máy Authorized) | Kim Ngọc | Chương 1 — Mục 1.2 |
| 2 | `Hinh_1.3_ERD_MySQL` (Reverse Engineer / Draw.io) | Minh Đức | Chương 1 — Mục 1.3 |
| 3 | `Hinh_3.1_ChiTietSach_Polyglot` (Sách + Đánh giá ảnh) | Kim Ngọc | Chương 3 — Mục 3.1 |
| 4 | `Hinh_3.2_GiamSat5May` (5/5 đèn Xanh ONLINE) | Kim Ngọc | Chương 3 — Mục 3.1 |
| 5 | `Hinh_DongBo_MySQL_PC3` & `Hinh_DongBo_Mongo_PC5` | Minh Đức & Tấn Lộc | Chương 2 — Mục 2.2 & 2.3 |
| 6 | `Hinh_3.3a_Failover_MySQL` & `Hinh_3.3b_Failover_MongoDB` | Kim Ngọc | Chương 3 — Mục 3.3 *(kèm 2 số ms vào Bảng 3.3 & Slide 10)* |
