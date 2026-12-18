# NỘI DUNG SLIDE THUYẾT TRÌNH (10–12 PHÚT)

**Học phần:** Cơ sở dữ liệu nâng cao (CTH574T) — Cao học K33, Đại học Cần Thơ
**Tổng số slide:** 12 slide (chuẩn 10–12 phút thuyết trình + Demo)

---

## SLIDE 1: TRANG BÌA (0.5 phút)

**Tiêu đề:**
HỆ THỐNG THƯƠNG MẠI ĐIỆN TỬ PHÂN TÁN ĐA MÔ HÌNH (IBOOKSTORE)
*MySQL Group Replication + MongoDB Replica Set*

**Nội dung trên slide:**

- **Học phần:** Cơ sở dữ liệu nâng cao (CTH574T)
- **Giảng viên hướng dẫn:** `[Điền tên Giảng viên]`
- **Nhóm thực hiện (5 thành viên — 5 máy tính độc lập):**
  - **Kim Ngọc** (Trưởng nhóm) — PC1 (`10.179.137.150`): Web ASP.NET Core 8 + MySQL Primary + MongoDB Primary
  - **Quốc Huy** — PC2 (`10.179.137.14`): MySQL Group Replication (Secondary)
  - **Minh Đức** — PC3 (`10.179.137.70`): MySQL Group Replication (Secondary)
  - **Cẩm Ký** — PC4 (`10.179.137.99`): MongoDB Replica Set `rs0` (Secondary)
  - **Tấn Lộc** — PC5 (`10.179.137.231`): MongoDB Replica Set `rs0` (Secondary)

---

## SLIDE 2: ĐẶT VẤN ĐỀ & TẠI SAO CHỌN POLYGLOT PERSISTENCE (1 phút)

**Tiêu đề:** Bài toán Thương mại điện tử & Tiêu chí phân chia CSDL

**Nội dung trên slide:**

- **Vấn đề của 1 CSDL đơn nút truyền thống:**
  - Điểm lỗi đơn (SPOF): 1 máy sập $\rightarrow$ tê liệt toàn bộ website.
  - Cứng nhắc lược đồ khi lưu đánh giá nhiều ảnh, phản hồi đa cấp, tin tức HTML.
  - Xung đột tải đọc (xem đánh giá/tin tức) với tải ghi giao dịch (đặt hàng/thanh toán).
- **Giải pháp — Polyglot Persistence (4 tiêu chí phân chia):**
  1. **Giao dịch:** ACID nghiêm ngặt (MySQL) vs Eventual Consistency (MongoDB).
  2. **Cấu trúc:** Quan hệ chặt có khóa ngoại (MySQL) vs Phi cấu trúc/JSON linh hoạt (MongoDB).
  3. **Tải Đọc/Ghi:** OLTP có khóa dòng (MySQL) vs Read-heavy & Aggregation (MongoDB).
  4. **Cô lập lỗi:** Tách 2 cụm độc lập — MongoDB bảo trì vẫn đặt hàng & thanh toán được.

---

## SLIDE 3: KIẾN TRÚC PHÂN TÁN 5 MÁY VẬT LÝ QUA ZEROTIER (1 phút)

**Tiêu đề:** Kiến trúc Hệ thống Phân tán Hỗn hợp (5 nút độc lập)

**Nội dung trên slide:**

- **Mô hình phân tán hỗn hợp:**
  - **Phân đoạn dọc đa mô hình (giữa 2 cụm):** Tách dữ liệu giao dịch sang MySQL và dữ liệu phi cấu trúc sang MongoDB.
  - **Nhân bản toàn phần (trong từng cụm):** Mỗi cụm gồm **3 nút Quorum** sao chép 100% dữ liệu để chịu lỗi Failover.
- **Hạ tầng triển khai thực tế:** 5 laptop cá nhân kết nối qua mạng riêng ảo **ZeroTier (`10.179.137.0/24`)**:
  - **Cụm MySQL 8.0 Group Replication (Paxos — cổng `3306 / 33061`):** `PC1 (Primary)` + `PC2` + `PC3`.
  - **Cụm MongoDB 9.0 Replica Set `rs0` (Raft — cổng `27017`):** `PC1 (Primary)` + `PC4` + `PC5`.
  - **Ứng dụng Web:** `IBookStore` (ASP.NET Core 8 MVC — cổng `5000` trên PC1).
