# QUY TRÌNH THỰC HIỆN ĐỒ ÁN TỪ ĐẦU ĐẾN CUỐI
**Hệ thống Thương mại điện tử phân tán đa mô hình IBookStore (MySQL Group Replication + MongoDB Replica Set)**
**Học phần:** Cơ sở dữ liệu nâng cao (CTH574T) — Cao học K33, Đại học Cần Thơ

---

## TỔNG QUAN LỘ TRÌNH 6 BƯỚC THỰC HIỆN

Toàn bộ đồ án được xây dựng tuần tự theo **6 bước rõ ràng** từ tầng mạng, tầng cơ sở dữ liệu phân tán, tầng Backend – Frontend cho tới kiểm thử và đo lường:

1. **Bước 1:** Thiết lập mạng riêng ảo kết nối 5 máy tính cá nhân và mở tường lửa.
2. **Bước 2:** Phân tích nghiệp vụ và thiết kế mô hình dữ liệu đa mô hình (10 bảng MySQL + 5 tập tài liệu MongoDB).
3. **Bước 3:** Cài đặt và ghép cụm **MySQL Group Replication** trên 3 máy (Kim Ngọc, Quốc Huy, Minh Đức).
4. **Bước 4:** Cài đặt và ghép cụm **MongoDB Replica Set** trên 3 máy (Kim Ngọc, Cẩm Ký, Tấn Lộc).
5. **Bước 5:** Xây dựng ứng dụng web **IBookStore** (Frontend + Backend + cách kết nối đồng thời 2 cụm CSDL).
6. **Bước 6:** Kiểm thử toàn bộ chức năng, đo hiệu năng, đo độ trễ đồng bộ và kiểm thử chịu lỗi Failover.

---

## BƯỚC 1: KẾT NỐI HẠ TẦNG MẠNG 5 MÁY TÍNH ĐỘC LẬP

### 1.1. Tại sao phải dùng mạng riêng ảo ZeroTier?
Khi triển khai trên 5 laptop cá nhân ở các vị trí khác nhau (Wi-Fi nhà, Wi-Fi trường, 4G), mỗi máy thường bị đổi địa chỉ IP liên tục và bị bộ định tuyến chặn kết nối trực tiếp. Nhóm sử dụng **ZeroTier** tạo một mạng LAN ảo chung (`TMDT-Cluster`), giúp cả 5 máy có **5 địa chỉ IP cố định vĩnh viễn** như đang cắm chung một bộ chia mạng:

- **PC1 — Kim Ngọc:** `10.179.137.150` *(Web Server + MySQL chính + MongoDB chính)*
- **PC2 — Quốc Huy:** `10.179.137.14` *(MySQL dự phòng 1)*
- **PC3 — Minh Đức:** `10.179.137.70` *(MySQL dự phòng 2)*
- **PC4 — Cẩm Ký:** `10.179.137.99` *(MongoDB dự phòng 1)*
- **PC5 — Tấn Lộc:** `10.179.137.231` *(MongoDB dự phòng 2)*

### 1.2. Mở tường lửa Windows cho các cổng giao tiếp
Để các máy nhìn thấy nhau, từng máy chạy bước cấu hình tường lửa:
- Chuyển cấu hình mạng ZeroTier sang chế độ **Private** (mạng riêng tư) để Windows Defender không chặn ngầm các dịch vụ cơ sở dữ liệu.
- Mở các cổng TCP cần thiết: cổng **3306** (truy vấn SQL MySQL), cổng **33061** (giao tiếp nội bộ MySQL Group Replication), cổng **27017** (MongoDB Replica Set) và cổng **5000** (máy chủ web IBookStore trên PC1).

---

## BƯỚC 2: THIẾT KẾ VÀ Ý NGHĨA CƠ SỞ DỮ LIỆU (MYSQL & MONGODB)

Nhóm áp dụng nguyên lý **Polyglot Persistence (đa cơ sở dữ liệu)**: tách dữ liệu theo đúng bản chất thay vì dồn hết vào một nơi.

### 2.1. Ý nghĩa chi tiết 10 bảng bên MySQL (`ecommerce_db`)
MySQL sử dụng bộ máy lưu trữ **InnoDB** với đầy đủ khóa chính và **8 khóa ngoại** nhằm đảm bảo tính toàn vẹn giao dịch **ACID** (không sai tiền, không bán âm kho):

