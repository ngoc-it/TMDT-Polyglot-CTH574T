# BÁO CÁO ĐỒ ÁN HỌC PHẦN CƠ SỞ DỮ LIỆU NÂNG CAO (CTH574T)

---

**TRƯỜNG ĐẠI HỌC CẦN THƠ**
**KHOA CÔNG NGHỆ THÔNG TIN VÀ TRUYỀN THÔNG**
**CHƯƠNG TRÌNH ĐÀO TẠO SAU ĐẠI HỌC — CAO HỌC KHÓA 33**

---

## ĐỀ TÀI:

# XÂY DỰNG HỆ THỐNG THƯƠNG MẠI ĐIỆN TỬ PHÂN TÁN ĐA MÔ HÌNH SỬ DỤNG MYSQL GROUP REPLICATION VÀ MONGODB REPLICA SET

- **Học phần:** Cơ sở dữ liệu nâng cao (CTH574T)
- **Giảng viên hướng dẫn:** `[Điền tên Giảng viên]`
- **Nhóm thực hiện (5 học viên):**
  1. `[Họ tên TV1 - Trưởng nhóm]` — MSSV: `[...]` — Kiến trúc tổng thể, Backend API, Transactional Outbox, Host PC1
  2. `[Họ tên TV2]` — MSSV: `[...]` — MySQL Group Replication (Node 2 - PC2), thiết kế DDL & tối ưu chỉ mục
  3. `[Họ tên TV3]` — MSSV: `[...]` — MySQL Group Replication (Node 3 - PC3), kiểm thử ACID & Failover
  4. `[Họ tên TV4]` — MSSV: `[...]` — MongoDB Replica Set (Node 2 - PC4), thiết kế Document & Aggregation
  5. `[Họ tên TV5]` — MSSV: `[...]` — MongoDB Replica Set (Node 3 - PC5), Benchmark hiệu năng & Tổng hợp báo cáo
- **Thời gian thực hiện:** Học kỳ I, năm học 2026–2027

---

## MỤC LỤC