- *Hình minh họa:* Sơ đồ kiến trúc 5 máy + Ảnh ZeroTier Central (`5 máy Authorized`).

---

## SLIDE 4: THIẾT KẾ CSDL QUAN HỆ — MYSQL GROUP REPLICATION (1 phút)

**Tiêu đề:** CSDL Quan hệ `ecommerce_db` (10 bảng InnoDB, 8 Khóa ngoại)

**Nội dung trên slide:**

- **Phạm vi dữ liệu:** Đảm nhiệm toàn bộ chuỗi giao dịch đơn hàng, tồn kho và thanh toán:
  - Danh mục & Sản phẩm: `Categories`, `Books` (tồn kho `Quantity`, đã bán `SoldQuantity`).
  - Khách hàng & Mua sắm: `Users`, `Carts`, `Vouchers`, `Deliveries`.
  - Giao dịch ACID: `Orders`, `OrderDetails`, `Payments` (`DECIMAL(12,2)`, `UNIQUE TransactionCode`).
  - Đồng bộ liên CSDL: `OutboxEvents` (`Status`, `Payload JSON`).
- **Kỹ thuật CSDL nâng cao áp dụng:**
  - `ENGINE=InnoDB` + bắt buộc `PRIMARY KEY` trên 10/10 bảng (chuẩn Group Replication).
  - Khóa mức dòng **`SELECT ... FOR UPDATE`** chống bán âm tồn kho khi nhiều máy đặt cùng lúc.
  - Chỉ mục tổ hợp (*Composite Index*) tối ưu truy vấn đọc (`0.18 ms` cục bộ).
- *Hình minh họa:* EER Diagram xuất từ MySQL Workbench (`10 bảng, 8 khóa ngoại`).

---

## SLIDE 5: THIẾT KẾ CSDL TÀI LIỆU — MONGODB REPLICA SET `rs0` (1 phút)

**Tiêu đề:** CSDL Phi cấu trúc `ecommerce_nosql` (5 Collections)

**Nội dung trên slide:**

- **5 Collections phục vụ dữ liệu người dùng & đọc nhanh:**
  1. `book_reviews`: Đánh giá sản phẩm, mảng hình ảnh tải lên thật (`Images[]`) và phản hồi lồng nhau (`Replies[]`).
  2. `book_catalog_view`: Bản đọc nhanh tổng hợp lượt bán nhận từ MySQL Outbox.
  3. `news`: Bài viết tin tức, nội dung văn bản/HTML dài.
  4. `contacts`: Phản hồi, góp ý và yêu cầu hỗ trợ của khách hàng.
  5. `_counters`: Bộ đếm nguyên tử (`$inc`) sinh khóa `_id` không trùng lặp.
- **Liên kết đa mô hình:** Dùng khóa tham chiếu logic `BookId` và `UserId` nối với MySQL (không cần `JOIN` nhiều bảng).
- **Tối ưu truy vấn:** Index `{ BookId: 1, Status: 1, CreatedDate: -1 }` + Aggregation Pipeline (`$match` trước `$group`).
- *Hình minh họa:* JSON mẫu của 1 document `book_reviews` có mảng `Images[]` và `Replies[]`.

---

## SLIDE 6: ĐỒNG BỘ LIÊN MÔ HÌNH & TRUY VẤN KẾT HỢP (1 phút)

**Tiêu đề:** Cơ chế Transactional Outbox & Truy vấn Kết hợp MySQL + MongoDB

**Nội dung trên slide:**

- **Đồng bộ MySQL $\rightarrow$ MongoDB không cần 2PC (Transactional Outbox Pattern):**
  1. Khách đặt hàng $\rightarrow$ Trong **1 transaction ACID trên MySQL**: trừ tồn kho (`FOR UPDATE`) + ghi `Orders`, `OrderDetails`, `Payments` + ghi sự kiện `PENDING` vào `OutboxEvents`.
  2. `OutboxBackgroundService` quét bằng **`FOR UPDATE SKIP LOCKED`**, đẩy cập nhật sang MongoDB `book_catalog_view`, đánh dấu `PROCESSED`.