1. **Bảng Danh mục (`Categories`):** Lưu mã danh mục, tên thể loại sách (Công nghệ & CSDL, Kinh tế & Quản trị, Văn học & Kỹ năng, Sách Thiếu Nhi...), mô tả và trạng thái hiển thị.
2. **Bảng Sách (`Books`):** Lưu toàn bộ thông tin đầu sách (mã sách, tên sách, tác giả, nhà xuất bản, giá niêm yết, giá khuyến mãi, ảnh bìa, **số lượng tồn kho** và **số lượng đã bán**). Nối khóa ngoại tới bảng Danh mục.
3. **Bảng Người dùng (`Users`):** Lưu thông tin tài khoản, mật khẩu đã băm, họ tên, email, số điện thoại, địa chỉ và quyền hạn (Khách hàng hoặc Quản trị viên).
4. **Bảng Giỏ hàng (`Carts`):** Lưu tạm các đầu sách và số lượng mà từng khách hàng đã chọn trước khi đặt mua. Nối khóa ngoại tới bảng Người dùng và bảng Sách.
5. **Bảng Khuyến mãi (`Vouchers`):** Lưu mã giảm giá, số tiền giảm, giá trị đơn tối thiểu, tổng số mã phát hành và số lượt đã sử dụng.
6. **Bảng Vận chuyển (`Deliveries`):** Lưu các hình thức giao hàng (giao tiêu chuẩn, giao nhanh...) cùng mức phí vận chuyển tương ứng.
7. **Bảng Đơn hàng (`Orders`):** Lưu mã đơn hàng, người đặt, địa chỉ nhận hàng, phí ship, tiền giảm giá, tổng tiền thanh toán, phương thức thanh toán và trạng thái xử lý (Chờ xác nhận, Đang giao, Hoàn tất, Đã hủy). Nối khóa ngoại tới Người dùng và Vận chuyển.
8. **Bảng Chi tiết đơn hàng (`OrderDetails`):** Lưu danh sách từng cuốn sách, số lượng mua và đơn giá tại thời điểm đặt trong mỗi đơn hàng. Nối khóa ngoại tới Đơn hàng và Sách.
9. **Bảng Thanh toán (`Payments`):** Ghi nhận giao dịch tài chính của đơn hàng với kiểu tiền tệ thập phân chính xác, phương thức thanh toán, trạng thái thanh toán và **mã giao dịch duy nhất** để chống ghi nhận trùng lặp. Nối khóa ngoại tới Đơn hàng.
10. **Bảng Hàng đợi sự kiện (`OutboxEvents`):** Đóng vai trò cầu nối đồng bộ sang MongoDB. Mỗi khi có đơn hàng thành công, hệ thống ghi thêm 1 dòng sự kiện ở trạng thái *Chờ xử lý* trong **cùng giao dịch MySQL** để tiến trình nền đẩy sang MongoDB an toàn.

### 2.2. Ý nghĩa chi tiết 5 tập tài liệu bên MongoDB (`ecommerce_nosql`)
MongoDB lưu dữ liệu dạng tài liệu JSON linh hoạt, rất phù hợp với nội dung do người dùng tạo ra (phi cấu trúc / bán cấu trúc):

1. **Đánh giá sách (`book_reviews`):** Lưu bài đánh giá của khách cho từng cuốn sách gồm số sao, nội dung bình luận, **mảng các đường dẫn hình ảnh khách tải lên thực tế** và **mảng các lượt trả lời lồng trực tiếp bên trong**. Liên kết logic sang MySQL bằng mã sách và mã người dùng.
2. **Tổng hợp danh mục đọc nhanh (`book_catalog_view`):** Lưu bản tóm tắt lượt bán và thời điểm cập nhật gần nhất của từng tựa sách, được tự động đồng bộ từ MySQL thông qua bảng sự kiện Outbox.
3. **Tin tức (`news`):** Lưu các bài viết giới thiệu sách mới, thông báo khuyến mãi gồm tiêu đề, ảnh bìa, tóm tắt và nội dung dài tự do.
4. **Liên hệ (`contacts`):** Lưu họ tên, email, số điện thoại và nội dung góp ý/yêu cầu hỗ trợ do khách hàng gửi từ trang Liên hệ.
5. **Bộ đếm tự động (`_counters`):** Giúp cấp phát mã số tự tăng một cách nguyên tử, đảm bảo khi nhiều người cùng gửi đánh giá hoặc liên hệ cùng lúc không bao giờ bị trùng mã định danh.

---

## BƯỚC 3: TRIỂN KHAI VÀ KẾT NỐI CỤM MYSQL GROUP REPLICATION (3 MÁY)

1. **Cấu hình từng máy (PC1, PC2, PC3):**
   - Gán mã máy chủ riêng biệt (`server_id`: PC1 = 1, PC2 = 2, PC3 = 3) và bật nhật ký nhị phân theo dòng kèm mã định danh giao dịch toàn cục (**GTID**).
   - Khai báo chung một mã nhóm Group Replication và danh sách địa chỉ hạt giống (`group_seeds`) gồm cả 3 IP ZeroTier trên cổng `33061`.
   - Khai báo trọng số bầu cử: PC1 = 100 (ưu tiên làm máy chính), PC2 = 50, PC3 = 50.
   - Tạo tài khoản đồng bộ chuyên dụng (`repl`) để các máy tự kéo dữ liệu phục hồi qua mạng.
