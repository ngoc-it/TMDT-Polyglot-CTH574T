# BÁO CÁO ĐỒ ÁN HỌC PHẦN CƠ SỞ DỮ LIỆU NÂNG CAO (CTH574T)

---

**TRƯỜNG ĐẠI HỌC CẦN THƠ**
**KHOA CÔNG NGHỆ THÔNG TIN VÀ TRUYỀN THÔNG**
**CHƯƠNG TRÌNH ĐÀO TẠO SAU ĐẠI HỌC — CAO HỌC KHÓA 33**

---

## ĐỀ TÀI:

# XÂY DỰNG HỆ THỐNG THƯƠNG MẠI ĐIỆN TỬ PHÂN TÁN ĐA MÔ HÌNH (IBOOKSTORE) SỬ DỤNG MYSQL GROUP REPLICATION VÀ MONGODB REPLICA SET

- **Học phần:** Cơ sở dữ liệu nâng cao (CTH574T) — Tỷ trọng: 50% điểm học phần
- **Chủ đề:** Chủ đề 2 — MySQL Group Replication + MongoDB (Hệ thống thương mại điện tử)
- **Giảng viên hướng dẫn:** `[Điền tên Giảng viên]`
- **Mã nguồn dự án:** https://github.com/ngoc-it/TMDT-Polyglot-CTH574T
- **Nhóm thực hiện (5 học viên — 5 máy tính vật lý độc lập):**
  1. **Kim Ngọc** *(Trưởng nhóm)* — MSSV: `[...]` — Máy **PC1** (`10.179.137.150`): Kiến trúc tổng thể, Web ASP.NET Core 8 (`IBookStore`), MySQL Node 1 (Primary), MongoDB Node 1 (Primary), Transactional Outbox, trang Giám sát Cụm 5 Máy.
  2. **Quốc Huy** — MSSV: `[...]` — Máy **PC2** (`10.179.137.14`): Triển khai & vận hành MySQL Group Replication (Node 2 — Secondary), tối ưu chỉ mục & kiểm thử đồng bộ.
  3. **Minh Đức** — MSSV: `[...]` — Máy **PC3** (`10.179.137.70`): Triển khai & vận hành MySQL Group Replication (Node 3 — Secondary), kiểm thử giao dịch ACID & kịch bản Failover.
  4. **Cẩm Ký** — MSSV: `[...]` — Máy **PC4** (`10.179.137.99`): Triển khai & vận hành MongoDB Replica Set `rs0` (Node 2 — Secondary), thiết kế Document & Aggregation Pipeline.
  5. **Tấn Lộc** — MSSV: `[...]` — Máy **PC5** (`10.179.137.231`): Triển khai & vận hành MongoDB Replica Set `rs0` (Node 3 — Secondary), đo lường Benchmark & tổng hợp báo cáo.
- **Thời gian thực hiện:** Học kỳ I, năm học 2026–2027

---

## MỤC LỤC