- **Truy vấn kết hợp đa mô hình (Cross-Database Queries):**
  - **Trang chi tiết sách (`/Home/Detail/1`):** Ghép thông tin sách/giá/kho (MySQL) + đánh giá/ảnh (MongoDB) $\rightarrow$ **33.03 ms**.
  - **Thống kê tổng hợp (`/api/admin/dashboard`):** Ghép doanh thu/đơn hàng (MySQL) + số đánh giá/sao trung bình (MongoDB) $\rightarrow$ **40.78 ms**.

---

## SLIDE 7: ỨNG DỤNG WEB IBOOKSTORE & KIỂM THỬ CHỨC NĂNG (1 phút)

**Tiêu đề:** Ứng dụng Web IBookStore (ASP.NET Core 8) & Kết quả Kiểm thử

**Nội dung trên slide:**

- **Phía Khách hàng:** Trang chủ, tìm kiếm, chi tiết sách đa mô hình, giỏ hàng, đặt hàng ACID, đánh giá + upload ảnh thật, tin tức (`News`), liên hệ (`Contact`).
- **Phía Quản trị Admin:** Thống kê, **Giám sát Cụm 5 Máy thời gian thực** (`/Admin/ClusterMonitor`), Quản lý Đơn hàng, Sách, Danh mục, Khuyến mại, Vận chuyển, Người dùng, Tin tức, Liên hệ.
- *Hình minh họa:* Ảnh trang Chi tiết sách (có đánh giá + ảnh) & Trang Admin Giám sát Cụm 5 Máy.

---

## SLIDE 8: ĐÁNH GIÁ HIỆU NĂNG — CỤC BỘ VS PHÂN TÁN & REPLICATION LAG (1.5 phút)

**Tiêu đề:** Kết quả Đo thực nghiệm trên Cụm ZeroTier (`benchmark_cluster.py`)

**Nội dung trên slide (Bảng số liệu đo thật):**

| Hạng mục đo thực nghiệm                               |        Avg (ms)        |  P95 (ms)  | Thông lượng (RPS) |
| :--------------------------------------------------------- | :---------------------: | :---------: | :-------------------: |
| MySQL Read — PC1 Primary (Cục bộ)                       |     **0.18**     |    0.71    |   **5,442.3**   |
| MySQL Read — PC2 Secondary (ZeroTier)                     |     **21.46**     |    34.73    |         46.6         |
| MySQL Group Replication Write (Paxos)                      |     **42.19**     |    47.05    |         23.6         |
| MySQL Replication Lag (`PC1 -> PC2`)                     |    **274.63**    |   847.64   |  *(Min: 31.9 ms)*  |
| MongoDB Aggregation — PC1 (Cục bộ)                      |     **0.72**     |    1.03    |   **1,394.8**   |
| MongoDB Replication Lag (`PC1 -> PC4`)                   |    **536.12**    |   554.43   | *(WAN RTT ~380 ms)* |
| Polyglot Web `/Home/Detail/1` & `/api/admin/dashboard` | **33.03 / 40.78** | 63.8 / 68.8 |      30.3 / 24.5      |

- **Nhận xét kỹ thuật:**
  - Ghi ACID qua đồng thuận Paxos chỉ tốn **42.19 ms** $\rightarrow$ đủ nhanh cho giao dịch TMĐT.
  - Độ trễ phân tán phụ thuộc chủ yếu vào RTT mạng internet giữa các máy (PC2 ~20 ms vs PC4 ~380 ms).
  - Ghép nối đa mô hình trên Web chỉ mất **33–41 ms**, hoàn toàn mượt mà với người dùng.

---

## SLIDE 9: SO SÁNH MÔ HÌNH ĐƠN CSDL VS POLYGLOT PERSISTENCE (1 phút)

**Tiêu đề:** So sánh Monolithic MySQL vs Polyglot (MySQL GR + MongoDB `rs0`)

**Nội dung trên slide:**

| Tiêu chí                                  | Chỉ dùng MySQL (Monolithic)                 | Polyglot (MySQL GR + MongoDB `rs0`)                        |
| :------------------------------------------ | :-------------------------------------------- | :----------------------------------------------------------- |
| **Lưu đánh giá + ảnh + replies** | Tách 3 bảng + `LEFT JOIN` nhiều tầng    | **1 Document JSON**, đọc 1 lần (`0.72 ms`)        |
| **Mở rộng trường dữ liệu UGC**  | `ALTER TABLE` gây khóa bảng trên cụm   | Thêm field tự do, **0 giây downtime**               |
| **Tách tải Đọc / Ghi**            | Cạnh tranh I/O với giao dịch thanh toán   | MongoDB gánh tải đọc UGC; MySQL chuyên ACID             |
| **Cô lập sự cố**                  | MySQL lỗi $\rightarrow$ sập toàn bộ web | MongoDB lỗi $\rightarrow$ vẫn đặt hàng bình thường |
| **Độ phức tạp vận hành**        | Thấp (1 hệ CSDL)                            | Cao hơn (2 cụm + Transactional Outbox)                     |