2. **Khởi tạo và ghép cụm:**
   - PC1 khởi tạo nhóm đầu tiên và giữ vai trò **PRIMARY** (cho phép cả đọc và ghi).
   - PC2 (Quốc Huy) và PC3 (Minh Đức) gia nhập nhóm ở vai trò **SECONDARY** (chỉ đọc), tự động tải toàn bộ 10 bảng của `ecommerce_db` từ PC1 sang và duy trì trạng thái **ONLINE** khớp 100% mã GTID.
3. **Cơ chế vận hành:** Mọi giao dịch ghi vào PC1 đều đi qua bước chứng thực đồng thuận **Paxos** rồi tự động sao chép sang PC2 và PC3 trong vài chục đến vài trăm mili-giây.

---

## BƯỚC 4: TRIỂN KHAI VÀ KẾT NỐI CỤM MONGODB REPLICA SET (3 MÁY)

1. **Cấu hình đồng nhất phiên bản và mạng (PC1, PC4, PC5):**
   - Cả 3 máy cài đặt đồng nhất **MongoDB Community Server 9.0** để tương thích giao thức truyền thông nội bộ.
   - Cấu hình tệp `mongod.cfg` mở lắng nghe toàn mạng (`bindIp: 0.0.0.0`) và khai báo chung tên cụm Replica Set là **`rs0`**, sau đó khởi động lại dịch vụ MongoDB.
2. **Khởi tạo và ghép cụm:**
   - PC1 khởi tạo cụm `rs0` với độ ưu tiên cao nhất (`priority = 2`) làm **PRIMARY**.
   - Thêm PC4 (Cẩm Ký) và PC5 (Tấn Lộc) với `priority = 1` vào danh sách thành viên. Hai máy phụ tự động chuyển sang trạng thái **SECONDARY (HEALTHY)** và kéo toàn bộ 5 tập tài liệu của `ecommerce_nosql` về qua nhật ký thao tác (**oplog**).
3. **Cơ chế vận hành:** Các nút gửi tín hiệu nhịp tim mỗi 2 giây; mọi đánh giá, ảnh, tin tức, liên hệ ghi trên PC1 đều tự động sao chép sang PC4 và PC5.

---

## BƯỚC 5: KIẾN TRÚC FRONTEND, BACKEND VÀ CÁCH KẾT NỐI TRONG ỨNG DỤNG WEB IBOOKSTORE

Ứng dụng web **IBookStore** được xây dựng bằng **ASP.NET Core 8 theo mô hình MVC**, chạy trên máy PC1 (cổng **5000**). Cả 4 máy còn lại không cần cài code mà chỉ cần mở trình duyệt truy cập địa chỉ `http://10.179.137.150:5000`.

### 5.1. Tầng Frontend (Giao diện người dùng)
Được tổ chức thành hai khu vực riêng biệt, đồng nhất giao diện và dễ sử dụng:
- **Giao diện Khách hàng:** Trang chủ hiển thị sách bán chạy/sách mới (bấm trực tiếp vào khung sách là xem được chi tiết), trang tìm kiếm & lọc theo danh mục, trang chi tiết sách hiển thị đồng thời giá/tồn kho và danh sách đánh giá kèm ảnh tải lên, trang giỏ hàng & xác nhận đặt hàng, trang Tin tức và trang Liên hệ.
- **Giao diện Quản trị (Admin):** Đặt trang **Thống kê** lên đầu tiên, kế tiếp là trang **Giám sát Cụm 5 Máy** (hiển thị trực tiếp đèn xanh/đỏ của PC1–PC5, độ trễ mạng và trạng thái thành viên của cả 2 cụm CSDL), cùng các trang quản lý Đơn hàng, Sách, Danh mục, Khuyến mãi, Vận chuyển, Người dùng, Tin tức và Liên hệ.

### 5.2. Tầng Backend (Xử lý nghiệp vụ & Kết nối 2 cụm CSDL)
Nằm ngay bên trong ứng dụng ASP.NET Core 8, gồm bốn lớp phối hợp chặt chẽ:
- **Lớp Điều phối (Controllers):** Tiếp nhận yêu cầu từ trình duyệt (xem sách, thêm giỏ hàng, đặt hàng, đăng nhập/phân quyền Admin, gửi đánh giá/upload ảnh, gọi API giám sát cụm).
- **Lớp Nghiệp vụ (Services):** Xử lý toàn bộ quy tắc kinh doanh — tính tổng tiền, áp dụng mã giảm giá, khóa dòng tồn kho khi đặt hàng, kiểm tra trùng mã và quản lý vòng đời đơn hàng.
- **Lớp Kết nối Đa cơ sở dữ liệu:**
  - *Kết nối MySQL:* Sử dụng **Entity Framework Core (Pomelo MySQL)** kèm chiến lược tự động thử lại khi mạng chập chờn.
  - *Kết nối MongoDB:* Sử dụng **MongoDB .NET Driver** cấu hình ưu tiên đọc bản sao phụ (`secondaryPreferred`) để website vẫn đọc được dữ liệu bình thường ngay cả khi cụm mất Quorum ghi tạm thời.
