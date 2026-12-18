# TÀI LIỆU GIỚI THIỆU HỆ THỐNG & PHÂN CÔNG NHIỆM VỤ NHÓM
**Học phần:** Cơ sở dữ liệu nâng cao (CTH574T) — Cao học K33, Đại học Cần Thơ
**Đề tài:** Xây dựng hệ thống Thương mại điện tử phân tán đa mô hình (IBookStore) sử dụng MySQL Group Replication và MongoDB Replica Set
**Nhóm thực hiện (5 thành viên):** Kim Ngọc (Trưởng nhóm), Quốc Huy, Minh Đức, Cẩm Ký, Tấn Lộc

---

## PHẦN 1: HIỂU NHANH HỆ THỐNG TRONG 3 PHÚT (DÀNH CHO CẢ NHÓM)

Để mọi người nắm chắc đồ án trước khi viết báo cáo, làm slide và bảo vệ trước cô, cả nhóm chỉ cần nhớ **4 ý cốt lõi** sau:

### 1. Nhóm mình làm ứng dụng gì?
Nhóm xây dựng website bán sách trực tuyến **IBookStore** (có trang khách hàng mua sách, giỏ hàng, đặt hàng, đánh giá kèm tải ảnh thật, tin tức, liên hệ và trang quản trị Admin kèm màn hình **Giám sát Cụm 5 Máy** trực tiếp).

### 2. Tại sao phải dùng tới 2 loại cơ sở dữ liệu (MySQL và MongoDB)?
Thay vì nhét mọi thứ vào một cơ sở dữ liệu duy nhất, nhóm áp dụng mô hình **đa cơ sở dữ liệu (Polyglot Persistence)** — dữ liệu nào đặt vào hệ mạnh nhất cho nó:
- **MySQL (dữ liệu có cấu trúc, giao dịch tiền bạc):** Giống như một sổ kế toán chặt chẽ. Mọi thứ liên quan tới **đơn hàng, tồn kho, thanh toán, tài khoản** bắt buộc phải chính xác tuyệt đối (ACID). Ví dụ: khi 2 người cùng bấm mua cuốn sách cuối cùng, MySQL sẽ khóa dòng sách đó lại để không bao giờ bị bán âm kho.
- **MongoDB (dữ liệu phi cấu trúc, linh hoạt):** Giống như kho lưu trữ nội dung tự do của người dùng. Một bài **đánh giá sách** có thể không có ảnh hoặc đính kèm 3–5 ảnh, có nhiều lượt trả lời qua lại; hay bài **tin tức**, **liên hệ** dài ngắn khác nhau. Lưu bằng MongoDB dạng tài liệu JSON giúp đọc một lần ra đủ hết mà không cần nối nhiều bảng.

### 3. Hệ thống của nhóm phân tán trên 5 máy như thế nào?
Cả 5 máy tính cá nhân của 5 thành viên kết nối chung một mạng riêng ảo **ZeroTier** (nên khác Wi-Fi hay dùng 4G vẫn thông mạng với nhau như ngồi chung phòng):

- **Giữa 2 cụm (MySQL và MongoDB) $\rightarrow$ Phân đoạn dọc:** Thông tin của cùng một cuốn sách được chia làm 2 phần: giá bán, tồn kho, đơn hàng nằm ở cụm MySQL; đánh giá, hình ảnh, phản hồi nằm ở cụm MongoDB. Khi khách mở xem chi tiết sách, web tự động lấy dữ liệu từ cả 2 cụm ghép lại.
- **Bên trong mỗi cụm (3 máy) $\rightarrow$ Nhân bản toàn phần (Replication):**
  - **Cụm MySQL (3 máy: Kim Ngọc – Quốc Huy – Minh Đức):** Cả 3 máy đều giữ bản sao 100% giống nhau. Kim Ngọc là **máy chính (Primary)** nhận ghi; Quốc Huy và Minh Đức là **máy phụ (Secondary)** tự động nhận bản sao sau vài chục mili-giây.
  - **Cụm MongoDB (3 máy: Kim Ngọc – Cẩm Ký – Tấn Lộc):** Cả 3 máy cũng giữ bản sao 100% giống nhau. Kim Ngọc là **máy chính (Primary)**; Cẩm Ký và Tấn Lộc là **máy phụ (Secondary)**.