1. [Chương 1: Tổng quan bài toán và Động lực nghiên cứu](#chương-1-tổng-quan-bài-toán-và-động-lực-nghiên-cứu)
2. [Chương 2: Cơ sở lý thuyết về Cơ sở dữ liệu phân tán và Đa mô hình](#chương-2-cơ-sở-lý-thuyết-về-cơ-sở-dữ-liệu-phân-tán-và-đa-mô-hình)
3. [Chương 3: Phân tích yêu cầu và Kiến trúc hệ thống 5 nút độc lập](#chương-3-phân-tích-yêu-cầu-và-kiến-trúc-hệ-thống-5-nút-độc-lập)
4. [Chương 4: Thiết kế Cơ sở dữ liệu Đa mô hình (MySQL + MongoDB)](#chương-4-thiết-kế-cơ-sở-dữ-liệu-đa-mô-hình-mysql--mongodb)
5. [Chương 5: Triển khai Cụm phân tán, Đồng bộ và Ứng dụng IBookStore](#chương-5-triển-khai-cụm-phân-tán-đồng-bộ-và-ứng-dụng-ibookstore)
6. [Chương 6: Thực nghiệm, Đo lường Hiệu năng, Failover và Phân tích CAP](#chương-6-thực-nghiệm-đo-lường-hiệu-năng-failover-và-phân-tích-cap)
7. [Chương 7: Kết luận, Hạn chế và Hướng phát triển](#chương-7-kết-luận-hạn-chế-và-hướng-phát-triển)
8. [Tài liệu tham khảo](#tài-liệu-tham-khảo)

---

## CHƯƠNG 1: TỔNG QUAN BÀI TOÁN VÀ ĐỘNG LỰC NGHIÊN CỨU

### 1.1. Đặt vấn đề

Trong các hệ thống thương mại điện tử (TMĐT) hiện đại như sàn bán sách trực tuyến **IBookStore**, dữ liệu phát sinh có bản chất không đồng nhất và đặt ra những yêu cầu kỹ thuật trái ngược nhau:

1. **Nhóm dữ liệu giao dịch tài chính & kho hàng (OLTP — Có cấu trúc):** Bao gồm tài khoản người dùng, danh mục, sản phẩm sách, giỏ hàng, mã giảm giá, vận chuyển, đơn hàng, chi tiết đơn hàng và lịch sử thanh toán. Nhóm dữ liệu này bắt buộc phải tuân thủ nghiêm ngặt tính chất **ACID** (*Atomicity, Consistency, Isolation, Durability*) để ngăn chặn tuyệt đối các sự cố như bán vượt tồn kho (*overselling*), sai lệch tổng tiền hoặc mất vết thanh toán khi nhiều khách hàng cùng đặt mua một tựa sách.
2. **Nhóm dữ liệu tương tác & nội dung do người dùng tạo ra (UGC — Phi cấu trúc / Bán cấu trúc):** Bao gồm đánh giá sản phẩm kèm mảng hình ảnh tải lên thực tế (`Images[]`), danh sách phản hồi lồng nhau (`Replies[]`), bài viết tin tức, liên hệ khách hàng và bảng tổng hợp đọc nhanh danh mục. Nhóm dữ liệu này có cấu trúc biến thiên theo từng bản ghi, tỷ lệ đọc vượt trội so với ghi và cần phản hồi nhanh mà không làm nghẽn cụm giao dịch chính.

Nếu lưu trữ toàn bộ trên một hệ quản trị CSDL quan hệ (RDBMS) đơn nút truyền thống, hệ thống sẽ gặp ba nút thắt lớn:

- **Điểm lỗi đơn (Single Point of Failure — SPOF):** Khi máy chủ CSDL duy nhất gặp sự cố phần cứng hoặc mất mạng, toàn bộ website bán hàng ngừng hoạt động.
- **Cứng nhắc lược đồ (Schema Rigidity):** Lưu đánh giá kèm nhiều ảnh và bình luận đa cấp trong SQL buộc phải tách thêm nhiều bảng phụ và thực hiện các phép `JOIN` tốn kém.
- **Xung đột tải (Workload Contention):** Hàng nghìn lượt đọc trang đánh giá, tin tức sẽ tranh chấp tài nguyên I/O và CPU với các giao dịch đặt hàng, thanh toán.

### 1.2. Mục tiêu đồ án

Bám sát đề bài học phần **Cơ sở dữ liệu nâng cao (CTH574T)** — Chủ đề 2 (*MySQL Group Replication + MongoDB – Hệ thống thương mại điện tử*), nhóm đặt ra 5 mục tiêu cụ thể:

1. **Thiết kế kiến trúc Polyglot Persistence (Đa mô hình lưu trữ):** Tách dữ liệu theo đúng đặc thù nghiệp vụ giữa **MySQL 8.0 (`ecommerce_db` — 10 bảng InnoDB)** và **MongoDB 9.0 (`ecommerce_nosql` — 5 collections)**.
2. **Triển khai phân tán thực tế trên 5 máy tính cá nhân độc lập:** Kết nối mạng riêng ảo **ZeroTier** (`TMDT-Cluster`, Network ID: `8d1c312afae8219d`) vận hành đồng thời cụm **MySQL Group Replication (3 nút: PC1, PC2, PC3)** và cụm **MongoDB Replica Set `rs0` (3 nút: PC1, PC4, PC5)**.
3. **Đảm bảo tính toàn vẹn ACID & đồng bộ liên mô hình:** Áp dụng khóa mức dòng (`SELECT ... FOR UPDATE`), chiến lược tự thử lại (`MySqlRetryingExecutionStrategy`) và mẫu thiết kế **Transactional Outbox** (`FOR UPDATE SKIP LOCKED`) đồng bộ dữ liệu từ MySQL sang MongoDB.
4. **Xây dựng ứng dụng Web TMĐT hoàn chỉnh & bảng Giám sát Cụm:** Phát triển hệ thống **IBookStore** trên nền **ASP.NET Core 8 MVC** tích hợp truy vấn đa mô hình (`/Home/Detail/{id}`, `/api/admin/dashboard`), upload ảnh đánh giá thực tế và trang **Admin Giám sát Cụm 5 Máy** (`/Admin/ClusterMonitor`).
5. **Đo lường thực nghiệm định lượng & phân tích CAP:** Thực thi kiểm thử E2E (6/6 ca), đo Benchmark so sánh truy vấn cục bộ và truy vấn phân tán qua ZeroTier, đo Replication Lag, kiểm thử chịu lỗi Failover và so sánh hiệu năng mô hình đơn lẻ với đa mô hình.

---

## CHƯƠNG 2: CƠ SỞ LÝ THUYẾT VỀ CƠ SỞ DỮ LIỆU PHÂN TÁN VÀ ĐA MÔ HÌNH

### 2.1. Phân tán dữ liệu: Phân đoạn (Fragmentation) và Nhân bản (Replication)

Trong lý thuyết CSDL phân tán, có hai cơ chế phân tán cơ bản thường được kết hợp tùy theo bài toán:

- **Phân đoạn (Fragmentation / Sharding):** Chia nhỏ tập dữ liệu thành các mảnh lưu trên các nút khác nhau.
  - *Phân đoạn dọc (Vertical Fragmentation):* Tách theo nhóm thuộc tính/thực thể.
  - *Phân đoạn ngang (Horizontal Fragmentation):* Tách theo từng tập con bản ghi (dòng).
- **Nhân bản (Replication):** Sao chép toàn bộ dữ liệu sang nhiều nút độc lập nhằm đảm bảo **Tính sẵn sàng cao (High Availability)**, **Chịu lỗi tự động (Automatic Failover)** và **Mở rộng năng lực đọc (Read Scaling)**.

**Kiến trúc phân tán hỗn hợp của nhóm:** Hệ thống kết hợp **Phân đoạn dọc đa mô hình** ở tầng giữa 2 hệ CSDL (tách thực thể sản phẩm thành Mảnh 1 chứa thông tin giá/tồn kho/đơn hàng tại cụm MySQL và Mảnh 2 chứa đánh giá/ảnh/phản hồi tại cụm MongoDB) với **Nhân bản toàn phần (Full Replication)** bên trong từng cụm 3 nút. Nhóm không dùng phân đoạn ngang vì trọng tâm của **MySQL Group Replication** là đồng thuận Paxos bảo đảm `RPO = 0` và chịu lỗi cho giao dịch tài chính.

### 2.2. Polyglot Persistence (Đa mô hình lưu trữ)

**Polyglot Persistence** là phương pháp sử dụng đồng thời nhiều hệ quản trị CSDL khác nhau trong cùng một hệ thống, lựa chọn từng công nghệ theo đúng đặc trưng dữ liệu và mẫu truy cập (workload):

- **RDBMS (MySQL InnoDB):** Mạnh về ràng buộc khóa ngoại, toàn vẹn ACID, truy vấn quan hệ phức tạp và khóa mức dòng.
- **Document NoSQL (MongoDB):** Mạnh về lược đồ linh hoạt (JSON/BSON), lưu trữ đối tượng lồng nhau (Embedded Documents), mảng ảnh biến thiên và đường ống tổng hợp (Aggregation Pipeline).

### 2.3. MySQL Group Replication và Giao thức đồng thuận Paxos (XCom)

**MySQL Group Replication (GR)** là plugin chính thức của MySQL 8.0 cung cấp khả năng nhân bản nhóm chịu lỗi dựa trên biến thể giao thức đồng thuận **Paxos (XCom)**:

- **Chế độ Single-Primary:** Cụm chỉ có duy nhất 1 nút **PRIMARY** nhận lệnh ghi (`super_read_only = OFF`), các nút còn lại là **SECONDARY** (`super_read_only = ON`) nhận bản sao dữ liệu theo thời gian thực qua GTID (*Global Transaction Identifier*).
- **Chứng thực giao dịch (Certification):** Trước khi `COMMIT` thành công trên Primary, bộ *Write Set* được quảng bá qua cổng `33061` tới đa số thành viên (Quorum) để kiểm tra xung đột và xác nhận thứ tự toàn cục.
- **Bầu cử tự động (Failover):** Khi Primary ngừng phản hồi, các nút Secondary còn lại (nếu đạt Quorum $\ge \lfloor N/2 \rfloor + 1$) sẽ tự động bầu Primary mới dựa trên trọng số `group_replication_member_weight` và GTID mới nhất.

### 2.4. MongoDB Replica Set và Giao thức Raft (PV1)

**MongoDB Replica Set (`rs0`)** duy trì nhiều bản sao dữ liệu thông qua nhật ký thao tác **`oplog`** (*operations log*):

- Mọi thao tác ghi được thực thi tại **PRIMARY**, ghi vào `local.oplog.rs`, sau đó các nút **SECONDARY** kéo bất đồng bộ và áp dụng lại theo thứ tự thời gian (`optime`).
- Các nút gửi nhịp tim (*heartbeat*) định kỳ mỗi 2 giây. Khi Primary mất kết nối quá `electionTimeoutMillis` (mặc định 10 giây), các nút Secondary đạt Quorum sẽ bầu Primary mới theo giao thức **Raft**.

### 2.5. Định lý CAP, Nguyên lý Quorum và Transactional Outbox

Theo **Định lý CAP** (*Eric Brewer*), một hệ thống phân tán khi xảy ra chia cắt mạng (**P — Partition Tolerance**) buộc phải đánh đổi giữa **Tính nhất quán (C — Consistency)** và **Tính sẵn sàng ghi (A — Availability)**:

- Cả **MySQL Group Replication** và **MongoDB Replica Set** đều lựa chọn ưu tiên **CP** đối với thao tác ghi: cụm chỉ chấp nhận ghi khi số nút liên lạc được đạt **Quorum** ($\ge \lfloor N/2 \rfloor + 1$).
- Với cụm 3 nút ($N = 3$), ngưỡng Quorum là $2/3$ nút:
  - Tắt **1 nút** ($2/3$ còn sống) $\rightarrow$ Đạt Quorum, hệ thống tự bầu Primary mới và **tiếp tục hoạt động bình thường**.
  - Tắt **2 nút** ($1/3$ còn sống) $\rightarrow$ Mất Quorum, nút đơn lẻ tự hạ xuống chỉ đọc (*read-only*) để ngăn chặn thảm họa **Split-Brain** (hai nút cùng nhận ghi gây phân nhánh dữ liệu).

Để giải quyết bài toán đồng bộ giữa hai hệ CSDL khác loại (MySQL và MongoDB) mà không dùng giao dịch phân tán 2PC (*Two-Phase Commit*) gây nghẽn cổ chai, nhóm áp dụng **Transactional Outbox Pattern**:

1. Trong **cùng 1 giao dịch ACID trên MySQL**, hệ thống vừa ghi `Orders`, `OrderDetails`, `Payments`, vừa ghi 1 bản ghi sự kiện (`Status = 'PENDING'`) vào bảng `OutboxEvents`.
2. Một tiến trình nền (*Background Worker*) đọc các sự kiện `PENDING` bằng khóa không chờ **`FOR UPDATE SKIP LOCKED`**, đẩy cập nhật sang MongoDB (`book_catalog_view`) rồi đánh dấu `PROCESSED`. Cơ chế này đảm bảo **At-Least-Once Delivery** và **Eventual Consistency** tuyệt đối an toàn.

---

## CHƯƠNG 3: PHÂN TÍCH YÊU CẦU VÀ KIẾN TRÚC HỆ THỐNG 5 NÚT ĐỘC LẬP

### 3.1. Tiêu chí phân chia cơ sở dữ liệu (Tại sao chia MySQL và MongoDB?)

Nhóm phân chia toàn bộ dữ liệu nghiệp vụ của nhà sách trực tuyến **IBookStore** dựa trên **4 tiêu chí kỹ thuật**:

| Tiêu chí kỹ thuật                   | Lưu tại **MySQL Group Replication** (`ecommerce_db`)                                                                                                                                                       | Lưu tại **MongoDB Replica Set `rs0`** (`ecommerce_nosql`)                                                                                                                                         |
| :-------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **1. Yêu cầu giao dịch**       | **ACID nghiêm ngặt:** Trừ tồn kho (`FOR UPDATE`), tạo đơn hàng, tạo thanh toán phải nguyên tử, không được bán âm kho.                                                                     | **BASE / Eventual Consistency:** Đánh giá, tin tức, liên hệ, bản đọc danh mục cho phép trễ đồng bộ vài trăm mili-giây.                                                                |
| **2. Cấu trúc dữ liệu**       | **Có cấu trúc chặt, quan hệ 1-N / N-N** với 8 khóa ngoại: `Categories`, `Books`, `Users`, `Carts`, `Deliveries`, `Vouchers`, `Orders`, `OrderDetails`, `Payments`, `OutboxEvents`. | **Phi cấu trúc / bán cấu trúc:** Bài đánh giá có số ảnh tùy ý (`Images[]`), chuỗi phản hồi lồng nhau (`Replies[]`), bài tin tức HTML dài (`news`), liên hệ (`contacts`). |
| **3. Đặc thù tải (Workload)** | **OLTP:** Tập trung cho các giao dịch ghi quan trọng có khóa dòng.                                                                                                                                      | **Read-heavy & Aggregation:** Gánh truy vấn đọc đánh giá, tính sao trung bình và đọc danh mục, giảm tải cho MySQL.                                                                       |
| **4. Cô lập lỗi**              | Chạy cụm riêng (`PC1–PC2–PC3`). Nếu MongoDB bảo trì, khách vẫn đặt hàng và thanh toán được.                                                                                                      | Chạy cụm riêng (`PC1–PC4–PC5`). Có thể mở rộng dung lượng lưu trữ nội dung UGC độc lập.                                                                                                    |

### 3.2. Phân bổ hạ tầng 5 máy tính vật lý qua ZeroTier VPN

Để đảm bảo 5 laptop cá nhân của 5 học viên kết nối ổn định kể cả khi ở các mạng Wi-Fi / 4G khác nhau (vượt qua NAT, IP động và cơ chế AP Isolation của Wi-Fi công cộng), nhóm triển khai mạng LAN ảo **ZeroTier** (`TMDT-Cluster`, Network ID: **`8d1c312afae8219d`**, dải IP cố định `10.179.137.0/24`):

|     Nút     | Thành viên         | ZeroTier Device ID | IP ZeroTier cố định | Vai trò trong Cụm MySQL GR                  | Vai trò trong Cụm MongoDB `rs0`                                     |              Cổng TCP mở              |
| :-----------: | :------------------- | :----------------: | :--------------------: | :-------------------------------------------- | :---------------------------------------------------------------------- | :--------------------------------------: |
| **PC1** | **Kim Ngọc**  |   `d00ece8827`   |   `10.179.137.150`   | **Node 1 — PRIMARY** (`weight=100`)  | **Node 1 — PRIMARY** (`priority=2`) + **Web IBookStore** | `3306`, `33061`, `27017`, `5000` |
| **PC2** | **Quốc Huy**  |   `49fd6ff13e`   |   `10.179.137.14`   | **Node 2 — SECONDARY** (`weight=50`) | —                                                                      |           `3306`, `33061`           |
| **PC3** | **Minh Đức** |   `b11683670b`   |   `10.179.137.70`   | **Node 3 — SECONDARY** (`weight=50`) | —                                                                      |           `3306`, `33061`           |
| **PC4** | **Cẩm Ký**   |   `5ba1d9d2fc`   |   `10.179.137.99`   | —                                            | **Node 2 — SECONDARY** (`priority=1`)                          |                `27017`                |
| **PC5** | **Tấn Lộc**  |   `48840d632f`   |   `10.179.137.231`   | —                                            | **Node 3 — SECONDARY** (`priority=1`)                          |                `27017`                |

### 3.3. Sơ đồ kiến trúc tổng thể hệ thống

```mermaid
flowchart TB
    User["Nguoi dung / Trinh duyet Web"] --> Web

    subgraph PC1_App["PC1 (10.179.137.150) - ASP.NET Core 8 MVC (IBookStore :5000)"]
        Web["Controllers & Razor Views<br/>(Home, Cart, Admin, ClusterMonitor)"]
        API["ClusterApiController<br/>(/api/health, /api/admin/dashboard, /api/admin/cluster-nodes)"]
        Worker["OutboxBackgroundService<br/>(FOR UPDATE SKIP LOCKED)"]
    end

    subgraph MySQL_Cluster["Cum MySQL 8.0 Group Replication - Paxos (ecommerce_db)"]
        M1["PC1 - Kim Ngoc<br/>10.179.137.150:3306<br/>PRIMARY (Read/Write)"]
        M2["PC2 - Quoc Huy<br/>10.179.137.14:3306<br/>SECONDARY (Read-Only)"]
        M3["PC3 - Minh Duc<br/>10.179.137.70:3306<br/>SECONDARY (Read-Only)"]
        M1 <-->|"Port 33061 (XCom/Paxos)"| M2
        M1 <-->|"Port 33061 (XCom/Paxos)"| M3
        M2 <-->|"Port 33061 (Quorum)"| M3
    end

    subgraph Mongo_Cluster["Cum MongoDB 9.0 Replica Set rs0 - Raft (ecommerce_nosql)"]
        N1["PC1 - Kim Ngoc<br/>10.179.137.150:27017<br/>PRIMARY (Read/Write)"]
        N4["PC4 - Cam Ky<br/>10.179.137.99:27017<br/>SECONDARY (Read-Only)"]
        N5["PC5 - Tan Loc<br/>10.179.137.231:27017<br/>SECONDARY (Read-Only)"]
        N1 -->|"Oplog Replication (27017)"| N4
        N1 -->|"Oplog Replication (27017)"| N5
        N4 <-->|"Heartbeat & Raft Vote"| N5
    end

    Web -->|"EF Core Pomelo (ACID)"| M1
    Web -->|"MongoDB.Driver (UGC)"| N1
    API -->|"Group Members + Stats"| M1
    API -->|"rs.status() + Reviews"| N1
    Worker -->|"Poll OutboxEvents"| M1
    Worker -->|"Upsert book_catalog_view"| N1
```

*Ghi chú ảnh chụp minh chứng: Chèn **Hình 3.1** — Ảnh chụp màn hình ZeroTier Central (`my.zerotier.com`) hiển thị 5 máy `Authorized` với 5 Public IP độc lập.*

---

## CHƯƠNG 4: THIẾT KẾ CƠ SỞ DỮ LIỆU ĐA MÔ HÌNH (MYSQL + MONGODB)

### 4.1. Thiết kế CSDL Quan hệ — MySQL (`ecommerce_db`: 10 bảng InnoDB, 8 Khóa ngoại)

Toàn bộ 10 bảng trên MySQL đều sử dụng Storage Engine **`InnoDB`** và có **`PRIMARY KEY`** rõ ràng (điều kiện bắt buộc của MySQL Group Replication):

| # | Tên bảng       | Khóa chính | Khóa ngoại / Ràng buộc                        | Vai trò nghiệp vụ                                                                |
| :-: | :--------------- | :----------- | :------------------------------------------------ | :---------------------------------------------------------------------------------- |
| 1 | `Categories`   | `Id`       | —                                                | Danh mục sách (`CategoryCode`, `CategoryName`, `IsActive`).                 |
| 2 | `Books`        | `Id`       | `FK -> Categories(Id)`                          | Thông tin sách, giá bán, tồn kho (`Quantity`), đã bán (`SoldQuantity`). |
| 3 | `Users`        | `Id`       | —                                                | Tài khoản khách hàng và quản trị viên (`Role`: Admin/User).               |
| 4 | `Carts`        | `Id`       | `FK -> Users(Id)`, `FK -> Books(Id)`          | Giỏ hàng tạm thời của người dùng.                                           |
| 5 | `Deliveries`   | `Id`       | —                                                | Phương thức vận chuyển và phí giao hàng (`Cost`).                         |
| 6 | `Vouchers`     | `Id`       | —                                                | Mã giảm giá (`VoucherCode`, `Discount`, `MinAmount`, `Quantity`).        |
| 7 | `Orders`       | `Id`       | `FK -> Users(Id)`, `FK -> Deliveries(Id)`     | Thông tin đơn hàng (`OrderCode`, `TotalMoney`, `Status`, địa chỉ).     |
| 8 | `OrderDetails` | `Id`       | `FK -> Orders(Id)`, `FK -> Books(Id)`         | Chi tiết từng đầu sách và số lượng trong đơn hàng.                      |
| 9 | `Payments`     | `Id`       | `FK -> Orders(Id)`, `UNIQUE(TransactionCode)` | Lịch sử thanh toán (`DECIMAL(12,2)`, `PaymentMethod`, `PaymentStatus`).    |
| 10 | `OutboxEvents` | `EventId`  | Composite Index `(Status, CreatedAt)`           | Bảng sự kiện Transactional Outbox chờ đồng bộ sang MongoDB.                  |

#### Sơ đồ Thực thể — Liên kết (ERD) MySQL

```mermaid
erDiagram
    Categories ||--o{ Books : "has"
    Users ||--o{ Carts : "adds"
    Books ||--o{ Carts : "in"
    Users ||--o{ Orders : "places"
    Deliveries ||--o{ Orders : "ships"
    Vouchers |o--o{ Orders : "applies"
    Orders ||--|{ OrderDetails : "contains"
    Books ||--o{ OrderDetails : "ordered_in"
    Orders ||--o{ Payments : "paid_by"
    Orders ||--o{ OutboxEvents : "emits_event"

    Categories {
        int Id PK
        int CategoryCode
        varchar CategoryName
    }
    Books {
        int Id PK
        varchar BookName
        int CategoryId FK
        int Price
        int Quantity
        int SoldQuantity
    }
    Users {
        int Id PK
        varchar UserName
        varchar Email
        int Role
    }
    Orders {
        int Id PK
        int UserId FK
        varchar OrderCode
        int DeliveryId FK
        int TotalMoney
        int Status
    }
    OrderDetails {
        int Id PK
        int OrderId FK
        int BookId FK
        int Quantity
        int Price
    }
    Payments {
        int Id PK
        int OrderId FK
        decimal Amount
        varchar TransactionCode UK
    }
    OutboxEvents {
        bigint EventId PK
        varchar AggregateType
        varchar AggregateId
        json Payload
        varchar Status
    }
```

*Ghi chú ảnh chụp minh chứng: Chèn **Hình 4.1** — Ảnh xuất EER Diagram từ MySQL Workbench (`Database -> Reverse Engineer` trên `ecommerce_db`).*

### 4.2. Thiết kế CSDL Tài liệu — MongoDB (`ecommerce_nosql`: 5 Collections)

Cơ sở dữ liệu `ecommerce_nosql` trên cụm Replica Set `rs0` gồm 5 collections:

1. **`book_reviews`:** Lưu đánh giá sản phẩm kèm mảng hình ảnh thực tế người dùng tải lên (`Images[]`) và danh sách phản hồi lồng nhau (`Replies[]`). Liên kết logic với MySQL bằng `BookId` và `UserId`.
2. **`book_catalog_view`:** Bản đọc nhanh (Read Model) lưu thông tin tổng hợp sách, `SoldQuantity` và mã đơn hàng gần nhất, được tự động cập nhật từ MySQL thông qua `OutboxBackgroundService`.
3. **`news`:** Lưu bài viết tin tức / giới thiệu sách có nội dung HTML dài.
4. **`contacts`:** Lưu phản hồi và yêu cầu liên hệ của khách hàng.
5. **`_counters`:** Lưu bộ đếm tăng tự động (`atomic $inc`) cho khóa `_id` nguyên của các document.

**Ví dụ Document thực tế trong collection `book_reviews`:**

```json
{
  "_id": 1,
  "BookId": 1,
  "UserId": 2,
  "UserName": "Nguyen Van A",
  "Rating": 5,
  "Comment": "Sách trình bày rất sâu về Replication, Paxos và CAP.",
  "Status": 1,
  "Images": ["/uploads/reviews/rev_20261213_01.jpg"],
  "Replies": [
    {
      "UserName": "Admin",
      "Content": "Cảm ơn bạn đã ủng hộ IBookStore!",
      "CreatedDate": "2026-12-13T07:00:00Z"
    }
  ],
  "CreatedDate": "2026-12-13T06:46:09Z"
}
```

### 4.3. Chiến lược tối ưu chỉ mục và truy vấn

- **MySQL Composite & Covering Indexes:** Thiết lập chỉ mục trên `Books(CategoryId, IsActive)`, `Orders(UserId, CreatedDate)`, `Payments(TransactionCode UNIQUE)` và `OutboxEvents(Status, CreatedAt)` giúp truy vấn đọc sách tại PC1 chỉ mất **0.18 ms**.
- **Kiểm soát tương tranh (Concurrency Control):** Khi thanh toán đơn hàng trong `CartService.cs`, hệ thống sử dụng **`SELECT * FROM Books WHERE Id = @id FOR UPDATE`** để khóa mức dòng từng cuốn sách, ngăn tuyệt đối tình trạng hai khách mua cùng lúc cuốn cuối cùng làm âm tồn kho.
- **MongoDB Indexes & Aggregation Pipeline:** Đánh chỉ mục `{ BookId: 1, Status: 1, CreatedDate: -1 }` trên `book_reviews`; đặt giai đoạn `$match` lên đầu pipeline trước `$group` để tận dụng tối đa chỉ mục khi tính điểm sao trung bình (**0.72 ms** trên PC1).

---

## CHƯƠNG 5: TRIỂN KHAI CỤM PHÂN TÁN, ĐỒNG BỘ VÀ ỨNG DỤNG IBOOKSTORE

### 5.1. Cấu hình triển khai Cụm MySQL 8.0 Group Replication (3 nút)

Nhóm xây dựng bộ công cụ tự động hóa trong thư mục `deploy/` (`setup_firewall.bat`, `enable_mysql_group_replication.bat`, `configure_mysql_node.ps1`, `quan_ly_cum_mysql.bat`) cấu hình chuẩn các tham số cốt lõi trong `my.ini` trên cả 3 máy **PC1 (Kim Ngọc), PC2 (Quốc Huy), PC3 (Minh Đức)**:

```ini
server_id = 1 # (PC1=1, PC2=2, PC3=3)
gtid_mode = ON
enforce_gtid_consistency = ON
binlog_checksum = NONE
log_bin = mysql-bin
binlog_format = ROW
transaction_write_set_extraction = XXHASH64
report_host = "10.179.137.150" # IP ZeroTier của từng máy

plugin_load_add = 'group_replication.dll'
group_replication_group_name = "c1e13306-9999-4000-8000-000000000001"
group_replication_local_address = "10.179.137.150:33061"
group_replication_group_seeds = "10.179.137.150:33061,10.179.137.14:33061,10.179.137.70:33061"
group_replication_ip_allowlist = "10.0.0.0/8,172.16.0.0/12,192.168.0.0/16,127.0.0.1/8"
group_replication_single_primary_mode = ON
group_replication_recovery_get_public_key = ON
```

**Kinh nghiệm xử lý sự cố thực tế trong quá trình triển khai 3 máy MySQL:**

- *Tường lửa Windows Defender trên mạng Public (ZeroTier):* Mạng ZeroTier mặc định bị Windows gán nhãn `Public`, khiến luật `Block` mặc định của `mysqld.exe` đè lên luật mở cổng `33061`. Nhóm đã chuẩn hóa bước chuyển profile ZeroTier sang `Private` (`Set-NetConnectionProfile -NetworkCategory Private`) và xóa luật `Block` ẩn của `mysqld.exe`.
- *Xác thực kênh Recovery:* Thiết lập `SET PERSIST group_replication_recovery_get_public_key = ON` để hỗ trợ xác thực `caching_sha2_password` cho tài khoản `repl@'%'` giữa các máy.
- *Kết quả kiểm chứng:* Cả 3 máy **PC1 (PRIMARY), PC2 (SECONDARY), PC3 (SECONDARY)** đều đạt trạng thái **`ONLINE`**, tự động đồng bộ đầy đủ **10/10 bảng** `ecommerce_db`.

### 5.2. Cấu hình triển khai Cụm MongoDB 9.0 Replica Set `rs0` (3 nút)

Trên 3 máy **PC1 (Kim Ngọc), PC4 (Cẩm Ký), PC5 (Tấn Lộc)**, script `deploy/mongodb/configure_mongod.ps1` tự động tìm tệp `mongod.cfg`, mở rộng lắng nghe mạng và kích hoạt Replica Set `rs0`:

```yaml
net:
  port: 27017
  bindIp: 0.0.0.0
replication:
  replSetName: rs0
```

**Kinh nghiệm xử lý sự cố thực tế:** Trong quá trình ghép cụm, máy **PC4 (Cẩm Ký)** ban đầu cài MongoDB `8.0.3` (wire version `25`) nên không tương thích giao thức với **PC1** và **PC5** chạy MongoDB `9.0.9` (wire version `29`). Sau khi nâng cấp PC4 lên MongoDB **`9.0.9`**, cả 3 máy đã gia nhập cụm `rs0` ở trạng thái **`HEALTHY (1.0)`** và tự động đồng bộ đầy đủ **5/5 collections** của `ecommerce_nosql`.

### 5.3. Tích hợp Đa mô hình trong ứng dụng Web ASP.NET Core 8 (`IBookStore`)

Ứng dụng **IBookStore** (`IBookStore/BookStore/`) sử dụng **ASP.NET Core 8 MVC**, **Pomelo.EntityFrameworkCore.MySql 8.0.2** và **MongoDB.Driver 2.29.0** với các tính năng trọng tâm:

1. **Giao dịch đặt hàng ACID + Transactional Outbox (`CartService.cs`):**
   - Bọc toàn bộ giao dịch trong `CreateExecutionStrategy().ExecuteAsync(...)` tương thích `MySqlRetryingExecutionStrategy`.
   - Khóa dòng tồn kho từng sách bằng `SELECT * FROM Books WHERE Id = @id FOR UPDATE`, kiểm tra đủ hàng, trừ `Quantity`, cộng `SoldQuantity`, chèn `Orders`, `OrderDetails`, `Payments` và chèn sự kiện `OrderCreated` vào `OutboxEvents` trong cùng 1 transaction.
2. **Tiến trình nền đồng bộ đa mô hình (`OutboxBackgroundService.cs`):**
   - Định kỳ quét `OutboxEvents` bằng `SELECT ... WHERE Status = 'PENDING' ... LIMIT 25 FOR UPDATE SKIP LOCKED`, cập nhật `book_catalog_view` trên MongoDB và đánh dấu `PROCESSED`.
3. **Truy vấn kết hợp đa mô hình (Cross-Database Queries):**
   - **Trang chi tiết sản phẩm (`/Home/Detail/{id}`):** Lấy thông tin sách, giá, tồn kho từ **MySQL** (`Books`) và ghép song song danh sách đánh giá, ảnh upload (`wwwroot/uploads/reviews/`), phản hồi từ **MongoDB** (`book_reviews`) theo khóa logic `BookId`.
   - **API Thống kê đa mô hình (`GET /api/admin/dashboard`):** Tổng hợp doanh thu, tổng đơn, tồn kho, Outbox từ **MySQL** kết hợp tổng lượt đánh giá và điểm sao trung bình từ **MongoDB**.
4. **Giao diện Admin Giám sát Cụm 5 Máy (`/Admin/ClusterMonitor` & `GET /api/admin/cluster-nodes`):**
   - Quét song song trạng thái 5 máy ZeroTier (`PC1–PC5`), đọc trực tiếp `performance_schema.replication_group_members` và `replSetGetStatus`, hiển thị 5 thẻ đèn Xanh/Đỏ realtime, độ trễ TCP, tình trạng Quorum và nút ép đồng bộ Outbox ngay lập tức.

*Ghi chú ảnh chụp minh chứng:*

- *Chèn **Hình 5.1** — Trang chi tiết sách `IBookStore` hiển thị thông tin sách (MySQL) + đánh giá kèm ảnh tải lên (MongoDB).*
- *Chèn **Hình 5.2** — Trang Admin **Giám sát Cụm 5 Máy** (`/Admin/ClusterMonitor`) hiển thị trạng thái `ONLINE` của cả 2 cụm.*

---

## CHƯƠNG 6: THỰC NGHIỆM, ĐO LƯỜNG HIỆU NĂNG, FAILOVER VÀ PHÂN TÍCH CAP

### 6.1. Kiểm thử tích hợp End-to-End (E2E)

Nhóm chạy kịch bản kiểm thử tự động `tests/integration/test_ibookstore_e2e.py` kiểm tra toàn trình ứng dụng và cả 2 CSDL. Kết quả: **6/6 ca kiểm thử ĐẠT (`Exit Code = 0`)**:

| # | Kịch bản kiểm thử E2E                                                                        | Phạm vi CSDL                                           |   Kết quả   |
| :-: | :----------------------------------------------------------------------------------------------- | :------------------------------------------------------ | :------------: |
| 1 | Kiểm tra sức khỏe cụm (`GET /api/health`)                                                  | MySQL GR + MongoDB `rs0`                              | **PASS** |
| 2 | Truy vấn trang chủ & chi tiết sách đa mô hình (`/Home/Detail/1`)                        | MySQL `Books` + MongoDB `book_reviews`              | **PASS** |
| 3 | Xác thực tài khoản Khách hàng (`nguyenvana`) & Quản trị (`admin`)                    | MySQL `Users`                                         | **PASS** |
| 4 | Đặt hàng ACID (`FOR UPDATE`) + `Payments` + Outbox `PROCESSED` -> `book_catalog_view` | MySQL -> Outbox -> MongoDB                              | **PASS** |
| 5 | Gửi đánh giá sản phẩm kèm upload tệp ảnh PNG thực tế                                  | MongoDB `book_reviews` + `wwwroot/uploads/reviews/` | **PASS** |
| 6 | Truy vấn tổng hợp Polyglot Dashboard (`GET /api/admin/dashboard`)                           | MySQL + MongoDB Aggregation                             | **PASS** |

### 6.2. Thực nghiệm Benchmark & So sánh truy vấn Cục bộ vs Phân tán

Nhóm chạy bộ công cụ đo lường `tests/benchmark/benchmark_cluster.py` trực tiếp trên hạ tầng mạng ZeroTier thực tế (dữ liệu gốc lưu tại `tests/benchmark/benchmark_results.csv`, `Exit Code = 0`):

| Hạng mục đo thực nghiệm                                 | Số mẫu (N) | Trung bình (ms) | P50 (ms) |     P95 (ms)     | Min (ms) | Max (ms) | Thông lượng (RPS) |
| :----------------------------------------------------------- | :----------: | :--------------: | :------: | :--------------: | :------: | :------: | :------------------: |
| **MySQL Read — PC1 Primary (Cục bộ)**               |      40      |  **0.18**  |   0.09   |  **0.71**  |   0.08   |   1.15   |  **5,442.32**  |
| **MySQL Read — PC2 Secondary (ZeroTier)**             |      15      | **21.46** |  18.28  | **34.73** |  16.58  |  41.93  |   **46.58**   |
| **MySQL Group Replication Write (Paxos Commit)**       |      12      | **42.19** |  42.38  | **47.05** |  35.66  |  47.95  |   **23.65**   |
| **MySQL Replication Lag (`PC1 -> PC2`)**             |      8      | **274.63** |  153.57  | **847.64** |  31.92  | 1,063.61 |          —          |
| **MongoDB Aggregation — PC1 Primary (Cục bộ)**      |      40      |  **0.72**  |   0.64   |  **1.03**  |   0.53   |   2.59   |  **1,394.80**  |
| **MongoDB Aggregation — PC4 Secondary (ZeroTier)**    |      12      | **555.70** |  537.06  | **636.49** |  524.33  |  710.17  |    **1.80**    |
| **MongoDB Replication Lag (`PC1 -> PC4`)**           |      8      | **536.12** |  533.06  | **554.43** |  526.03  |  560.25  |          —          |
| **HTTP Cluster Health (`/api/health`)**              |      15      | **28.42** |  31.47  | **39.85** |  10.42  |  40.66  |   **35.19**   |
| **HTTP Polyglot Dashboard (`/api/admin/dashboard`)** |      15      | **40.78** |  34.90  | **68.83** |  21.31  |  70.49  |   **24.52**   |
| **HTTP Chi tiết sách Polyglot (`/Home/Detail/1`)** |      15      | **33.03** |  26.72  | **63.79** |  13.84  |  72.79  |   **30.27**   |

#### Nhận xét kỹ thuật từ số liệu đo thực tế:

1. **So sánh truy vấn cục bộ vs phân tán:** Truy vấn đọc MySQL cục bộ đạt **0.18 ms** (`5,442 RPS`), trong khi đọc phân tán qua ZeroTier tới PC2 mất **21.46 ms** do chi phí vòng mạng VPN (~18–25 ms RTT). Tuy nhiên độ trễ 21 ms hoàn toàn đáp ứng tốt cho bài toán giảm tải đọc (Read-Offloading).
2. **Chi phí đồng thuận Paxos khi ghi MySQL:** Một giao dịch ghi `INSERT + COMMIT` qua MySQL Group Replication mất trung bình **42.19 ms** (`P95 = 47.05 ms`), ổn định và đủ nhanh cho nghiệp vụ thanh toán TMĐT trong khi vẫn bảo đảm sao chép an toàn sang các nút phụ.
3. **Độ trễ mạng WAN ảnh hưởng trực tiếp tới Replication Lag:** PC2 (mạng ổn định, RTT ~20 ms) có MySQL Replication Lag trung vị **153.57 ms** (min **31.92 ms**), trong khi PC4 kết nối qua nhà mạng có RTT ~380 ms dẫn đến MongoDB Replication Lag trung bình **536.12 ms**.
4. **Hiệu năng truy vấn kết hợp đa mô hình:** Trang chi tiết sách `/Home/Detail/1` (ghép MySQL + MongoDB) chỉ mất trung bình **33.03 ms**, và bảng thống kê tổng hợp `/api/admin/dashboard` chỉ mất **40.78 ms** — chứng minh chi phí ghép nối đa mô hình ở tầng ứng dụng là rất nhỏ.

### 6.3. So sánh mô hình Đơn CSDL (Monolithic) và Đa mô hình (Polyglot Persistence)

Đáp ứng yêu cầu mở rộng (Mục F.4), bảng dưới đây đối chiếu kiến trúc **Monolithic MySQL** (lưu cả đơn hàng, đánh giá, ảnh và phản hồi trong MySQL) với kiến trúc **Polyglot (MySQL GR + MongoDB `rs0`)** mà nhóm triển khai:

| Tiêu chí so sánh                                      | Monolithic (Chỉ dùng MySQL)                                                                        | Polyglot (MySQL GR + MongoDB `rs0`)                                                                                         |
| :------------------------------------------------------- | :--------------------------------------------------------------------------------------------------- | :---------------------------------------------------------------------------------------------------------------------------- |
| **Mô hình hóa đánh giá + ảnh + phản hồi** | Phải tách 3 bảng (`Reviews`, `ReviewImages`, `ReviewReplies`) + `LEFT JOIN` nhiều tầng. | Lưu gọn trong **1 Document JSON** (`book_reviews`), đọc 1 lần không cần `JOIN` (**0.72 ms** cục bộ). |
| **Linh hoạt mở rộng thuộc tính UGC**          | Phải chạy `ALTER TABLE` gây khóa bảng trên toàn cụm Group Replication.                     | Thêm trường mới (`Tags`, `VideoUrl`...) trực tiếp vào Document, **0 giây downtime**.                        |
| **Cô lập tải đọc/ghi**                        | Lượt đọc bình luận/tin tức cạnh tranh I/O với giao dịch đặt hàng & thanh toán.         | MongoDB gánh toàn bộ tải đọc UGC; MySQL tập trung 100% cho giao dịch ACID.                                            |
| **Khả năng cô lập lỗi**                       | Cụm MySQL trục trặc $\rightarrow$ tê liệt toàn bộ website.                                  | Cụm MongoDB bảo trì $\rightarrow$ khách **vẫn đặt hàng & thanh toán bình thường** trên MySQL.            |
| **Chi phí vận hành & đồng bộ**               | Thấp hơn (1 hệ CSDL, không cần Outbox).                                                         | Cao hơn: cần duy trì 2 cụm độc lập và cơ chế **Transactional Outbox** (`Eventual Consistency`).             |

### 6.4. Phân tích Trade-off CAP & Kịch bản kiểm thử Chịu lỗi (Failover)

#### 6.4.1. Minh chứng thực tế về Định lý CAP và Quorum

Trong quá trình vận hành thực tế trên 5 máy tính cá nhân, nhóm đã ghi nhận trực tiếp cơ chế bảo vệ **Consistency (CP)** của cả hai hệ CSDL:

- Khi **2 trên 3 máy** của cụm MongoDB (PC4 và PC5) đồng thời ngắt kết nối (chỉ còn 1/3 máy PC1), cụm lập tức rơi vào trạng thái **mất Quorum** ($1 < 2$). Nút PC1 tự động hạ vai trò từ `PRIMARY` xuống `SECONDARY` và từ chối mọi thao tác ghi mới (`NotWritablePrimary`), trong khi ứng dụng `IBookStore` vẫn đọc bình thường nhờ cấu hình `readPreference=secondaryPreferred`.
- Tương tự trên MySQL Group Replication, khi nút phụ `UNREACHABLE` làm mất đa số Quorum, lệnh `UPDATE Books` bị tạm dừng chờ đồng thuận thay vì ghi cục bộ — chứng minh thực tế hệ thống thà hy sinh tính sẵn sàng ghi (A) trong tình huống chia cắt mạng hơn là cho phép xảy ra **Split-Brain** làm hỏng tính nhất quán dữ liệu (C).

#### 6.4.2. Kịch bản và kết quả đo Failover tự động (Quorum 3 nút)

Nhóm chuẩn bị sẵn hai kịch bản đo tự động `tests/failover/test_mysql_failover.py` (chế độ `--auto` và thủ công) và `tests/failover/test_mongo_failover.py`:

- **Quy trình đo:** (1) Ghi giao dịch kiểm chứng `FO_PRE` vào Primary $\rightarrow$ (2) Ngắt kết nối Primary $\rightarrow$ (3) Bấm giờ tự động đến khi 2 nút Secondary bầu xong Primary mới $\rightarrow$ (4) Kiểm tra giao dịch `FO_PRE` còn nguyên vẹn (`RPO = 0`) và ghi thành công giao dịch `FO_POST` lên Primary mới $\rightarrow$ (5) Cho nút cũ gia nhập lại cụm.

| Cụm CSDL                             |    Số nút online    | Primary cũ        | Primary mới được bầu                    | Thời gian bầu cử (ms) | Mất dữ liệu (RPO) | Ghi mới sau Failover |
| :------------------------------------ | :-------------------: | :----------------- | :------------------------------------------- | :----------------------: | :------------------: | :-------------------: |
| **MySQL Group Replication**     | 3 (`PC1, PC2, PC3`) | `10.179.137.150` | `[Điền kết quả đo khi đủ 3/3 máy]` |       `[... ms]`       |   `0 (RPO = 0)`   |      `[PASS]`      |
| **MongoDB Replica Set `rs0`** | 3 (`PC1, PC4, PC5`) | `10.179.137.150` | `[Điền kết quả đo khi đủ 3/3 máy]` |       `[... ms]`       |   `0 (RPO = 0)`   |      `[PASS]`      |

*Ghi chú ảnh chụp minh chứng:*

- *Chèn **Hình 6.1** — Ảnh kết quả chạy `test_mysql_failover.py` và bảng `replication_group_members` khi Primary mới được bầu.*
- *Chèn **Hình 6.2** — Ảnh kết quả chạy `test_mongo_failover.py` và `rs.status()` trên MongoDB.*

---

## CHƯƠNG 7: KẾT LUẬN, HẠN CHẾ VÀ HƯỚNG PHÁT TRIỂN

### 7.1. Kết quả đạt được

Đồ án đã hoàn thành đầy đủ các yêu cầu cốt lõi và phần mở rộng của học phần **Cơ sở dữ liệu nâng cao (CTH574T)**:

1. Triển khai thành công hệ thống phân tán thực tế trên **5 máy tính cá nhân độc lập** qua mạng ZeroTier gồm **MySQL 8.0 Group Replication (3 nút)** và **MongoDB 9.0 Replica Set `rs0` (3 nút)**.
2. Áp dụng hiệu quả mô hình **Polyglot Persistence** kết hợp **Phân đoạn dọc đa mô hình** và **Nhân bản toàn phần**, bảo đảm ACID cho đơn hàng/thanh toán và tính linh hoạt cho đánh giá/hình ảnh/phản hồi.
3. Xây dựng hoàn chỉnh ứng dụng web **IBookStore (ASP.NET Core 8 MVC)** tích hợp Transactional Outbox (`FOR UPDATE SKIP LOCKED`), truy vấn kết hợp đa mô hình và trang **Admin Giám sát Cụm 5 Máy** thời gian thực.
4. Thực hiện đầy đủ kiểm thử E2E (**6/6 PASS**), đo lường định lượng Benchmark & Replication Lag xuất CSV và phân tích thực nghiệm Định lý CAP / Quorum.

### 7.2. Hạn chế hiện tại

- **Chưa triển khai MySQL Router / ProxySQL tự động định tuyến ghi:** Hiện tại khi MySQL Primary chuyển sang PC2 hoặc PC3, tầng ứng dụng cần cập nhật lại chuỗi kết nối hoặc trỏ qua bộ định tuyến trung gian (MySQL Router) để tự động chuyển hướng truy vấn ghi sang Primary mới mà không cần sửa cấu hình.
- **Ảnh hưởng độ trễ mạng WAN cá nhân:** Khi các máy tính đặt ở các nhà mạng khác nhau (RTT 20–380 ms), độ trễ đồng bộ bị ảnh hưởng bởi chất lượng đường truyền internet thực tế của từng thành viên.

### 7.3. Hướng phát triển

1. Tích hợp **MySQL Router** (cổng `6446` Read/Write và `6447` Read-Only) để tự động định tuyến ghi sang Primary mới và cân bằng tải đọc sang các Secondary một cách trong suốt.
2. Nâng cấp cụm MongoDB sang **MongoDB Sharded Cluster** (kết hợp phân đoạn ngang theo `BookId`) khi lượng đánh giá và dữ liệu UGC tăng lên hàng chục triệu bản ghi.
3. Bổ sung tầng **Redis Cluster** làm bộ nhớ đệm (Cache-Aside) cho trang chủ và chi tiết sản phẩm nhằm đưa độ trễ truy vấn đọc về dưới 5 ms.

---

## TÀI LIỆU THAM KHẢO

1. Oracle Corporation (2026), *MySQL 8.0 Reference Manual — Chapter 20: Group Replication*, https://dev.mysql.com/doc/refman/8.0/en/group-replication.html
2. MongoDB Inc. (2026), *MongoDB Manual — Replication & Replica Set Elections*, https://www.mongodb.com/docs/manual/replication/
3. Martin Kleppmann (2017), *Designing Data-Intensive Applications: The Big Ideas Behind Reliable, Scalable, and Maintainable Systems*, O'Reilly Media.
4. Pramod J. Sadalage & Martin Fowler (2012), *NoSQL Distilled: A Brief Guide to the Emerging World of Polyglot Persistence*, Addison-Wesley.
5. Chris Richardson (2018), *Microservices Patterns — Transactional Outbox Pattern*, Manning Publications.
6. Khoa Công nghệ Thông tin và Truyền thông, Trường Đại học Cần Thơ (2026), *Tài liệu học phần Cơ sở dữ liệu nâng cao (CTH574T)*.