- **Tiến trình nền đồng bộ (Outbox Worker):** Chạy ngầm liên tục trong ứng dụng web để quét bảng sự kiện chờ bên MySQL (bằng khóa bỏ qua dòng đang xử lý) và đẩy cập nhật sang MongoDB.

### 5.3. Minh họa 3 luồng dữ liệu thực tế từ Frontend xuống 2 CSDL

1. **Luồng 1 — Khách mở xem chi tiết một cuốn sách:**
   `Trình duyệt (Frontend)` $\rightarrow$ `Backend` gửi 2 truy vấn: lấy giá, mô tả, tồn kho từ **MySQL (PC1)** và lấy danh sách đánh giá, ảnh, phản hồi từ **MongoDB (PC1)** theo cùng mã sách $\rightarrow$ ghép chung thành 1 trang web trả về cho khách.
2. **Luồng 2 — Khách bấm Đặt hàng và Thanh toán:**
   `Trình duyệt` $\rightarrow$ `Backend` mở **1 giao dịch ACID trên MySQL**: khóa dòng tồn kho sách (`FOR UPDATE`) $\rightarrow$ trừ kho $\rightarrow$ lưu Đơn hàng, Chi tiết đơn, Thanh toán và 1 dòng sự kiện vào bảng `OutboxEvents` $\rightarrow$ xác nhận giao dịch. Ngay lập tức **MySQL Group Replication** nhân bản đơn hàng sang **PC2 và PC3**; đồng thời **Outbox Worker** đọc sự kiện và cập nhật lượt bán sang **MongoDB**, rồi **MongoDB Replica Set** nhân bản sang **PC4 và PC5**.
3. **Luồng 3 — Khách gửi Đánh giá kèm ảnh hoặc gửi Liên hệ:**
   `Trình duyệt` gửi biểu mẫu kèm tệp ảnh $\rightarrow$ `Backend` lưu ảnh vào thư mục tĩnh trên máy chủ web với tên duy nhất, sau đó lưu tài liệu JSON (kèm đường dẫn ảnh) trực tiếp vào **MongoDB PC1** $\rightarrow$ tự động nhân bản sang **PC4 và PC5**; trang Admin mở lên thấy ngay tức thì.

---

## BƯỚC 6: KIỂM THỬ, ĐO HIỆU NĂNG VÀ NGHIỆM THU HỆ THỐNG

Sau khi hoàn thiện cả 5 bước trên, hệ thống được kiểm chứng toàn diện qua 3 nhóm thực nghiệm:

1. **Kiểm thử chức năng toàn trình (20 ca kiểm thử tự động):** Kiểm tra từ đăng nhập, phân quyền Admin/User, giỏ hàng, đặt hàng ACID + đồng bộ Outbox, tải ảnh đánh giá thật, gửi liên hệ, đăng tin tức cho đến Thêm – Sửa – Xóa trên toàn bộ 13 trang quản trị. Kết quả: **20/20 đạt yêu cầu (0 lỗi)**.
2. **Đo hiệu năng cục bộ vs phân tán & độ trễ đồng bộ:**
   - Đọc MySQL cục bộ đạt **0.18 ms**, đọc phân tán sang PC2 qua ZeroTier đạt **21.46 ms**; ghi giao dịch đồng thuận Paxos đạt **42.19 ms**; độ trễ đồng bộ sang PC2 trung bình **274.63 ms** (nhanh nhất **31.92 ms**).
   - Thống kê MongoDB cục bộ đạt **0.72 ms**; độ trễ đồng bộ sang PC4 (mạng đường truyền xa ~380 ms) đạt **536.12 ms**.
   - Các trang ghép đa mô hình trên web phản hồi rất nhanh: Chi tiết sách **33.03 ms**, Thống kê tổng hợp **40.78 ms**.
3. **Kiểm thử chịu lỗi tự động (Failover & CAP):** Khi đủ 3 nút mỗi cụm, ngắt nút chính để kiểm chứng các nút dự phòng tự bầu nút chính mới (Paxos cho MySQL, Raft cho MongoDB) mà không mất dữ liệu (`RPO = 0`); đồng thời ghi nhận thực tế nguyên lý khóa ghi khi mất ngưỡng Quorum (chỉ còn 1/3 nút) để chống chia đôi dữ liệu (Split-Brain).