### 4. Điều gì xảy ra khi 1 máy bị tắt hoặc rớt mạng?
Đây là phần cô rất thích hỏi (nguyên lý **Quorum** và **Định lý CAP**):
- Cụm có **3 máy** hoạt động theo quy tắc **biểu quyết quá nửa ($\ge 2/3$ máy)**:
  - **Nếu 1 máy tắt (còn 2/3 máy):** Vẫn đạt quá nửa $\rightarrow$ hệ thống chạy bình thường. Nếu máy tắt là máy chính (Primary), 2 máy phụ còn lại sẽ **tự động bầu ra máy chính mới (Failover)** mà không mất dữ liệu.
  - **Nếu 2 máy cùng tắt (chỉ còn 1/3 máy):** Mất quá nửa (mất Quorum) $\rightarrow$ máy còn lại tự khóa quyền ghi (chỉ cho đọc) để tránh tình trạng hai bên ghi dữ liệu xung đột nhau (Split-Brain).

---

## PHẦN 2: CHI TIẾT CƠ SỞ DỮ LIỆU HIỆN TẠI (DỄ NHỚ CHO MỌI THÀNH VIÊN)

### 2.1. Bên MySQL (`ecommerce_db`) — Gồm 10 bảng (8 khóa ngoại)
Đặt trên 3 máy: **Kim Ngọc (`10.179.137.150`), Quốc Huy (`10.179.137.14`), Minh Đức (`10.179.137.70`)**.

| Nhóm chức năng | Tên bảng | Lưu trữ thông tin gì? |
| :--- | :--- | :--- |
| **Sản phẩm** | Danh mục (`Categories`) | Các thể loại sách (Công nghệ & CSDL, Kinh tế, Văn học, Sách Thiếu Nhi...). |
| | Sách (`Books`) | Tên sách, tác giả, giá bán, giá giảm, **số lượng tồn kho**, **số lượng đã bán**, ảnh bìa. |
| **Người dùng & Mua sắm** | Người dùng (`Users`) | Tài khoản khách hàng và quản trị viên (`admin`, `nguyenvana`...). |
| | Giỏ hàng (`Carts`) | Sách khách hàng đang chọn trước khi bấm đặt mua. |
| | Khuyến mãi (`Vouchers`) | Mã giảm giá, mức giảm, điều kiện đơn tối thiểu. |
| | Vận chuyển (`Deliveries`) | Các hình thức giao hàng và phí ship. |
| **Đơn hàng & Thanh toán** | Đơn hàng (`Orders`) | Mã đơn, người đặt, địa chỉ, tổng tiền, trạng thái (Chờ xác nhận / Đang giao / Hoàn tất / Hủy). |
| | Chi tiết đơn (`OrderDetails`) | Từng cuốn sách, số lượng và đơn giá trong mỗi đơn hàng. |
| | Thanh toán (`Payments`) | Số tiền thanh toán, phương thức, trạng thái và **mã giao dịch duy nhất** chống trùng lặp. |
| **Đồng bộ sang MongoDB** | Hàng đợi sự kiện (`OutboxEvents`) | Ghi lại sự kiện mỗi khi có đơn hàng mới để tiến trình nền tự đẩy sang MongoDB an toàn. |

### 2.2. Bên MongoDB (`ecommerce_nosql`) — Gồm 5 tập tài liệu (Collections)
Đặt trên 3 máy: **Kim Ngọc (`10.179.137.150`), Cẩm Ký (`10.179.137.99`), Tấn Lộc (`10.179.137.231`)**.