---

## SLIDE 10: PHÂN TÍCH CAP, QUORUM & CƠ CHẾ FAILOVER TỰ ĐỘNG (1 phút)

**Tiêu đề:** Định lý CAP, Nguyên lý Quorum (3 nút) & Chịu lỗi Failover

**Nội dung trên slide:**

- **Trade-off CAP (Ưu tiên CP khi ghi):**
  - Cụm 3 nút yêu cầu **Quorum $\ge 2/3$ máy** để chấp nhận ghi.
  - **1 nút sập (còn 2/3):** Đạt Quorum $\rightarrow$ tự bầu `PRIMARY` mới (Paxos / Raft), **không mất dữ liệu (`RPO = 0`)**.
  - **2 nút cùng sập (còn 1/3):** Mất Quorum $\rightarrow$ nút cuối tự khóa ghi (chỉ cho đọc qua `secondaryPreferred`), **ngăn chặn Split-Brain** bảo vệ tính nhất quán (C).
- **Kết quả đo Failover tự động (`test_mysql_failover.py` & `test_mongo_failover.py`):**
  - MySQL GR (3 nút): Thời gian bầu Primary mới = `[... ms]` | `RPO = 0` | Ghi mới sau Failover: `PASS`.
  - MongoDB `rs0` (3 nút): Thời gian bầu Primary mới = `[... ms]` | `RPO = 0` | Ghi mới sau Failover: `PASS`.

---

## SLIDE 11: KỊCH BẢN DEMO TRỰC TIẾP (1 phút)

**Tiêu đề:** Demo Hệ thống Thực tế trên 5 Máy

**Nội dung trên slide (3 bước demo nhanh):**

1. **Kiểm chứng 5 máy thật:** Mở trang **Admin $\rightarrow$ Giám sát Cụm 5 Máy** (`/Admin/ClusterMonitor`) & ZeroTier hiển thị đủ 5 nút `ONLINE`.
2. **Demo giao dịch ACID + Đồng bộ đa mô hình:**
   - Máy thành viên truy cập `http://10.179.137.150:5000`, đặt 1 đơn hàng + gửi 1 đánh giá kèm ảnh.
   - Kiểm chứng đơn hàng tự nhảy sang **PC2 / PC3 (MySQL)** và đánh giá + ảnh tự nhảy sang **PC4 / PC5 (MongoDB)**, `OutboxEvents` chuyển `PROCESSED`.
3. **Demo Chịu lỗi Failover:** Ngắt Primary $\rightarrow$ quan sát Secondary tự động bầu lên `PRIMARY` mới và tiếp tục ghi không mất dữ liệu.

---

## SLIDE 12: KẾT LUẬN & HƯỚNG PHÁT TRIỂN (0.5 phút)

**Tiêu đề:** Kết luận, Hạn chế & Hướng phát triển

**Nội dung trên slide:**

- **Kết quả đạt được:**
  - Triển khai thực tế thành công hệ phân tán đa mô hình trên **5 máy tính cá nhân độc lập**.
  - Đáp ứng đầy đủ ACID, Transactional Outbox, truy vấn kết hợp, giám sát cụm realtime, Benchmark định lượng và **20/20 Test Cases PASS**.
- **Hạn chế:** Chưa tích hợp MySQL Router định tuyến ghi tự động khi Primary đổi IP; độ trễ chịu ảnh hưởng mạng internet WAN.
- **Hướng phát triển:**
  1. Bổ sung **MySQL Router** (cổng `6446 / 6447`) tự động định tuyến Read/Write.
  2. Mở rộng MongoDB sang **Sharded Cluster** (phân đoạn ngang theo `BookId`).
  3. Tích hợp **Redis Cluster** làm lớp đệm (Cache-Aside) tăng tốc độ đọc.
- **Lời kết:** *Cảm ơn Cô và các anh/chị đã lắng nghe! Mời đặt câu hỏi phản biện.*