1. [Chương 1: Tổng quan bài toán và Động lực nghiên cứu](#chương-1-tổng-quan-bài-toán-và-động-lực-nghiên-cứu)
2. [Chương 2: Cơ sở lý thuyết về Cơ sở dữ liệu phân tán](#chương-2-cơ-sở-lý-thuyết-về-cơ-sở-dữ-liệu-phân-tán)
3. [Chương 3: Phân tích yêu cầu và Kiến trúc hệ thống 5 nút vật lý](#chương-3-phân-tích-yêu-cầu-và-kiến-trúc-hệ-thống-5-nút-vật-lý)
4. [Chương 4: Thiết kế Cơ sở dữ liệu Đa mô hình và Tối ưu hóa truy vấn](#chương-4-thiết-kế-cơ-sở-dữ-liệu-đa-mô-hình-và-tối-ưu-hóa-truy-vấn)
5. [Chương 5: Triển khai Cụm phân tán và Tích hợp Đa mô hình](#chương-5-triển-khai-cụm-phân-tán-và-tích-hợp-đa-mô-hình)
6. [Chương 6: Kịch bản Kiểm thử, Đo lường Hiệu năng và Đánh giá](#chương-6-kịch-bản-kiểm-thử-đo-lường-hiệu-năng-và-đánh-giá)
7. [Chương 7: Kết luận, Hạn chế và Hướng phát triển](#chương-7-kết-luận-hạn-chế-và-hướng-phát-triển)
8. [Tài liệu tham khảo](#tài-liệu-tham-khảo)

---

## CHƯƠNG 1: TỔNG QUAN BÀI TOÁN VÀ ĐỘNG LỰC NGHIÊN CỨU

### 1.1. Đặt vấn đề

Trong các hệ thống thương mại điện tử (TMĐT) hiện đại, dữ liệu phát sinh có tính chất không đồng nhất cao và yêu cầu khắt khe về độ tin cậy:

1. **Nhóm dữ liệu giao dịch tài chính và kho hàng (OLTP):** Bao gồm thông tin đơn hàng, chi tiết mặt hàng, thanh toán và số lượng tồn kho. Nhóm dữ liệu này bắt buộc phải tuân thủ nghiêm ngặt tính chất **ACID** (*Atomicity, Consistency, Isolation, Durability*) để ngăn chặn tuyệt đối các lỗi như bán vượt tồn kho (*overselling*), sai lệch tổng tiền hoặc mất vết thanh toán khi nhiều khách hàng đặt hàng đồng thời.
2. **Nhóm dữ liệu nội dung do người dùng tạo ra (UGC) và tra cứu nhanh:** Bao gồm bài đánh giá sản phẩm, mảng hình ảnh đính kèm, phản hồi hỏi đáp và danh mục hiển thị. Nhóm dữ liệu này có cấu trúc linh hoạt (*semi-structured/unstructured*), tỷ lệ đọc lớn hơn rất nhiều so với ghi và thay đổi cấu trúc thường xuyên theo từng ngành hàng.

Nếu lưu trữ toàn bộ trên một hệ quản trị CSDL quan hệ (RDBMS) đơn nút truyền thống, hệ thống sẽ đối mặt với ba hạn chế lớn:

- **Điểm lỗi đơn (Single Point of Failure - SPOF):** Khi máy chủ CSDL gặp sự cố phần cứng hoặc mạng, toàn bộ hoạt động kinh doanh bị tê liệt.
- **Lược đồ cứng nhắc (Rigid Schema):** Việc lưu mảng ảnh, thông số động và bình luận lồng nhau trên RDBMS buộc phải tách nhiều bảng trung gian và thực hiện các phép `JOIN` tốn kém.
- **Tranh chấp tài nguyên (Resource Contention):** Tải đọc review/tìm kiếm lớn tranh chấp RAM và khóa bảng với các giao dịch đặt hàng quan trọng.

### 1.2. Giải pháp Polyglot Persistence kết hợp Phân tán

Đề tài áp dụng kiến trúc **Polyglot Persistence** (lưu trữ đa mô hình) kết hợp **nhân bản dữ liệu phân tán (Distributed Replication)** trên mạng LAN gồm 5 máy tính vật lý:

- **MySQL 8.0 Group Replication (Single-Primary, 3 nút):** Đảm nhiệm toàn bộ giao dịch đơn hàng, tồn kho và thanh toán với tính toàn vẹn dữ liệu cao và khả năng tự động bầu chọn Primary mới khi gặp sự cố.
- **MongoDB Replica Set (`rs0`, 3 nút lưu dữ liệu thực):** Đảm nhiệm đánh giá sản phẩm, hình ảnh, hỏi đáp và read-model hiển thị danh mục.
- **Transactional Outbox Pattern:** Đóng vai trò cầu nối đồng bộ bất đồng bộ (*Eventual Consistency*) giữa MySQL và MongoDB mà không vi phạm ranh giới giao dịch ACID của MySQL.

### 1.3. Mục tiêu và Phạm vi đồ án

1. Thiết kế lược đồ dữ liệu chuẩn mực cho cả 2 mô hình (8 bảng MySQL InnoDB và 3 collections MongoDB) kèm hệ thống chỉ mục tối ưu.
2. Triển khai thực tế 2 cụm phân tán độc lập trên 5 máy vật lý trong mạng LAN.
3. Xây dựng ứng dụng web TMĐT hoàn chỉnh (**Nexus Store**) chứng minh truy vấn kết hợp đa mô hình, giao dịch ACID chống âm kho và đồng bộ Outbox.
4. Thực nghiệm kiểm thử sao chép dữ liệu (*Replication*), chịu lỗi (*Automatic Failover*), phân tích định lý **CAP/PACELC** và đo lường hiệu năng định lượng.

---

## CHƯƠNG 2: CƠ SỞ LÝ THUYẾT VỀ CƠ SỞ DỮ LIỆU PHÂN TÁN

### 2.1. Định lý CAP và Mở rộng PACELC

Theo định lý **CAP** (Eric Brewer, 2000; Gilbert & Lynch, 2002), một hệ thống dữ liệu phân tán khi xảy ra phân mảnh mạng (*Partition Tolerance - P*) chỉ có thể đảm bảo tối đa một trong hai tính chất:

- **Consistency (C):** Mọi thao tác đọc đều nhận được dữ liệu ghi mới nhất hoặc báo lỗi.
- **Availability (A):** Mọi yêu cầu gửi tới các nút còn hoạt động đều nhận được phản hồi hợp lệ.

Mô hình mở rộng **PACELC** (Daniel Abadi, 2012) bổ sung thêm sự đánh đổi ngay cả khi mạng bình thường (*Else - E*): hệ thống phải chọn giữa **Độ trễ thấp (Latency - L)** và **Tính nhất quán (Consistency - C)**.

| Thành phần hệ thống                 | Khi có phân mảnh mạng (P)                                                                                                            | Khi mạng bình thường (E)                                                                                        | Cơ chế thực thi                             |
| :-------------------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------ | :--------------------------------------------- |
| **MySQL Group Replication**       | Ưu tiên **CP** (nhóm thiểu số ngừng ghi để tránh Split-Brain)                                                             | Đánh đổi **EC** (cần đa số chứng thực giao dịch trước khi commit)                                 | Giao thức đồng thuận Paxos (XCom)          |
| **MongoDB Replica Set (`rs0`)** | Ưu tiên **CP** cho ghi (chỉ ghi trên Primary có Quorum); hỗ trợ đọc **AP** trên Secondary (`secondaryPreferred`) | Mặc định ưu tiên **EL** khi nhân bản Oplog bất đồng bộ (hoặc **EC** với `w: "majority"`) | Giao thức bầu cử Raft + Oplog Replication   |
| **Cầu nối MySQL -> MongoDB**    | Chấp nhận độ trễ đồng bộ (**Eventual Consistency**)                                                                        | Ưu tiên **EL** cho giao dịch đặt hàng chính                                                            | Transactional Outbox Pattern + `SKIP LOCKED` |

### 2.2. Phân biệt Replication và Sharding

Trong hệ thống CSDL phân tán, có hai chiến lược phân tán dữ liệu cơ bản:

- **Replication (Nhân bản):** Sao chép cùng một tập dữ liệu sang nhiều nút vật lý nhằm tăng tính sẵn sàng cao (*High Availability*), chịu lỗi phần cứng và chia sẻ tải đọc.
- **Sharding (Phân mảnh ngang):** Chia nhỏ tập dữ liệu thành nhiều phần riêng biệt đặt trên các máy khác nhau nhằm mở rộng dung lượng lưu trữ và thông lượng ghi.

Đề tài tập trung vào **Replication** (MySQL Group Replication + MongoDB Replica Set) để giải quyết trọn vẹn bài toán toàn vẹn giao dịch, dự phòng tự động và chịu lỗi theo đúng trọng tâm học phần.

### 2.3. MySQL Group Replication (Paxos / XCom)

MySQL Group Replication hoạt động ở tầng engine **InnoDB**, sử dụng giao thức đồng thuận phân tán dựa trên biến thể của **Paxos** (tích hợp trong tầng truyền thông **XCom** qua cổng `33061`):

- **Yêu cầu bắt buộc:** Bảng phải dùng engine `InnoDB`, có khóa chính (`PRIMARY KEY`), bật `binlog_format = ROW`, `gtid_mode = ON`, `enforce_gtid_consistency = ON`.
- **Chế độ Single-Primary:** Tại một thời điểm chỉ có 1 nút `PRIMARY` nhận ghi; các nút `SECONDARY` ở chế độ `super_read_only = ON` và áp dụng giao dịch đã được nhóm chứng thực (*Certification*).
- **Quy tắc Quorum & Fault Tolerance:** Với cụm gồm $N$ nút:
  $$
  \text{Quorum} = \left\lfloor \frac{N}{2} \right\rfloor + 1, \quad \text{Số nút chịu lỗi tối đa} = \left\lfloor \frac{N - 1}{2} \right\rfloor
  $$

  Do đó, cụm **3 nút** chịu được tối đa **1 nút sập** (2/3 vẫn giữ Quorum); cụm **2 nút** không thể tự bầu Primary nếu 1 nút sập vì $1/2$ không đạt đa số.

### 2.4. MongoDB Replica Set (Raft & Oplog)

MongoDB Replica Set (`rs0`) gồm 1 nút `PRIMARY` và các nút `SECONDARY`:

- Mọi thao tác ghi trên `PRIMARY` được ghi nhận vào collection đặc biệt `local.oplog.rs` (capped collection).
- Các nút `SECONDARY` liên tục kéo (*tail*) các bản ghi từ Oplog của `PRIMARY` và áp dụng bất đồng bộ theo cơ chế lũy đẳng (*idempotent*).
- Khi `PRIMARY` mất kết nối quá ngưỡng *electionTimeoutMillis* (mặc định 10 giây), các nút `SECONDARY` còn lại đạt đa số phiếu sẽ chạy thuật toán bầu cử (biến thể Raft) để bầu ra `PRIMARY` mới dựa trên độ ưu tiên (`priority`) và độ mới của Oplog.

### 2.5. Mẫu hình Transactional Outbox giải quyết bài toán Dual-Write

MySQL và MongoDB là hai hệ quản trị độc lập nên không thể dùng chung một giao dịch ACID (ngoại trừ 2PC rất chậm và dễ treo khóa). Nếu ứng dụng thực hiện ghi trực tiếp vào cả hai CSDL (*Dual-Write*):

- Nếu ghi MySQL thành công nhưng mạng sang MongoDB bị đứt, dữ liệu giữa hai hệ thống sẽ bị lệch vĩnh viễn.

**Giải pháp Transactional Outbox:**

1. Trong cùng **1 giao dịch ACID duy nhất** trên MySQL, ứng dụng vừa ghi nghiệp vụ (`orders`/`products`) vừa chèn 1 bản ghi sự kiện vào bảng `outbox_events` (`status = 'PENDING'`).
2. Một tiến trình nền (**Outbox Worker**) định kỳ quét bảng `outbox_events` bằng câu lệnh `SELECT ... FOR UPDATE SKIP LOCKED`, cập nhật dữ liệu sang MongoDB (`product_catalog_view`) theo cơ chế lũy đẳng (*upsert*), rồi đánh dấu `status = 'PROCESSED'`.
3. Nếu MongoDB tạm thời gặp sự cố, sự kiện vẫn nằm an toàn trong `outbox_events` và tự động thử lại (*retry*) cho đến khi đồng bộ thành công.

---

## CHƯƠNG 3: PHÂN TÍCH YÊU CẦU VÀ KIẾN TRÚC HỆ THỐNG 5 NÚT VẬT LÝ

### 3.1. Phân chia vai trò dữ liệu theo nghiệp vụ

| Nghiệp vụ người dùng                     | CSDL đảm nhiệm | Cơ chế kỹ thuật                                                    |
| :-------------------------------------------- | :---------------- | :--------------------------------------------------------------------- |
| Xem danh sách & lọc danh mục sản phẩm    | MySQL             | Keyset Pagination + Covering Index                                     |
| Xem chi tiết sản phẩm + điểm đánh giá | MySQL + MongoDB   | Polyglot Orchestration (ghép theo `product_id`, có Fallback)       |
| Đặt hàng & Thanh toán mô phỏng          | MySQL             | ACID Transaction + `SELECT ... FOR UPDATE` + ghi Outbox              |
| Thêm sản phẩm mới (Quản trị/Demo)       | MySQL -> MongoDB  | ACID Transaction (`products` + `inventory` + `outbox_events`)    |
| Viết đánh giá & đính kèm hình ảnh    | MongoDB           | Document Insert vào `product_reviews`                               |
| Thống kê tổng hợp đa mô hình           | MySQL + MongoDB   | `GET /api/admin/dashboard` tổng hợp doanh thu & điểm đánh giá |

### 3.2. Kiến trúc triển khai 5 máy tính vật lý (Resource Isolation)

Thay vì cài đặt cả hai hệ quản trị CSDL lên tất cả các máy gây tranh chấp RAM/CPU, nhóm thiết kế mô hình **tách biệt chuyên biệt trên 5 máy vật lý** trong cùng mạng LAN:

```mermaid
flowchart TD
    Client["Trình duyệt Khách hàng / Máy đo tải"] --> App["PC1: Web Server Flask + Outbox Worker (Port 5000)"]

    subgraph MySQL_Cluster["Cụm MySQL Group Replication (Single-Primary - Paxos)"]
        M1["PC1: MySQL Node 1 (PRIMARY - Weight 100)"]
        M2["PC2: MySQL Node 2 (SECONDARY - Weight 80)"]
        M3["PC3: MySQL Node 3 (SECONDARY - Weight 60)"]
        M1 <-->|"Port 33061 (XCom)"| M2
        M1 <-->|"Port 33061 (XCom)"| M3
        M2 <-->|"Port 33061 (XCom)"| M3
    end

    subgraph Mongo_Cluster["Cụm MongoDB Replica Set rs0 (3 Data-Bearing Nodes)"]
        MG1["PC1: MongoDB Node 1 (PRIMARY - Priority 2)"]
        MG4["PC4: MongoDB Node 2 (SECONDARY - Priority 1)"]
        MG5["PC5: MongoDB Node 3 (SECONDARY - Priority 1)"]
        MG1 -->|"Oplog Sync (27017)"| MG4
        MG1 -->|"Oplog Sync (27017)"| MG5
    end

    App -->|"ACID Write / Read (3306)"| M1
    App -->|"Reviews & Read-Model (27017)"| MG1
```

**Bảng phân bổ hạ tầng 5 máy:**

| Máy vật lý | Thành viên phụ trách | Dịch vụ cài đặt                               | Vai trò trong cụm phân tán                                       |
| :-----------: | :----------------------- | :------------------------------------------------- | :------------------------------------------------------------------- |
| **PC1** | TV1 (Trưởng nhóm)     | Flask Backend + Frontend + MySQL 8.0 + MongoDB 9.0 | Application Host + MySQL Node 1 (Primary) + MongoDB Node 1 (Primary) |
| **PC2** | TV2                      | Chỉ MySQL Server 8.0                              | MySQL Node 2 (Secondary, sẵn sàng lên Primary)                    |
| **PC3** | TV3                      | Chỉ MySQL Server 8.0                              | MySQL Node 3 (Secondary, duy trì Quorum 3 nút)                     |
| **PC4** | TV4                      | Chỉ MongoDB Server + Compass                      | MongoDB Node 2 (Secondary, lưu dữ liệu thật)                     |
| **PC5** | TV5                      | Chỉ MongoDB Server + Compass                      | MongoDB Node 3 (Secondary, duy trì Quorum 3 nút)                   |

### 3.3. Kiến trúc phần mềm phân tầng (Layered Enterprise Architecture)

- **Tầng Core (`backend/core/`):** Quản lý cấu hình tập trung (`config.py`), Connection Pooling cho MySQL (`MySQLConnectionPool`) và MongoDB (`MongoClient` pool), ngoại lệ nghiệp vụ (`exceptions.py`).
- **Tầng Repository (`backend/repositories/`):** Tách biệt hoàn toàn DAO của MySQL (`ProductRepository`, `OrderRepository`, `OutboxRepository`) và MongoDB (`ReviewRepository`).
- **Tầng Service (`backend/services/`):** Điều phối đa mô hình (`ProductService`), quản lý giao dịch ACID (`OrderService`), kiểm tra nghiệp vụ đánh giá (`ReviewService`).
- **Tầng Controller (`backend/controllers/`):** Cung cấp REST API theo Flask Blueprints (`/api/products`, `/api/orders`, `/api/admin`, `/api/health`).
- **Tầng Worker (`backend/workers/`):** Luồng chạy nền `OutboxWorkerService` đồng bộ sự kiện từ MySQL sang MongoDB.
- **Tầng Frontend (`frontend/src/`):** Thiết kế hướng thành phần bằng ES Modules thuần (`Header`, `Hero`, `ProductCard`, `ProductDetailModal`, `CartDrawer`, `OrderHistory`, `ConsoleDrawer`), quản lý trạng thái tập trung qua Reactive Store (`store.js`).

---

## CHƯƠNG 4: THIẾT KẾ CƠ SỞ DỮ LIỆU ĐA MÔ HÌNH VÀ TỐI ƯU HÓA TRUY VẤN

### 4.1. Thiết kế lược đồ MySQL (`ecommerce_db` — 8 bảng InnoDB)

```mermaid
erDiagram
    CATEGORIES ||--o{ PRODUCTS : "phan_loai"
    PRODUCTS ||--|| INVENTORY : "ton_kho"
    USERS ||--o{ ORDERS : "dat_hang"
    ORDERS ||--|{ ORDER_ITEMS : "gom_co"
    PRODUCTS ||--o{ ORDER_ITEMS : "thuoc_ve"
    ORDERS ||--o{ PAYMENTS : "thanh_toan"

    CATEGORIES {
        int category_id PK
        varchar name UK
        text description
    }
    PRODUCTS {
        int product_id PK
        int category_id FK
        varchar sku UK
        varchar name
        decimal base_price
        enum status
    }
    INVENTORY {
        int product_id PK
        int quantity_available
        int quantity_reserved
        timestamp last_updated
    }
    USERS {
        int user_id PK
        varchar full_name
        varchar email UK
    }
    ORDERS {
        int order_id PK
        int user_id FK
        decimal total_amount
        enum order_status
    }
    ORDER_ITEMS {
        int order_item_id PK
        int order_id FK
        int product_id FK
        int quantity
        decimal unit_price
    }
    PAYMENTS {
        int payment_id PK
        int order_id FK
        decimal amount
        enum payment_method
        varchar transaction_code UK
    }
    OUTBOX_EVENTS {
        varchar event_id PK
        varchar aggregate_type
        varchar aggregate_id
        varchar event_type
        json payload
        enum status
        int retry_count
    }
```

**Các nguyên tắc thiết kế CSDL nâng cao đã áp dụng trên MySQL:**

1. **Không sử dụng `SELECT *`:** Toàn bộ truy vấn trong Repository đều khai báo rõ danh sách cột cần chiếu (*explicit column projection*) để giảm băng thông mạng LAN và tận dụng chỉ mục bao phủ.
2. **Hệ thống chỉ mục bao phủ và phức hợp:**
   - `idx_products_status_cat_id (status, category_id, product_id)`: Tối ưu hóa lọc sản phẩm theo trạng thái và danh mục.
   - `idx_inventory_product_qty (product_id, quantity_available)`: Hỗ trợ kiểm tra tồn kho và khóa dòng nhanh.
   - `idx_orders_user_created (user_id, created_at DESC)`: Tăng tốc truy vấn lịch sử đơn hàng theo người dùng.
   - `idx_outbox_poll_status_retry (status, retry_count, created_at)`: Chuyên biệt cho Outbox Worker quét sự kiện `PENDING`.
3. **Phân trang Keyset Pagination $O(1)$:** Sử dụng điều kiện `WHERE p.product_id > %s ORDER BY p.product_id ASC LIMIT %s` đi thẳng trên B+Tree Primary Key thay cho `OFFSET` có độ phức tạp $O(N)$.
4. **Kiểm soát đồng tranh (Concurrency Control):**
   - Khi đặt hàng: sử dụng khóa bi quan `SELECT quantity_available FROM inventory WHERE product_id = %s FOR UPDATE` trong giao dịch để chống bán âm tồn kho.
   - Khi chạy Outbox Worker: sử dụng `SELECT ... FROM outbox_events WHERE status = 'PENDING' ... FOR UPDATE SKIP LOCKED` cho phép mở rộng nhiều worker chạy song song mà không xảy ra deadlock.

### 4.2. Thiết kế lược đồ MongoDB (`ecommerce_nosql` — 3 collections)

1. **`product_reviews`:** Lưu trữ đánh giá sản phẩm, mảng hình ảnh và phản hồi phi cấu trúc.
   ```json
   {
     "_id": "REV_001",
     "product_id": 101,
     "user_id": 1,
     "user_name": "Nguyen Van A",
     "rating": 5,
     "title": "Chong on dinh cao",
     "comment": "Am thanh hay, deo lau khong dau tai.",
     "images": ["https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=500"],
     "helpful_votes": 15,
     "created_at": "2026-11-17T14:00:00Z"
   }
   ```

   - Chỉ mục phức hợp: `idx_reviews_polyglot_covering ({ product_id: 1, rating: -1, created_at: -1 })` và `idx_reviews_user ({ user_id: 1 })`.
   - **Tối ưu Aggregation Pipeline:** Thực hiện `$match` theo `product_id` (tận dụng index) -> `$project: { rating: 1 }` (loại bỏ mảng ảnh và chuỗi văn bản nặng khỏi RAM) -> `$group` tính `average_rating` và `total_reviews`.
2. **`product_comments`:** Lưu hỏi đáp và bình luận tự do theo `product_id` (chỉ mục `idx_comments_product`).
3. **`product_catalog_view`:** Read-model phi chuẩn hóa được đồng bộ từ MySQL qua Outbox Worker (`_id` = `product_id`, `name`, `price`, `total_sold`, `last_synced_at`), phục vụ lọc nhanh theo danh mục, giá và sản phẩm bán chạy (`idx_catalog_cat_price`, `idx_catalog_bestseller`).

---

## CHƯƠNG 5: TRIỂN KHAI CỤM PHÂN TÁN VÀ TÍCH HỢP ĐA MÔ HÌNH

### 5.1. Chuẩn hóa hạ tầng mạng LAN và Tường lửa

Nhóm xây dựng sẵn bộ công cụ tự động hóa trong thư mục `deploy/` nhằm rút ngắn thời gian triển khai cụm 5 máy xuống dưới 15 phút:

- **`deploy/setup_firewall.bat`:** Mở đồng loạt các cổng Inbound trên Windows Firewall gồm `3306` (MySQL SQL), `33061` (MySQL Group Replication XCom/Paxos), `27017` (MongoDB Replica Set), `5000` (Web/API Flask) và cho phép gói tin `ICMPv4` (Ping LAN).

### 5.2. Triển khai cụm MySQL Group Replication (PC1, PC2, PC3)

1. **Cấu hình động từng nút:** Chạy `deploy/enable_mysql_group_replication.bat` (gọi `configure_mysql_node.ps1`) trên từng máy. Script tự phát hiện IP LAN, sao lưu `my.ini.bak`, thiết lập `server_id` duy nhất (1, 2, 3), `member_weight` (100, 80, 60), `gtid_mode = ON`, `plugin_load_add = 'group_replication.dll'`, danh sách `group_seeds` và khởi động lại dịch vụ `MySQL80`.
2. **Khởi sinh và gia nhập cụm:** Chạy `deploy/quan_ly_cum_mysql.bat` trên PC1:
   - Chọn `[2]` để tạo user `repl`, cấu hình kênh `group_replication_recovery` và chạy `SET GLOBAL group_replication_bootstrap_group=ON; START GROUP_REPLICATION;`.
   - Chọn `[3]` nhập danh sách IP của PC2, PC3 để gia nhập cụm tự động.
   - Chọn `[1]` kiểm tra bảng `performance_schema.replication_group_members` xác nhận cả 3 nút ở trạng thái `ONLINE`.

### 5.3. Triển khai cụm MongoDB Replica Set (PC1, PC4, PC5)

1. **Kích hoạt chế độ Replica Set:** Chạy `deploy/enable_mongo_replica_set.bat` (gọi `configure_mongod.ps1`) trên cả 3 máy để cấu hình `net.bindIp: 0.0.0.0`, `replication.replSetName: rs0` và khởi động lại dịch vụ `MongoDB`.
2. **Quản trị cụm động:** Chạy `deploy/quan_ly_cum_mongo.bat` trên PC1 để thêm từng máy thành viên (`replSetReconfig`), kiểm tra trạng thái (`replSetGetStatus`) và đo độ trễ đồng bộ Oplog sang toàn bộ các nút Secondary.

### 5.4. Tích hợp Đa mô hình và Cơ chế Chịu lỗi tại tầng Ứng dụng

```mermaid
sequenceDiagram
    participant U as Khach hang
    participant API as Flask Backend (PC1)
    participant MySQL as MySQL Primary (PC1)
    participant Worker as Outbox Worker
    participant Mongo as MongoDB Primary (PC1)

    U->>API: POST /api/orders (Dat hang)
    API->>MySQL: BEGIN TRANSACTION + SELECT inventory FOR UPDATE
    MySQL-->>API: Khoa dong & Kiem tra ton kho hop le
    API->>MySQL: UPDATE inventory + INSERT orders, order_items, payments, outbox_events
    API->>MySQL: COMMIT (ACID)
    API-->>U: 201 Created (Ma don hang + Ma GD)

    loop Dinh ky 1.5s
        Worker->>MySQL: SELECT outbox_events FOR UPDATE SKIP LOCKED
        Worker->>Mongo: Upsert product_catalog_view ($inc total_sold)
        Worker->>MySQL: UPDATE outbox_events SET status='PROCESSED'
    end
```

**Các API trọng tâm chứng minh tích hợp đa mô hình:**

- `GET /api/products/<id>`: Kết hợp thông tin sản phẩm & tồn kho từ MySQL với điểm đánh giá trung bình & danh sách review từ MongoDB. Khi cụm MongoDB tạm thời gián đoạn (đang Failover), API kích hoạt cơ chế **Fallback** trả về dữ liệu MySQL cùng cờ `MONGODB_TEMPORARY_UNAVAILABLE`, không làm sập trang bán hàng.
- `POST /api/products`: Thêm sản phẩm mới từ giao diện quản trị vào `products`, `inventory` và `outbox_events` (`PRODUCT_CREATED`) trong cùng 1 giao dịch ACID, phục vụ demo trực tiếp sao chép MySQL và đồng bộ Outbox sang MongoDB.
- `GET /api/admin/dashboard`: Truy vấn tổng hợp đa mô hình trả về doanh thu, tổng số đơn, tồn kho (MySQL) kết hợp tổng đánh giá, điểm trung bình, số mặt hàng đã đồng bộ (MongoDB) kèm thời gian truy vấn thực tế (`query_time_ms`).

---

## CHƯƠNG 6: KỊCH BẢN KIỂM THỬ, ĐO LƯỜNG HIỆU NĂNG VÀ ĐÁNH GIÁ

### 6.1. Danh mục kịch bản kiểm thử (TC01 – TC10)

|     Mã TC     | Nhóm kiểm thử         | Kịch bản thực hiện                                                                            | Kết quả kỳ vọng                                                                                        |       Trạng thái hiện tại       |
| :------------: | :----------------------- | :------------------------------------------------------------------------------------------------ | :--------------------------------------------------------------------------------------------------------- | :---------------------------------: |
| **TC01** | Tích hợp ACID          | Đặt hàng qua `POST /api/orders`, kiểm tra trừ kho & ghi thanh toán (`test_pipeline.py`) | Đơn hàng lưu thành công, tồn kho giảm chính xác, sinh bản ghi `outbox_events`                 |    **ĐẠT** (Exit code 0)    |
| **TC02** | Chống âm kho           | Gửi nhiều request đặt vượt số lượng tồn kho còn lại                                   | Chỉ giao dịch hợp lệ thành công; giao dịch vượt kho rollback (`InsufficientStockException`)     |           **ĐẠT**           |
| **TC03** | Transactional Outbox     | Chạy `OutboxWorkerService.process_pending_batch()`                                             | Sự kiện chuyển sang `PROCESSED`, `product_catalog_view` trong MongoDB tăng `total_sold`          |           **ĐẠT**           |
| **TC04** | Polyglot Query           | Gọi `GET /api/products/101` và `GET /api/admin/dashboard`                                   | Trả dữ liệu hợp nhất MySQL + MongoDB; khi MongoDB ngắt vẫn trả dữ liệu MySQL (Fallback)          |           **ĐẠT**           |
| **TC05** | MongoDB Replication      | Ghi 1 review trên PC1 (`192.168.1.173`), kiểm tra trên PC2 (`192.168.1.82`)                | Bản ghi tự động đồng bộ sang PC2 qua Oplog                                                          | **ĐẠT (2 máy: 259.84 ms)** |
| **TC06** | MySQL Replication        | Thêm sản phẩm/đơn hàng trên PC1, kiểm tra trên PC2 và PC3                               | Dữ liệu xuất hiện đồng nhất trên cả 3 nút MySQL                                                  |  *Chờ chạy trên cụm 3 nút*  |
| **TC07** | Ngắt MySQL Secondary    | Tắt `MySQL80` trên PC3                                                                        | Cụm vẫn còn 2/3 nút (đủ Quorum), đặt hàng trên PC1 vẫn bình thường                           |  *Chờ chạy trên cụm 3 nút*  |
| **TC08** | Failover MySQL Primary   | Tắt `MySQL80` trên PC1 khi đang chạy `test_mysql_failover.py`                             | PC2 tự động lên `PRIMARY`, RPO = 0 (không mất đơn hàng trước sự cố), ghi được đơn mới |  *Chờ chạy trên cụm 3 nút*  |
| **TC09** | Failover MongoDB Primary | Chạy `test_mongo_failover.py --mode stepdown` và `--mode crash`                             | Cụm bầu `PRIMARY` mới tự động, dữ liệu review trước sự cố còn nguyên vẹn                  |  *Chờ chạy trên cụm 3 nút*  |
| **TC10** | Split-Brain / Quorum     | Ngắt đồng thời 2 nút trong cụm 3 nút                                                       | Nút thiểu số (1/3) tự động chặn ghi (`read-only`), ngăn chặn triệt để Split-Brain            |  *Chờ chạy trên cụm 3 nút*  |

### 6.2. Kết quả thực nghiệm đã thu thập (Giai đoạn kiểm thử 1–2 máy)

1. **Kiểm thử luồng tích hợp đầu-cuối (`tests/integration/test_pipeline.py`):**
   - Truy vấn danh mục Keyset Pagination trên MySQL Pool: thành công (5 sản phẩm).
   - Truy vấn Polyglot Orchestration (MySQL + MongoDB): thành công.
   - Giao dịch đặt hàng ACID với khóa dòng `FOR UPDATE` trừ tồn kho và ghi sự kiện Outbox: thành công.
   - Đồng bộ Outbox Worker (`SKIP LOCKED`) sang `product_catalog_view` trong MongoDB: thành công (`1/1` sự kiện).
2. **Kiểm thử nhân bản vật lý MongoDB Replica Set giữa 2 máy qua Wi-Fi LAN:**
   - **Cấu hình:** PC1 (`192.168.1.173:27017` — `PRIMARY`) và PC2 (`192.168.1.82:27017` — `SECONDARY`).
   - **Thời gian ghi trên Primary:** `80.03 ms`.
   - **Độ trễ sao chép thực tế (Replication Lag PC1 -> PC2):** `259.84 ms` (bản ghi kiểm chứng `TEST_C9A93FF8` xuất hiện đầy đủ trên ổ cứng PC2).

### 6.3. Bảng tổng hợp số liệu đo hiệu năng và chịu lỗi (Điền sau buổi thực nghiệm cụm 5 máy)

#### Bảng 6.1: So sánh Độ trễ truy vấn Cục bộ (Baseline) và Cụm phân tán (LAN 5 máy)

| Phép đo truy vấn                                  | Đơn nút cục bộ — Avg (ms) | Đơn nút cục bộ — P95 (ms) | Cụm phân tán — Avg (ms) | Cụm phân tán — P95 (ms) | Ghi chú đánh giá             |
| :--------------------------------------------------- | :-----------------------------: | :-----------------------------: | :-------------------------: | :-------------------------: | :------------------------------- |
| Đọc danh sách sản phẩm (MySQL Keyset)           |         `[Chờ đo]`         |         `[Chờ đo]`         |       `[Chờ đo]`       |       `[Chờ đo]`       | Ảnh hưởng độ trễ mạng LAN |
| Đọc đánh giá sản phẩm (MongoDB)               |         `[Chờ đo]`         |         `[Chờ đo]`         |       `[Chờ đo]`       |       `[Chờ đo]`       | Aggregation trên index          |
| Truy vấn kết hợp Polyglot (`GET /products/:id`) |         `[Chờ đo]`         |         `[Chờ đo]`         |       `[Chờ đo]`       |       `[Chờ đo]`       | Tổng thời gian 2 CSDL          |
| Giao dịch đặt hàng ACID (`POST /orders`)       |         `[Chờ đo]`         |         `[Chờ đo]`         |       `[Chờ đo]`       |       `[Chờ đo]`       | Chi phí đồng thuận Paxos     |

#### Bảng 6.2: Kết quả thực nghiệm Failover và Độ trễ nhân bản (Từ `tests/failover/failover_results.csv`)

| Hệ thống cụm                            | Số nút |  Primary cũ -> Primary mới  | Replication Lag (ms) | Thời gian bầu cử Failover (ms) | Mất dữ liệu (RPO) | Ghi được sau Failover |
| :----------------------------------------- | :------: | :---------------------------: | :------------------: | :-------------------------------: | :------------------: | :----------------------: |
| **MongoDB Replica Set (2 máy)**     |    2    | `192.168.1.173` (Test sync) |      `259.84`      |  *(Cần >= 3 nút để bầu)*  |        `0`        |           N/A           |
| **MongoDB Replica Set (StepDown)**   |    3    |        `[Chờ đo]`        |    `[Chờ đo]`    |          `[Chờ đo]`          |    `[Chờ đo]`    |      `[Chờ đo]`      |
| **MongoDB Replica Set (Hard Crash)** |    3    |        `[Chờ đo]`        |    `[Chờ đo]`    |          `[Chờ đo]`          |    `[Chờ đo]`    |      `[Chờ đo]`      |
| **MySQL Group Replication (Crash)**  |    3    |        `[Chờ đo]`        |    `[Chờ đo]`    |          `[Chờ đo]`          |    `[Chờ đo]`    |      `[Chờ đo]`      |

### 6.4. Danh mục ảnh chụp minh chứng bắt buộc chèn vào bản Word

Khi hoàn tất buổi thực nghiệm 5 máy, nhóm cần chụp và chèn 6 ảnh sau vào mục `docs/screenshots/`:

1. `01_mysql_gr_members.png`: Kết quả lệnh `SELECT * FROM performance_schema.replication_group_members;` hiển thị đủ 3 nút `ONLINE`.
2. `02_mongo_rs_status.png`: Kết quả `quan_ly_cum_mongo.bat` (chọn mục 1) hiển thị đủ 3 nút (`1 PRIMARY`, `2 SECONDARY`).
3. `03_replication_proof.png`: Thêm 1 sản phẩm trên web PC1 -> mở MySQL Workbench trên PC2 và PC3 thấy ngay sản phẩm vừa thêm.
4. `04_polyglot_dashboard.png`: Giao diện **Nexus Store** kèm ngăn kéo quản trị hiển thị thống kê đa mô hình MySQL + MongoDB và bảng Outbox `PROCESSED`.
5. `05_failover_mysql.png`: Output của `test_mysql_failover.py` cho thấy thời gian bầu cử Primary mới và xác nhận `RPO = 0`.
6. `06_failover_mongo.png`: Output của `test_mongo_failover.py` cho thấy thời gian bầu cử Raft mới và ghi thành công trên Primary mới.

---

## CHƯƠNG 7: KẾT LUẬN, HẠN CHẾ VÀ HƯỚNG PHÁT TRIỂN

### 7.1. Kết luận

Đồ án đã thiết kế và hiện thực thành công hệ thống Thương mại Điện tử phân tán đa mô hình (**Polyglot Persistence**) kết hợp **MySQL Group Replication** và **MongoDB Replica Set**:

- Giải quyết triệt để bài toán toàn vẹn giao dịch ACID (khóa dòng chống âm kho, `DECIMAL`, InnoDB) song hành cùng khả năng lưu trữ linh hoạt dữ liệu phi cấu trúc (đánh giá, hình ảnh, read-model).
- Áp dụng thành công mẫu hình **Transactional Outbox Pattern** với `FOR UPDATE SKIP LOCKED`, đảm bảo tính nhất quán cuối cùng giữa hai hệ quản trị CSDL độc lập mà không xảy ra lỗi *Dual-Write*.
- Tối ưu hóa tầng truy vấn theo chuẩn CSDL nâng cao (Keyset Pagination, Covering Index, Aggregation Pipeline tối ưu trên RAM) và đóng gói đầy đủ bộ công cụ triển khai tự động, đo kiểm Failover cho 5 máy vật lý.

### 7.2. Hạn chế hiện tại

- **Single Point of Failure tại tầng Ứng dụng:** Hiện tại Backend Flask chạy trên duy nhất PC1 và kết nối trực tiếp tới IP của MySQL Primary; khi MySQL bầu Primary mới, cần có lớp định tuyến trung gian để ứng dụng tự động chuyển hướng kết nối ghi mà không cần đổi cấu hình.
- **Môi trường mạng Wi-Fi:** Thử nghiệm trên mạng Wi-Fi dân dụng có thể xuất hiện biến động độ trễ mạng (*jitter*) cao hơn so với hạ tầng Switch Gigabit dây LAN trong trung tâm dữ liệu.

### 7.3. Hướng phát triển

1. Tích hợp **MySQL Router** (trong bộ MySQL InnoDB Cluster) để tự động định tuyến truy vấn ghi tới nút `PRIMARY` mới và cân bằng tải truy vấn đọc sang các nút `SECONDARY`.
2. Nâng cấp cơ chế đồng bộ Outbox từ Polling sang **Change Data Capture (CDC)** sử dụng **Debezium + Apache Kafka** nhằm giảm độ trễ đồng bộ xuống mức dưới 10 ms ở quy mô hàng chục nghìn giao dịch/giây.
3. Triển khai **Sharding** trên MongoDB cho collection `product_reviews` khi dữ liệu người dùng vượt ngưỡng hàng trăm triệu tài liệu.

---

## TÀI LIỆU THAM KHẢO

1. Martin Kleppmann (2017). *Designing Data-Intensive Applications: The Big Ideas Behind Reliable, Scalable, and Maintainable Systems*. O'Reilly Media.
2. Eric Brewer (2012). *CAP Twelve Years Later: How the "Rules" Have Changed*. IEEE Computer, 45(2), 23–29.
3. Daniel J. Abadi (2012). *Consistency Tradeoffs in Modern Distributed Database System Design: CAP is Only Part of the Story*. IEEE Computer, 45(2), 37–42.
4. Oracle Corporation (2026). *MySQL 8.0 Reference Manual — Chapter 20: Group Replication*. https://dev.mysql.com/doc/refman/8.0/en/group-replication.html
5. MongoDB Inc. (2026). *MongoDB Manual — Replication & Replica Set Elections*. https://www.mongodb.com/docs/manual/replication/
6. Chris Richardson (2018). *Microservices Patterns: With Examples in Java — Transactional Outbox Pattern*. Manning Publications.