| Tập tài liệu | Lưu trữ thông tin gì? | Liên kết với MySQL bằng gì? |
| :--- | :--- | :--- |
| **Đánh giá sách (`book_reviews`)** | Số sao, bình luận, **mảng ảnh khách tải lên**, **mảng phản hồi trả lời**. | Mã sách (`BookId`) và Mã người dùng (`UserId`). |
| **Tổng hợp sách (`book_catalog_view`)** | Bản đọc nhanh tổng hợp số lượng đã bán của từng sách. | Tự động cập nhật từ bảng Outbox của MySQL. |
| **Tin tức (`news`)** | Bài viết giới thiệu sách, ảnh bìa, tóm tắt và nội dung dài. | Độc lập. |
| **Liên hệ (`contacts`)** | Họ tên, email, số điện thoại và nội dung góp ý khách gửi từ web. | Độc lập. |
| **Bộ đếm (`_counters`)** | Tự động cấp mã số tăng dần không bị trùng khi nhiều người cùng gửi. | Nội bộ MongoDB. |

### 2.3. Hai cơ sở dữ liệu phối hợp với nhau như thế nào?
- **Lúc xem chi tiết 1 cuốn sách:** Web gọi MySQL lấy tên, giá, tồn kho + gọi MongoDB lấy đánh giá và ảnh $\rightarrow$ ghép chung trên 1 trang.
- **Lúc khách bấm Đặt hàng:** Web trừ kho + tạo đơn + tạo thanh toán + ghi 1 dòng vào bảng `OutboxEvents` **trong cùng 1 giao dịch trên MySQL**. Ngay sau đó, tiến trình nền tự đọc dòng sự kiện đó để cập nhật lượt bán sang MongoDB. Cách này đảm bảo dù MongoDB có tạm chậm hay mất kết nối thì đơn hàng của khách vẫn thành công và sẽ tự đồng bộ lại khi mạng thông.

---

## PHẦN 3: PHÂN CÔNG CÔNG VIỆC CHO 5 THÀNH VIÊN

Hiện tại toàn bộ phần hệ thống web, cấu hình 5 máy, bản nháp báo cáo chuẩn Word và dàn ý 12 slide đều đã có sẵn nền tảng trong dự án. Các thành viên sẽ chia nhau hoàn thiện, kiểm tra chéo, làm đẹp Word/Slide và tập dượt demo như sau:

