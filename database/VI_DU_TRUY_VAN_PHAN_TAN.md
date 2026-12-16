# VÍ DỤ TRUY VẤN PHÂN TÁN & ĐA MÔ HÌNH (IBOOKSTORE — CTH574T)

Tài liệu tổng hợp các câu lệnh truy vấn phân tán thực tế sử dụng trên cụm 5 máy ZeroTier (`TMDT-Cluster`):
- **Cụm MySQL 8.0 Group Replication (`ecommerce_db`):** PC1 (`10.179.137.150`), PC2 (`10.179.137.14`), PC3 (`10.179.137.70`)
- **Cụm MongoDB 9.0 Replica Set `rs0` (`ecommerce_nosql`):** PC1 (`10.179.137.150`), PC4 (`10.179.137.99`), PC5 (`10.179.137.231`)

---

## 1. Truy vấn giám sát & kiểm chứng Cụm MySQL Group Replication (Paxos)

### 1.1. Xem danh sách thành viên, vai trò (`PRIMARY`/`SECONDARY`) và trạng thái `ONLINE`
```sql
SELECT MEMBER_ID, MEMBER_HOST, MEMBER_PORT, MEMBER_STATE, MEMBER_ROLE, MEMBER_VERSION
FROM performance_schema.replication_group_members
ORDER BY MEMBER_ROLE ASC, MEMBER_HOST ASC;
```

### 1.2. Kiểm tra tính đồng nhất giao dịch toàn cục (GTID) giữa PC1, PC2 và PC3
```sql
SELECT @@hostname AS node_name, @@server_id, @@super_read_only, @@gtid_executed;
```

### 1.3. Giao dịch đặt hàng ACID với khóa mức dòng (`SELECT ... FOR UPDATE`) & Transactional Outbox
```sql
START TRANSACTION;

-- 1. Khoa muc dong sach Id = 1 chong ban am ton kho khi nhieu khach dat cung luc
SELECT Id, BookName, Quantity, SoldQuantity, Price
FROM ecommerce_db.Books
WHERE Id = 1
FOR UPDATE;

-- 2. Tru ton kho va cong so luong da ban
UPDATE ecommerce_db.Books
SET Quantity = Quantity - 1, SoldQuantity = SoldQuantity + 1, UpdatedDate = UTC_TIMESTAMP(6)
WHERE Id = 1 AND Quantity >= 1;

-- 3. Ghi don hang, thanh toan va su kien Outbox trong CUNG 1 giao dich ACID
INSERT INTO ecommerce_db.Orders (
    UserId, OrderCode, DeliveryId, ShipCost, Discount, TotalMoney, Status,
    CustomerName, PhoneNumber, CustomerAddress, PaymentType, PaymentName, CreatedDate, UpdatedDate
) VALUES (
    2, 'ORD_DEMO_001', 1, 20000, 0, 270000, 1,
    'Nguyen Van A', '0909123456', 'Can Tho', 1, 'COD', UTC_TIMESTAMP(6), UTC_TIMESTAMP(6)
);

SET @new_order_id = LAST_INSERT_ID();

INSERT INTO ecommerce_db.Payments (
    OrderId, Amount, PaymentMethod, PaymentStatus, TransactionCode, CreatedDate, UpdatedDate
) VALUES (
    @new_order_id, 270000.00, 'COD', 'SUCCESS', 'TXN_DEMO_001', UTC_TIMESTAMP(6), UTC_TIMESTAMP(6)
);

INSERT INTO ecommerce_db.OutboxEvents (
    AggregateType, AggregateId, EventType, Payload, Status, RetryCount, CreatedAt
) VALUES (
    'Order', CAST(@new_order_id AS CHAR), 'OrderCreated',
    JSON_OBJECT('order_id', @new_order_id, 'book_id', 1, 'quantity', 1),
    'PENDING', 0, UTC_TIMESTAMP(6)
);

COMMIT;
```

### 1.4. Truy vấn hàng đợi Outbox không khóa chờ (`FOR UPDATE SKIP LOCKED`)
```sql
SELECT EventId, AggregateType, AggregateId, EventType, Payload, Status, RetryCount, CreatedAt
FROM ecommerce_db.OutboxEvents
WHERE Status = 'PENDING' AND RetryCount < 5
ORDER BY CreatedAt ASC
LIMIT 25
FOR UPDATE SKIP LOCKED;
```

---

## 2. Truy vấn giám sát & phân tích Cụm MongoDB Replica Set `rs0` (Raft)

### 2.1. Kiểm tra trạng thái 3 nút (`PRIMARY` / `SECONDARY` / `health`)
```js
rs.status().members.map(m => ({
  id: m._id,
  host: m.name,
  state: m.stateStr,
  health: m.health,
  optime: m.optimeDate
}));
```

### 2.2. Đọc dữ liệu phân tán trên nút Secondary (PC4 hoặc PC5)
```js
// Cho phep doc tren Secondary trong mongosh
db.getMongo().setReadPref("secondaryPreferred");
use("ecommerce_nosql");
db.book_reviews.find({ BookId: 1, Status: 1 }).sort({ CreatedDate: -1 }).toArray();
```

### 2.3. Aggregation Pipeline: Thống kê điểm đánh giá trung bình và tổng lượt đánh giá theo từng sách
```js
use("ecommerce_nosql");
db.book_reviews.aggregate([
  { $match: { Status: 1 } },
  {
    $group: {
      _id: "$BookId",
      avgRating: { $avg: "$Rating" },
      totalReviews: { $sum: 1 },
      totalImages: { $sum: { $size: { $ifNull: ["$Images", []] } } }
    }
  },
  { $sort: { avgRating: -1, totalReviews: -1 } }
]);
```

### 2.4. Kiểm chứng đồng bộ từ MySQL Outbox sang MongoDB `book_catalog_view`
```js
use("ecommerce_nosql");
db.book_catalog_view.find({}, { _id: 1, book_name: 1, total_sold: 1, last_synced_at: 1 }).toArray();
```

---

## 3. Truy vấn kết hợp Đa mô hình (Polyglot REST APIs trên IBookStore)

1. **Kiểm tra sức khỏe 2 cụm:** `GET http://10.179.137.150:5000/api/health`
2. **Giám sát song song 5 máy ZeroTier:** `GET http://10.179.137.150:5000/api/admin/cluster-nodes`
3. **Thống kê tổng hợp MySQL + MongoDB:** `GET http://10.179.137.150:5000/api/admin/dashboard`
4. **Chi tiết sách ghép MySQL (`Books`) + MongoDB (`book_reviews`):** `GET http://10.179.137.150:5000/Home/Detail/1`
5. **Ép đồng bộ Outbox ngay lập tức:** `POST http://10.179.137.150:5000/api/admin/outbox/sync-now`
