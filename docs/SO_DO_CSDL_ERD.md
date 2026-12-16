# SƠ ĐỒ CƠ SỞ DỮ LIỆU (ERD) — HỆ THỐNG IBOOKSTORE POLYGLOT

## 1. Sơ đồ ERD — MySQL Group Replication (`ecommerce_db`: 10 bảng InnoDB, 8 Khóa ngoại)

```mermaid
erDiagram
    Categories {
        int Id PK
        varchar CategoryCode
        varchar CategoryName
        text Description
        bool IsActive
        datetime CreatedDate
        datetime UpdatedDate
    }

    Books {
        int Id PK
        varchar BookId
        varchar BookName
        int CategoryId FK
        varchar CategoryName
        varchar Author
        varchar Publisher
        int Price
        int PriceDiscount
        int Quantity
        int SoldQuantity
        varchar BookImage
        text Description
        bool IsActive
    }

    Users {
        int Id PK
        varchar UserName
        varchar FirstName
        varchar LastName
        varchar Email
        varchar Password
        varchar PhoneNumber
        varchar Address
        int Role
        bool IsActive
    }

    Carts {
        int Id PK
        int UserId FK
        int BookId FK
        int Quantity
        datetime CreatedDate
    }

    Deliveries {
        int Id PK
        varchar DeliveryName
        int Cost
        bool IsActive
    }

    Vouchers {
        int Id PK
        varchar VoucherCode
        varchar VoucherName
        int Quantity
        int UsedNumber
        int Discount
        int MinAmount
        bool IsActive
    }

    Orders {
        int Id PK
        int UserId FK
        varchar OrderCode
        int DeliveryId FK
        int VoucherId
        int ShipCost
        int Discount
        int TotalMoney
        int Status
        varchar CustomerName
        varchar PhoneNumber
        text CustomerAddress
        int PaymentType
        varchar PaymentName
        datetime CreatedDate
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
        varchar PaymentMethod
        varchar PaymentStatus
        varchar TransactionCode UK
        datetime CreatedDate
    }

    OutboxEvents {
        bigint EventId PK
        varchar AggregateType
        varchar AggregateId
        varchar EventType
        json Payload
        varchar Status
        int RetryCount
        datetime CreatedAt
        datetime ProcessedAt
    }

    Categories ||--o{ Books : "has"
    Users ||--o{ Carts : "adds"
    Books ||--o{ Carts : "in"
    Users ||--o{ Orders : "places"
    Deliveries ||--o{ Orders : "ships"
    Vouchers |o--o{ Orders : "applies (optional)"
    Orders ||--|{ OrderDetails : "contains"
    Books ||--o{ OrderDetails : "ordered_in"
    Orders ||--o{ Payments : "paid_by"
    Orders ||--o{ OutboxEvents : "emits_event"
```

---

## 2. Sơ đồ Liên kết Đa mô hình (MySQL <-> MongoDB `ecommerce_nosql`)

```mermaid
flowchart LR
    subgraph MySQL["MySQL Group Replication (PC1-PC2-PC3) - ecommerce_db"]
        B["Books (Id, BookName, Price, Quantity)"]
        U["Users (Id, UserName, Email)"]
        O["Orders + OrderDetails + Payments (ACID)"]
        OB["OutboxEvents (FOR UPDATE SKIP LOCKED)"]
    end

    subgraph Worker["ASP.NET Core 8 - OutboxBackgroundService"]
        W["Dong bo Eventual Consistency"]
    end

    subgraph Mongo["MongoDB Replica Set rs0 (PC1-PC4-PC5) - ecommerce_nosql"]
        BR["book_reviews (BookId, UserId, Rating, Comment, Images[], Replies[])"]
        BCV["book_catalog_view (BookId, SoldQuantity, LastOrderCode)"]
        NW["news (Title, Content, Image)"]
        CT["contacts (FullName, Email, Subject, Message)"]
        CNT["_counters (auto-increment sequence)"]
    end

    B -. "Tham chieu logic (BookId)" .-> BR
    U -. "Tham chieu logic (UserId)" .-> BR
    O --> OB
    OB --> W
    W --> BCV
```

---

## 3. Cách xuất ảnh Diagram đẹp cho Báo cáo / Slide

1. **Xuất trực tiếp từ MySQL Workbench (Khuyên dùng — chứng minh CSDL chạy thật):**
   - Mở **MySQL Workbench** -> kết nối vào `10.179.137.150:3306` (`root`).
   - Trên thanh menu chọn **Database** -> **Reverse Engineer...** (phím tắt `Ctrl + R`).
   - Bấm **Next** -> nhập mật khẩu `Abc@123456` -> tick chọn schema **`ecommerce_db`** -> bấm **Next -> Execute -> Finish**.
   - Workbench sẽ tự động vẽ sơ đồ **EER Diagram** đủ 10 bảng và 8 đường nối khóa ngoại! Bạn bấm **File -> Export -> Export as PNG** để lưu ảnh chèn vào Word/Slide.
2. **Xuất từ Mermaid Live (vẽ cả MySQL + MongoDB):**
   - Copy đoạn mã `mermaid` ở Mục 1 hoặc Mục 2 dán vào trang https://mermaid.live -> bấm **Export PNG / SVG**.