| Thành viên | Vai trò máy chủ | Phần Báo cáo Word (10–15 trang) | Phần Slide (12 slide — 10–12 phút) | Vai trò Demo trực tiếp trước cô |
| :--- | :--- | :--- | :--- | :--- |
| **1. Kim Ngọc** *(Trưởng nhóm)* | **PC1 (`10.179.137.150`)**<br>Web Server + MySQL Primary + MongoDB Primary | • Ghép hoàn chỉnh bản Word/PDF cuối cùng, soát chính tả, mục lục, trang bìa.<br>• Rà soát **Chương 1** (Kiến trúc tổng thể) & **Chương 5** (Kết luận). | • Chốt bộ slide cuối.<br>• **Thuyết trình Slide 1, 2, 3** (Mở đầu, Lý do Polyglot, Kiến trúc 5 máy) & **Slide 12** (Kết luận). *(~3 phút)* | • Chạy web `IBookStore`.<br>• Chiếu trang **Admin $\rightarrow$ Giám sát Cụm 5 Máy** & **ZeroTier** chứng minh 5 máy thật đang bật. |
| **2. Quốc Huy** | **PC2 (`10.179.137.14`)**<br>MySQL Secondary 1 | • Rà soát **Chương 2 (Mục 2.1, 2.2)**: mô tả 10 bảng MySQL.<br>• Xuất hình **EER Diagram** từ MySQL Workbench & chụp ảnh dữ liệu đồng bộ trên PC2 chèn vào báo cáo. | • Thiết kế & **thuyết trình Slide 4, 6** (Thiết kế MySQL 10 bảng, Giao dịch ACID & Đồng bộ Outbox). *(~2 phút)* | • Mở trình duyệt vào `http://10.179.137.150:5000` đặt thử 1 đơn hàng.<br>• Mở MySQL trên PC2 chứng minh đơn hàng vừa đặt tự nhảy sang máy mình. |
| **3. Minh Đức** | **PC3 (`10.179.137.70`)**<br>MySQL Secondary 2 | • Rà soát **Chương 3 (Mục 3.1, 3.2, 3.4)**: cơ chế nhân bản MySQL Paxos, bầu cử Primary và Định lý CAP.<br>• Chụp ảnh kết quả đo **Failover MySQL** điền vào Chương 4. | • Thiết kế & **thuyết trình Slide 10** (CAP, Quorum & Failover tự động). *(~1.5 phút)* | • Phối hợp cùng Kim Ngọc & Quốc Huy **demo Failover MySQL** (khi tắt Primary PC1, chứng minh cụm tự bầu Primary mới không mất dữ liệu). |
| **4. Cẩm Ký** | **PC4 (`10.179.137.99`)**<br>MongoDB Secondary 1 | • Rà soát **Chương 2 (Mục 2.3, 2.4)** & **Chương 3 (Mục 3.3)**: mô tả 5 tập tài liệu MongoDB, liên kết đa mô hình và cơ chế bầu Raft.<br>• Chụp ảnh **MongoDB Compass** trên PC4 chèn vào báo cáo. | • Thiết kế & **thuyết trình Slide 5, 7** (Thiết kế MongoDB, Ứng dụng Web IBookStore & 20/20 ca kiểm thử). *(~2 phút)* | • Vào web gửi 1 **đánh giá kèm tải ảnh thật** & gửi 1 **liên hệ**.<br>• Mở MongoDB Compass trên PC4 chứng minh đánh giá + ảnh tự đồng bộ sang máy mình. |
| **5. Tấn Lộc** | **PC5 (`10.179.137.231`)**<br>MongoDB Secondary 2 | • Rà soát **Chương 4 (Mục 4.2, 4.4, 4.5)**: bảng đo hiệu năng cục bộ vs phân tán, độ trễ đồng bộ, so sánh đơn CSDL vs đa CSDL và nhận xét kỹ thuật.<br>• Vẽ biểu đồ cột so sánh độ trễ từ bảng số liệu để đưa vào Word & Slide. | • Thiết kế & **thuyết trình Slide 8, 9, 11** (Kết quả đo hiệu năng, So sánh Monolithic vs Polyglot, Dẫn dắt phần Demo). *(~2.5 phút)* | • Mở MongoDB Compass trên PC5 đối chiếu dữ liệu đồng bộ.<br>• Phối hợp đo & xác nhận **Failover MongoDB** (PC1 tắt $\rightarrow$ PC4/PC5 tự lên Primary). |

---

## PHẦN 4: KẾ HOẠCH 1 BUỔI TỔNG DUYỆT CHUNG (20 PHÚT TRƯỚC NGÀY NỘP)

Cả 5 thành viên chỉ cần hẹn nhau **1 buổi online (~20 phút)** mở máy cùng lúc để hoàn tất những phần cuối:

1. **Phút 1 – 5 (Bật đủ 5 máy):** Mọi người bật ZeroTier, đảm bảo dịch vụ MySQL (PC1, PC2, PC3) và MongoDB (PC1, PC4, PC5) đang chạy. Kim Ngọc ghép lại đủ 5 máy và chụp **2 ảnh minh chứng**:
   - Ảnh ZeroTier hiển thị đủ 5 máy.
   - Ảnh trang Admin **Giám sát Cụm 5 Máy** hiện 5/5 đèn xanh `ONLINE`.
2. **Phút 6 – 12 (Đo Failover 2 cụm):** Chạy đo tự động Failover cho cụm MySQL (3 máy) và cụm MongoDB (3 máy) để lấy **2 con số thời gian chuyển đổi (ms)** điền vào Bảng 4.3 của Báo cáo và Slide 10, đồng thời chụp 2 ảnh kết quả.
3. **Phút 13 – 18 (Chạy thử kịch bản Demo 3 phút):** Quốc Huy thử đặt 1 đơn hàng trên web $\rightarrow$ Minh Đức kiểm tra trên MySQL; Cẩm Ký thử gửi 1 đánh giá có ảnh $\rightarrow$ Tấn Lộc kiểm tra trên MongoDB Compass.
4. **Phút 19 – 20 (Chốt file nộp):** Kim Ngọc ghép ảnh + 2 con số Failover vào bản Word $\rightarrow$ xuất **PDF**, chốt **Slide PowerPoint** và nén **Mã nguồn** (đã có sẵn bản sạch trên GitHub).

---

## PHẦN 5: 6 CÂU HỎI CÔ THƯỜNG HỎI KHI PHẢN BIỆN (GỢI Ý TRẢ LỜI NGẮN GỌN)

1. **Hệ thống nhóm em phân tán theo kiểu gì? Có phân đoạn ngang không?**
   > *Trả lời:* Nhóm em phân tán hỗn hợp gồm **phân đoạn dọc theo mô hình đa CSDL** (tách dữ liệu giao dịch sang MySQL và dữ liệu phi cấu trúc sang MongoDB) kết hợp **nhân bản toàn phần** trên 3 nút mỗi cụm để chịu lỗi và đảm bảo toàn vẹn ACID. Không dùng phân đoạn ngang vì trọng tâm của MySQL Group Replication là đồng thuận nhóm và chống mất dữ liệu.

2. **Tại sao tách đánh giá, hình ảnh, tin tức sang MongoDB thay vì để luôn trong MySQL?**
   > *Trả lời:* Vì đây là dữ liệu phi cấu trúc có số lượng ảnh và phản hồi thay đổi tùy từng người dùng; lưu dạng tài liệu JSON trên MongoDB giúp đọc một lần không cần nối nhiều bảng, dễ mở rộng thuộc tính mới và tách tải đọc ra khỏi cụm MySQL để không ảnh hưởng giao dịch đặt hàng.

3. **Làm sao đảm bảo đồng bộ giữa MySQL và MongoDB khi khách đặt hàng?**
   > *Trả lời:* Nhóm dùng cơ chế **Transactional Outbox**: ghi đơn hàng và ghi sự kiện đồng bộ trong cùng một giao dịch ACID trên MySQL, sau đó tiến trình nền đọc sự kiện bằng khóa không chờ để cập nhật sang MongoDB, đảm bảo không mất dữ liệu ngay cả khi một bên tạm gián đoạn.

4. **Nếu 2 người cùng đặt mua cuốn sách cuối cùng thì xử lý sao?**
   > *Trả lời:* Giao dịch đặt hàng trên MySQL sử dụng **khóa mức dòng (`FOR UPDATE`)** trên bản ghi tồn kho của sách đó. Người bấm trước khóa dòng, trừ kho về 0 và hoàn tất; người bấm sau chờ khóa mở sẽ thấy hết hàng và được thông báo ngay, không bao giờ bị bán âm kho.

5. **Khi nút chính (Primary) tắt đột ngột, cụm bầu nút chính mới như thế nào?**
   > *Trả lời:* Khi còn đủ quá nửa ($\ge 2/3$ nút), cụm MySQL dùng giao thức **Paxos** ưu tiên theo phiên bản, trọng số bầu cử (`weight`) và mã định danh máy chủ; còn cụm MongoDB dùng giao thức **Raft** kiểm tra nhịp tim mỗi 2 giây và bỏ phiếu cho nút có nhật ký thao tác mới nhất cùng độ ưu tiên (`priority`) cao nhất.

6. **Nếu 2 trong 3 máy cùng tắt thì sao? (Định lý CAP)**
   > *Trả lời:* Khi chỉ còn 1/3 máy là mất ngưỡng biểu quyết quá nửa (Quorum). Cả MySQL và MongoDB đều ưu tiên **tính nhất quán (C)** nên tự động khóa quyền ghi (chỉ cho đọc) để ngăn chặn lỗi chia đôi dữ liệu (Split-Brain).
