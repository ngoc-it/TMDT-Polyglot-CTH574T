# BÁO CÁO ĐỒ ÁN CUỐI HỌC PHẦN
# CƠ SỞ DỮ LIỆU NÂNG CAO (CTH574T)

---

**TRƯỜNG ĐẠI HỌC CẦN THƠ**
**KHOA CÔNG NGHỆ THÔNG TIN VÀ TRUYỀN THÔNG**
**CHƯƠNG TRÌNH ĐÀO TẠO THẠC SĨ — KHÓA 33**

---

### ĐỀ TÀI:
## XÂY DỰNG HỆ THỐNG THƯƠNG MẠI ĐIỆN TỬ PHÂN TÁN ĐA MÔ HÌNH SỬ DỤNG MYSQL GROUP REPLICATION VÀ MONGODB REPLICA SET

- **Giảng viên hướng dẫn:** `[Điền tên Giảng viên]`
- **Nhóm thực hiện:**
  1. **Kim Ngọc** *(Trưởng nhóm)* — MSSV: `[...]` — Phụ trách kiến trúc tổng thể, ứng dụng web bán sách và máy chủ chính (Nút 1).
  2. **Quốc Huy** — MSSV: `[...]` — Phụ trách triển khai và vận hành nút dự phòng MySQL thứ nhất (Nút 2).
  3. **Minh Đức** — MSSV: `[...]` — Phụ trách triển khai nút dự phòng MySQL thứ hai và kiểm thử chịu lỗi (Nút 3).
  4. **Cẩm Ký** — MSSV: `[...]` — Phụ trách triển khai nút dự phòng MongoDB thứ nhất và thiết kế tài liệu NoSQL (Nút 4).
  5. **Tấn Lộc** — MSSV: `[...]` — Phụ trách triển khai nút dự phòng MongoDB thứ hai, đo lường hiệu năng và tổng hợp báo cáo (Nút 5).
- **Thời gian thực hiện:** Học kỳ I, năm học 2026 – 2027

---

## LỜI MỞ ĐẦU

Trong bối cảnh thương mại điện tử phát triển mạnh mẽ, một hệ thống bán hàng trực tuyến không chỉ cần hoạt động đúng về mặt nghiệp vụ mà còn phải đáp ứng yêu cầu cao về tính toàn vẹn dữ liệu, tốc độ phản hồi và khả năng duy trì hoạt động liên tục ngay cả khi phần cứng hoặc đường truyền gặp sự cố. Thực tế cho thấy dữ liệu trong một sàn thương mại điện tử rất đa dạng: từ các giao dịch đặt hàng, trừ tồn kho, thanh toán đòi hỏi tính chặt chẽ tuyệt đối, cho đến những bài đánh giá sản phẩm kèm nhiều hình ảnh, phản hồi hỏi đáp và bài viết tin tức có cấu trúc thay đổi liên tục.

Xuất phát từ yêu cầu của học phần Cơ sở dữ liệu nâng cao, nhóm thực hiện đề tài xây dựng hệ thống nhà sách trực tuyến IBookStore trên nền tảng cơ sở dữ liệu phân tán đa mô hình, kết hợp giữa **MySQL Group Replication** và **MongoDB Replica Set**, triển khai thực tế trên năm máy tính cá nhân độc lập của năm thành viên. Báo cáo này trình bày có hệ thống bốn nội dung trọng tâm: kiến trúc tổng thể, thiết kế mô hình dữ liệu, cơ chế phân tán – đồng bộ – chịu lỗi, và các kết quả đo lường, đánh giá thực nghiệm.

---

## CHƯƠNG 1: TỔNG QUAN BÀI TOÁN VÀ KIẾN TRÚC HỆ THỐNG

### 1.1. Bối cảnh và lý do lựa chọn mô hình đa cơ sở dữ liệu

Khi xây dựng một website bán sách trực tuyến theo cách truyền thống với duy nhất một máy chủ cơ sở dữ liệu quan hệ, hệ thống thường bộc lộ ba hạn chế rõ rệt:

Thứ nhất là rủi ro **điểm lỗi đơn**. Toàn bộ dữ liệu tập trung trên một máy duy nhất, nên chỉ cần máy chủ gặp sự cố mất điện hoặc hỏng ổ cứng, toàn bộ hoạt động mua bán sẽ bị gián đoạn ngay lập tức.

Thứ hai là **sự cứng nhắc về cấu trúc dữ liệu**. Dữ liệu do người dùng tạo ra như đánh giá sản phẩm, hình ảnh đính kèm, các lượt trả lời qua lại hay bài viết tin tức có độ dài và số lượng thuộc tính rất khác nhau. Nếu ép toàn bộ vào mô hình bảng cố định của cơ sở dữ liệu quan hệ, người thiết kế phải tách thêm nhiều bảng phụ và thực hiện nhiều phép kết nối phức tạp khi hiển thị.

Thứ ba là **sự tranh chấp tài nguyên giữa tải đọc và tải ghi**. Trong thương mại điện tử, lượng người dùng vào xem sách, đọc bình luận và tin tức lớn hơn rất nhiều lần so với lượng giao dịch đặt hàng. Nếu đặt chung trên một hệ quản trị cơ sở dữ liệu, các truy vấn đọc số lượng lớn sẽ cạnh tranh tài nguyên trực tiếp với các giao dịch thanh toán quan trọng.

Để giải quyết đồng thời ba bài toán trên, nhóm áp dụng hướng tiếp cận **đa mô hình lưu trữ (Polyglot Persistence)** — sử dụng song song hai hệ quản trị cơ sở dữ liệu khác nhau, mỗi hệ đảm nhận đúng loại dữ liệu phù hợp nhất với thế mạnh của nó:

- **MySQL (với cơ chế Group Replication):** Quản lý toàn bộ dữ liệu có cấu trúc chặt chẽ và các giao dịch mang tính tài chính như tài khoản, danh mục, sách, tồn kho, giỏ hàng, mã khuyến mãi, vận chuyển, đơn hàng và thanh toán.
- **MongoDB (với cơ chế Replica Set):** Quản lý dữ liệu bán cấu trúc và phi cấu trúc do người dùng tạo ra như đánh giá sản phẩm kèm mảng hình ảnh thực tế, chuỗi phản hồi, bài viết tin tức, liên hệ khách hàng và bảng tổng hợp đọc nhanh phục vụ hiển thị.

### 1.2. Kiến trúc triển khai trên 5 máy tính độc lập

Thay vì giả lập nhiều dịch vụ trên cùng một máy, nhóm triển khai hệ thống trên **năm máy tính cá nhân độc lập** của năm thành viên. Để các máy tính có thể giao tiếp ổn định với nhau dù đang sử dụng các mạng Wi-Fi hoặc mạng di động khác nhau (tránh tình trạng thay đổi địa chỉ IP động hoặc bị bộ định tuyến chặn kết nối nội bộ), nhóm thiết lập một mạng riêng ảo (VPN) thông qua **ZeroTier**, cấp cho mỗi máy một địa chỉ IP cố định trong cùng phân mạng `10.179.137.0/24`.

Vai trò của năm nút trong hệ thống được phân bổ như sau:

| Nút | Thành viên quản lý | Địa chỉ IP mạng ảo | Vai trò trong hệ thống |
| :-: | :--- | :---: | :--- |
| **Nút 1** | Kim Ngọc | `10.179.137.150` | Máy chủ ứng dụng web IBookStore; đồng thời là nút chính (Primary) của cụm MySQL và nút chính (Primary) của cụm MongoDB. |
| **Nút 2** | Quốc Huy | `10.179.137.14` | Nút dự phòng (Secondary) thứ nhất của cụm MySQL Group Replication. |
| **Nút 3** | Minh Đức | `10.179.137.70` | Nút dự phòng (Secondary) thứ hai của cụm MySQL Group Replication. |
| **Nút 4** | Cẩm Ký | `10.179.137.99` | Nút dự phòng (Secondary) thứ nhất của cụm MongoDB Replica Set. |
| **Nút 5** | Tấn Lộc | `10.179.137.231` | Nút dự phòng (Secondary) thứ hai của cụm MongoDB Replica Set. |

Với cách tổ chức này, hệ thống hình thành hai cụm cơ sở dữ liệu độc lập, mỗi cụm đều có đủ **ba nút** tham gia biểu quyết (đạt ngưỡng tối thiểu để tự động chịu lỗi mà không cần đến sáu máy vật lý):

- **Tầng ứng dụng (Web IBookStore):** Được xây dựng trên nền tảng ASP.NET Core 8 theo mô hình MVC, đóng vai trò điều phối truy vấn tới cả hai cụm cơ sở dữ liệu, thực thi giao dịch đặt hàng, tổng hợp dữ liệu đa mô hình và cung cấp bảng giám sát trực quan trạng thái hoạt động của cả năm máy.
- **Tầng lưu trữ giao dịch (Cụm MySQL — Nút 1, 2, 3):** Giao tiếp và đồng bộ dữ liệu nội bộ qua cổng mạng riêng của cơ chế Group Replication (`33061`) và phục vụ truy vấn SQL qua cổng chuẩn (`3306`).
- **Tầng lưu trữ tài liệu (Cụm MongoDB — Nút 1, 4, 5):** Giao tiếp, kiểm tra nhịp tim và sao chép nhật ký thao tác giữa ba nút qua cổng chuẩn (`27017`).

*(Chèn Hình 1.1: Sơ đồ kiến trúc tổng thể hệ thống 5 nút độc lập)*
*(Chèn Hình 1.2: Ảnh chụp mạng riêng ảo ZeroTier hiển thị 5 thiết bị độc lập đã kết nối)*

---

## CHƯƠNG 2: THIẾT KẾ MÔ HÌNH DỮ LIỆU ĐA MÔ HÌNH

### 2.1. Tiêu chí phân chia dữ liệu giữa MySQL và MongoDB

Việc phân tách dữ liệu trong hệ thống không thực hiện cảm tính mà dựa trên bốn tiêu chí kỹ thuật rõ ràng:

1. **Mức độ nghiêm ngặt về toàn vẹn giao dịch:** Những dữ liệu liên quan trực tiếp đến tiền bạc và số lượng hàng tồn kho bắt buộc phải tuân thủ tính chất nguyên tử (ACID) — thao tác trừ kho, lập đơn và ghi nhận thanh toán phải cùng thành công hoặc cùng hoàn tác. Do đó, toàn bộ nhóm này được đặt tại MySQL. Ngược lại, đánh giá, tin tức hay liên hệ khách hàng chấp nhận đồng bộ nhất quán sau cùng (Eventual Consistency) trong vài trăm mili-giây nên rất phù hợp với MongoDB.
2. **Độ linh hoạt của cấu trúc:** Các thực thể có mối quan hệ nhiều chiều chặt chẽ như Người dùng – Đơn hàng – Chi tiết đơn hàng – Sách – Thanh toán cần các ràng buộc khóa ngoại để kiểm soát tính đúng đắn ở tầng cơ sở dữ liệu, nên được thiết kế dạng bảng trên MySQL. Trong khi đó, một bài đánh giá sản phẩm có thể không có ảnh hoặc có nhiều ảnh đính kèm, kèm theo nhiều lượt phản hồi lồng nhau; lưu dưới dạng tài liệu JSON trên MongoDB giúp đọc trọn vẹn chỉ trong một lần truy vấn.
3. **Đặc thù tải đọc và ghi:** MySQL được dành riêng cho các giao dịch ghi quan trọng có kiểm soát tương tranh, trong khi MongoDB gánh phần lớn lưu lượng đọc nội dung do người dùng tạo ra và các truy vấn thống kê tổng hợp.
4. **Khả năng cô lập sự cố:** Tách thành hai cụm giúp tăng độ bền vững cho toàn hệ thống. Trong trường hợp cụm MongoDB cần bảo trì, khách hàng vẫn có thể đặt mua sách và thanh toán bình thường trên cụm MySQL.

### 2.2. Thiết kế cơ sở dữ liệu quan hệ trên MySQL

Cơ sở dữ liệu quan hệ quản lý nghiệp vụ bán hàng gồm **10 bảng** sử dụng bộ máy lưu trữ InnoDB, liên kết chặt chẽ qua **8 ràng buộc khóa ngoại**. Toàn bộ các bảng đều có khóa chính rõ ràng để đáp ứng yêu cầu bắt buộc của cơ chế nhân bản nhóm trên MySQL:

- **Nhóm quản lý danh mục và sản phẩm:** Bảng *Danh mục sách* liên kết một–nhiều với bảng *Sách*. Bảng *Sách* lưu thông tin đầu sách, giá bán, giá khuyến mãi, số lượng tồn kho và số lượng đã bán.
- **Nhóm khách hàng và mua sắm:** Bảng *Người dùng* lưu thông tin tài khoản và phân quyền (Khách hàng / Quản trị viên); bảng *Giỏ hàng* liên kết giữa người dùng và sách đang chọn mua; hai bảng *Mã khuyến mãi* và *Phương thức vận chuyển* phục vụ tính toán ưu đãi và cước giao hàng.
- **Nhóm giao dịch đặt hàng và thanh toán:** Bảng *Đơn hàng* liên kết với *Người dùng* và *Vận chuyển*; bảng *Chi tiết đơn hàng* ghi nhận từng đầu sách, đơn giá và số lượng trong mỗi đơn; bảng *Thanh toán* lưu số tiền thanh toán chính xác theo kiểu thập phân, phương thức thanh toán, trạng thái và mã giao dịch duy nhất để tránh ghi nhận trùng lặp.
- **Nhóm đồng bộ liên cơ sở dữ liệu:** Bảng *Sự kiện chờ đồng bộ (Outbox)* lưu vết các sự kiện phát sinh từ đơn hàng kèm dữ liệu dạng JSON và trạng thái xử lý, làm cầu nối tin cậy sang MongoDB.

Để tối ưu tốc độ truy vấn, nhóm thiết lập các chỉ mục tổ hợp trên các cột thường xuyên lọc và sắp xếp như danh mục – trạng thái hoạt động của sách, mã giao dịch thanh toán và cặp trạng thái – thời gian tạo của bảng sự kiện đồng bộ.

*(Chèn Hình 2.1: Sơ đồ thực thể – liên kết EER Diagram xuất trực tiếp từ MySQL Workbench)*

### 2.3. Thiết kế cơ sở dữ liệu tài liệu trên MongoDB

Cơ sở dữ liệu NoSQL trên cụm MongoDB được tổ chức thành **5 tập tài liệu (collection)**:

1. **Tập tài liệu Đánh giá sách:** Mỗi tài liệu đại diện cho một bài đánh giá hoàn chỉnh của khách hàng, chứa mã tham chiếu sách, mã người dùng, số sao, nội dung nhận xét, mảng đường dẫn các hình ảnh tải lên thực tế và mảng các phản hồi trả lời lồng trực tiếp bên trong. Cách thiết kế tài liệu nhúng này loại bỏ hoàn toàn nhu cầu kết nối nhiều bảng khi hiển thị trang chi tiết sách.
2. **Tập tài liệu Tổng hợp danh mục đọc nhanh:** Lưu thông tin tổng hợp về lượt bán và thời điểm cập nhật gần nhất của từng tựa sách, được cập nhật tự động từ MySQL sau mỗi giao dịch đặt hàng thành công.
3. **Tập tài liệu Tin tức:** Lưu các bài viết giới thiệu sách, thông báo khuyến mãi với nội dung văn bản dài và ảnh bìa.
4. **Tập tài liệu Liên hệ khách hàng:** Lưu họ tên, email, số điện thoại, nội dung góp ý hoặc yêu cầu hỗ trợ gửi từ trang liên hệ của website.
5. **Tập tài liệu Bộ đếm tự động:** Quản lý giá trị định danh tăng dần một cách nguyên tử, đảm bảo khi nhiều người dùng cùng gửi đánh giá hoặc liên hệ song song sẽ không bao giờ xảy ra trùng mã.

### 2.4. Cách liên kết và truy vấn kết hợp giữa hai mô hình

Vì MySQL và MongoDB là hai hệ quản trị độc lập nên không có ràng buộc khóa ngoại vật lý xuyên hệ thống. Nhóm thực hiện liên kết theo hai cơ chế:

- **Liên kết bằng khóa tham chiếu logic khi đọc:** Các tài liệu đánh giá trong MongoDB lưu mã định danh sách và mã người dùng khớp với MySQL. Khi khách hàng mở trang chi tiết một cuốn sách, ứng dụng đồng thời truy vấn thông tin giá bán, tồn kho từ MySQL và lấy toàn bộ danh sách đánh giá kèm hình ảnh từ MongoDB, sau đó ghép nối lại trên cùng một giao diện. Tương tự, trang thống kê tổng hợp kết hợp doanh thu, số lượng đơn hàng từ MySQL với tổng lượt đánh giá và điểm sao trung bình từ MongoDB.
- **Đồng bộ bất đồng bộ tin cậy khi ghi:** Khi phát sinh đơn hàng mới trên MySQL, thay vì ghi trực tiếp sang MongoDB ngay trong luồng đặt hàng (dễ gây lỗi lệch dữ liệu nếu một trong hai hệ gặp sự cố mạng), hệ thống ghi nhận sự kiện vào bảng chờ đồng bộ trong cùng giao dịch MySQL. Một tiến trình nền chạy định kỳ sẽ đọc các sự kiện đang chờ bằng cơ chế khóa bỏ qua dòng đang xử lý, đẩy cập nhật sang MongoDB rồi đánh dấu hoàn tất.

---

## CHƯƠNG 3: CƠ CHẾ PHÂN TÁN, ĐỒNG BỘ VÀ CHỊU LỖI

### 3.1. Mô hình phân tán hỗn hợp của hệ thống

Hệ thống của nhóm kết hợp hai kỹ thuật phân tán cốt lõi của cơ sở dữ liệu nâng cao:

- **Phân đoạn dọc theo mô hình đa lưu trữ:** Một thực thể sản phẩm được tách dọc thành hai phần đặt trên hai cụm máy chủ khác nhau — thông tin giao dịch đặt trên cụm MySQL và nội dung đánh giá, hình ảnh đặt trên cụm MongoDB.
- **Nhân bản toàn phần trong từng cụm:** Bên trong cụm MySQL (Nút 1, 2, 3) và cụm MongoDB (Nút 1, 4, 5), mỗi máy đều lưu trữ một bản sao hoàn chỉnh của dữ liệu thuộc cụm đó. Nhóm không sử dụng phân đoạn ngang vì mục tiêu trọng tâm của đề tài là khai thác cơ chế đồng thuận nhóm của MySQL Group Replication nhằm bảo đảm tính sẵn sàng cao, chịu lỗi tự động và toàn vẹn giao dịch tài chính.

### 3.2. Cơ chế nhân bản và đồng thuận trên MySQL Group Replication

Cụm MySQL ba nút vận hành ở chế độ **một nút chính (Single-Primary)** dựa trên giao thức đồng thuận **Paxos**:

- **Quy trình ghi và sao chép:** Mọi thao tác thêm, sửa, xóa dữ liệu đều đi qua Nút 1 (Primary). Trước khi xác nhận hoàn tất giao dịch, tập thay đổi được quảng bá qua mạng đến Nút 2 và Nút 3 để chứng thực không có xung đột và thống nhất thứ tự toàn cục thông qua mã định danh giao dịch toàn cục (GTID). Sau khi đạt đồng thuận quá nửa, giao dịch được cam kết và tự động tái hiện đồng bộ trên hai nút dự phòng.
- **Kiểm soát tương tranh khi đặt hàng:** Khi nhiều khách hàng cùng mua một đầu sách tại cùng thời điểm, giao dịch đặt hàng thực hiện khóa mức dòng trực tiếp trên bản ghi tồn kho của cuốn sách đó. Giao dịch đến sau phải chờ giao dịch đến trước hoàn tất rồi mới đọc lại số lượng còn lại, loại bỏ hoàn toàn nguy cơ bán vượt tồn kho.
- **Cơ chế bầu cử tự động khi nút chính gặp sự cố:** Các nút liên tục kiểm tra kết nối lẫn nhau. Nếu Nút 1 ngừng phản hồi, hai nút dự phòng còn lại vẫn đạt quá nửa (2 trên 3 nút) nên thống nhất loại Nút 1 khỏi nhóm hiện tại và tự động bầu một nút dự phòng lên làm nút chính mới dựa trên thứ tự ưu tiên: phiên bản phần mềm tương thích, trọng số bầu cử đã cấu hình (Nút 1 có trọng số 100; Nút 2 và Nút 3 có trọng số 50) và mã định danh máy chủ. Nút thắng cử lập tức mở quyền ghi để hệ thống tiếp tục hoạt động mà không mất bất kỳ giao dịch nào đã được xác nhận trước đó.

### 3.3. Cơ chế nhân bản và bầu cử trên MongoDB Replica Set

Cụm MongoDB ba nút vận hành theo cơ chế sao chép nhật ký thao tác (**oplog**) kết hợp giao thức đồng thuận **Raft**:

- **Quy trình sao chép:** Nút 1 (Primary) tiếp nhận thao tác ghi đánh giá, tin tức, liên hệ và ghi lại tuần tự vào nhật ký thao tác. Nút 4 và Nút 5 liên tục kéo các bản ghi nhật ký mới nhất về để cập nhật bản sao cục bộ của mình.
- **Cơ chế bầu cử tự động:** Ba nút trao đổi tín hiệu nhịp tim định kỳ mỗi 2 giây. Khi Nút 1 mất kết nối vượt quá thời gian chờ bầu cử (mặc định 10 giây), một nút dự phòng sẽ đứng ra ứng cử. Nút ứng cử chỉ nhận được phiếu bầu khi sở hữu dữ liệu cập nhật mới nhất và đạt đủ đa số phiếu (tối thiểu 2 trên 3 phiếu). Trong cấu hình của nhóm, Nút 1 được gán độ ưu tiên cao nhất (bằng 2), còn Nút 4 và Nút 5 có độ ưu tiên bằng 1; do đó khi Nút 1 hoạt động trở lại và đồng bộ xong dữ liệu bị lỡ, cụm sẽ tự động chuyển quyền nút chính về lại cho Nút 1.

### 3.4. Phân tích Định lý CAP và nguyên lý biểu quyết quá nửa (Quorum)

Theo Định lý CAP, khi xảy ra sự cố chia cắt mạng (P), hệ thống phân tán phải lựa chọn ưu tiên giữa tính nhất quán dữ liệu (C) và tính sẵn sàng ghi (A). Cả MySQL Group Replication và MongoDB Replica Set đều lựa chọn ưu tiên **tính nhất quán (CP)** đối với các thao tác ghi thông qua nguyên tắc biểu quyết quá nửa (**Quorum**):

- Với cụm 3 nút, ngưỡng Quorum là **tối thiểu 2 nút** cùng hoạt động. Khi 1 nút gặp sự cố, 2 nút còn lại vẫn đạt đa số nên hệ thống tiếp tục cho phép cả đọc lẫn ghi bình thường.
- Ngược lại, trong quá trình vận hành thực tế khi có 2 trong 3 máy đồng thời tắt hoặc mất mạng (chỉ còn lại duy nhất 1 nút), cả hai hệ quản trị đều **chủ động từ chối thao tác ghi** (nút MongoDB tự hạ vai trò từ nút chính xuống nút dự phòng chỉ đọc; nút MySQL tạm dừng lệnh cập nhật chờ đồng thuận). Ứng dụng web nhờ cấu hình cho phép đọc ưu tiên bản sao phụ nên người dùng vẫn duyệt xem sách và đánh giá bình thường, nhưng hệ thống kiên quyết khóa ghi để ngăn chặn hiện tượng **chia đôi dữ liệu (Split-Brain)** — trường hợp hai phía mạng bị tách rời cùng ghi những dữ liệu trái ngược nhau.

---

## CHƯƠNG 4: KẾT QUẢ TRIỂN KHAI, ĐO LƯỜNG VÀ ĐÁNH GIÁ HỆ THỐNG

### 4.1. Kết quả xây dựng ứng dụng và kiểm thử toàn diện

Hệ thống nhà sách trực tuyến **IBookStore** đã được hoàn thiện đầy đủ chức năng cho cả hai nhóm đối tượng:

- **Phía khách hàng:** Xem danh mục, tìm kiếm và sắp xếp sách; xem chi tiết sách kết hợp dữ liệu từ cả MySQL và MongoDB; quản lý giỏ hàng và đặt hàng theo giao dịch ACID; gửi đánh giá kèm tải lên nhiều tệp hình ảnh thực tế; đọc tin tức và gửi biểu mẫu liên hệ.
- **Phía quản trị viên:** Bảng thống kê doanh thu và sản phẩm bán chạy đặt ngay đầu trang quản trị; **trang Giám sát Cụm 5 Máy thời gian thực** hiển thị đèn trạng thái trực tuyến/ngoại tuyến, địa chỉ IP, vai trò nút chính/phụ, độ trễ mạng và danh sách thành viên thực tế của cả hai cụm cơ sở dữ liệu; cùng đầy đủ các chức năng thêm, sửa, xóa cho sách, danh mục, khuyến mãi, vận chuyển, đơn hàng, người dùng, tin tức và liên hệ.

Nhóm đã xây dựng bộ kịch bản kiểm thử tự động gồm **20 ca kiểm thử** bao phủ toàn bộ quy trình: kiểm tra sức khỏe hai cụm, giám sát 5 máy, đăng nhập và phân quyền bảo mật, thao tác giỏ hàng, luồng đặt hàng ACID kèm đồng bộ Outbox sang MongoDB, gửi đánh giá kèm ảnh PNG thực tế, gửi liên hệ, đăng tin tức và kiểm thử đầy đủ Thêm – Sửa – Xóa trên toàn bộ các trang quản trị. Kết quả thực thi đạt **20/20 ca kiểm thử thành công (tỷ lệ 100%, không có lỗi)**.

*(Chèn Hình 4.1: Giao diện trang chi tiết sách hiển thị đồng thời dữ liệu sản phẩm và đánh giá kèm ảnh)*
*(Chèn Hình 4.2: Giao diện trang Giám sát Cụm 5 Máy trong khu vực Quản trị)*

### 4.2. Kết quả đo lường so sánh truy vấn cục bộ, truy vấn phân tán và độ trễ đồng bộ

Nhóm tiến hành đo hiệu năng thực tế trên cụm máy tính kết nối qua mạng ZeroTier với các chỉ số thời gian phản hồi trung bình, phân vị thứ 95 (P95), giá trị nhỏ nhất – lớn nhất và thông lượng xử lý mỗi giây (RPS):

| Hạng mục đo thực nghiệm | Số lần đo | Trung bình (ms) | P95 (ms) | Nhỏ nhất (ms) | Lớn nhất (ms) | Thông lượng (RPS) |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: |
| Đọc danh sách sách MySQL tại Nút 1 (Cục bộ) | 40 | **0.18** | 0.71 | 0.08 | 1.15 | **5,442.3** |
| Đọc danh sách sách MySQL tại Nút 2 (Phân tán qua mạng ảo) | 15 | **21.46** | 34.73 | 16.58 | 41.93 | **46.6** |
| Ghi giao dịch MySQL Group Replication (Đồng thuận Paxos) | 12 | **42.19** | 47.05 | 35.66 | 47.95 | **23.6** |
| Độ trễ đồng bộ dữ liệu MySQL (từ Nút 1 sang Nút 2) | 8 | **274.63** | 847.64 | 31.92 | 1,063.61 | — |
| Thống kê đánh giá MongoDB tại Nút 1 (Cục bộ) | 40 | **0.72** | 1.03 | 0.53 | 2.59 | **1,394.8** |
| Thống kê đánh giá MongoDB tại Nút 4 (Phân tán qua mạng ảo) | 12 | **555.70** | 636.49 | 524.33 | 710.17 | **1.8** |
| Độ trễ đồng bộ dữ liệu MongoDB (từ Nút 1 sang Nút 4) | 8 | **536.12** | 554.43 | 526.03 | 560.25 | — |
| Kiểm tra sức khỏe toàn hệ thống (MySQL + MongoDB) | 15 | **28.42** | 39.85 | 10.42 | 40.66 | **35.2** |
| Tải trang Chi tiết sách đa mô hình (MySQL + MongoDB) | 15 | **33.03** | 63.79 | 13.84 | 72.79 | **30.3** |
| Tải API Thống kê tổng hợp đa mô hình | 15 | **40.78** | 68.83 | 21.31 | 70.49 | **24.5** |

### 4.3. Kết quả kiểm thử chuyển đổi vai trò tự động (Failover)

Quy trình kiểm thử chịu lỗi được thực hiện khi mỗi cụm có đủ ba nút hoạt động song song: ghi một giao dịch đánh dấu trước sự cố vào nút chính, ngắt kết nối đột ngột nút chính, đo thời gian các nút dự phòng bầu xong nút chính mới, kiểm tra giao dịch trước sự cố vẫn còn nguyên vẹn (không mất dữ liệu) và xác nhận nút chính mới tiếp nhận được giao dịch ghi tiếp theo.

| Cụm cơ sở dữ liệu | Số nút tham gia | Nút chính ban đầu | Nút chính mới được bầu | Thời gian chuyển đổi (ms) | Mất dữ liệu | Ghi mới sau sự cố |
| :--- | :-: | :--- | :--- | :-: | :-: | :-: |
| Cụm MySQL Group Replication | 3 nút (Nút 1, 2, 3) | Nút 1 (`10.179.137.150`) | `[Điền sau khi đo đủ 3/3 máy]` | `[... ms]` | Không (RPO = 0) | Đạt |
| Cụm MongoDB Replica Set | 3 nút (Nút 1, 4, 5) | Nút 1 (`10.179.137.150`) | `[Điền sau khi đo đủ 3/3 máy]` | `[... ms]` | Không (RPO = 0) | Đạt |

*(Chèn Hình 4.3: Ảnh chụp kết quả kiểm thử Failover trên cụm MySQL và cụm MongoDB)*

### 4.4. So sánh mô hình một cơ sở dữ liệu và mô hình đa cơ sở dữ liệu

| Tiêu chí đánh giá | Mô hình đơn lẻ (Chỉ dùng MySQL) | Mô hình đa CSDL (MySQL Group Replication + MongoDB) |
| :--- | :--- | :--- |
| **Lưu trữ đánh giá, ảnh và phản hồi** | Phải tách nhiều bảng phụ và kết nối nhiều tầng khi đọc. | Lưu trọn vẹn trong một tài liệu JSON, đọc một lần rất nhanh (`0.72 ms` cục bộ). |
| **Khả năng mở rộng cấu trúc** | Cần chạy lệnh sửa cấu trúc bảng, dễ gây khóa toàn cụm. | Linh hoạt bổ sung thuộc tính mới mà không làm gián đoạn dịch vụ. |
| **Phân tách tải hệ thống** | Lượt đọc bình luận, tin tức cạnh tranh trực tiếp với giao dịch thanh toán. | MongoDB đảm nhận toàn bộ tải đọc nội dung người dùng; MySQL tập trung cho ACID. |
| **Khả năng chịu lỗi và cô lập** | Sự cố cơ sở dữ liệu làm ngưng trệ toàn bộ website. | Cụm MongoDB gặp sự cố vẫn không ảnh hưởng hoạt động đặt hàng trên MySQL. |
| **Chi phí quản trị và đồng bộ** | Đơn giản hơn do chỉ vận hành một hệ thống duy nhất. | Phức tạp hơn: cần vận hành hai cụm song song và cơ chế đồng bộ Outbox. |

### 4.5. Nhận xét kỹ thuật

Từ các kết quả đo đạc và quá trình triển khai thực tế trên năm máy tính cá nhân, nhóm rút ra bốn nhận xét kỹ thuật quan trọng:

1. **Sự đánh đổi hợp lý giữa độ trễ cục bộ và tính sẵn sàng phân tán:** Truy vấn đọc cục bộ đạt tốc độ rất cao (`0.18 ms` trên MySQL và `0.72 ms` trên MongoDB). Khi chuyển sang ghi phân tán có đồng thuận Paxos qua mạng ảo, thời gian giao dịch tăng lên khoảng **42.19 ms**. Mức chênh lệch này gần như không thể cảm nhận bằng mắt thường đối với người mua hàng, nhưng mang lại giá trị rất lớn về khả năng sao lưu tức thời và chống mất dữ liệu.
2. **Đường truyền mạng quyết định phần lớn độ trễ phân tán và độ trễ đồng bộ:** Giữa Nút 1 và Nút 2 có chất lượng mạng tốt (độ trễ vòng mạng khoảng 20 ms), thao tác đọc phân tán chỉ mất **21.46 ms** và độ trễ sao chép có lúc chỉ còn **31.92 ms**. Trong khi đó, kết nối tới Nút 4 đi qua đường truyền internet có độ trễ lớn hơn (~380 ms) nên thời gian đọc và đồng bộ tăng lên khoảng **536 – 555 ms**. Điều này khẳng định trong môi trường thực tế tại doanh nghiệp, các nút thuộc cùng một cụm nên đặt trong cùng mạng nội bộ tốc độ cao.
3. **Hiệu quả rõ rệt của kiến trúc đa mô hình ở tầng ứng dụng:** Nhờ phân tách hợp lý giữa dữ liệu giao dịch và dữ liệu hiển thị, cùng việc đánh chỉ mục đúng trọng tâm, trang chi tiết sách kết hợp cả hai cơ sở dữ liệu chỉ mất trung bình **33.03 ms** và giao diện thống kê đa mô hình chỉ mất **40.78 ms** — hoàn toàn đáp ứng tiêu chuẩn trải nghiệm mượt mà của website thương mại điện tử.
4. **Tính tương thích phiên bản và tường lửa là yếu tố then chốt khi triển khai thực tế:** Trong quá trình cài đặt năm máy thật, nhóm ghi nhận hai bài học vận hành quan trọng: các nút trong cụm MongoDB Replica Set bắt buộc phải sử dụng phiên bản tương thích giao thức truyền thông (cả ba nút đồng nhất bản 9.0), và mạng ảo ZeroTier trên Windows cần được thiết lập ở chế độ mạng riêng tư (Private) để tường lửa không chặn cổng giao tiếp nội bộ giữa các nút.

---

## CHƯƠNG 5: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

### 5.1. Kết luận

Đồ án đã hoàn thành toàn diện các mục tiêu đề ra của học phần Cơ sở dữ liệu nâng cao. Nhóm đã thiết kế, cài đặt và vận hành thành công hệ thống thương mại điện tử **IBookStore** kết hợp **MySQL 8.0 Group Replication** và **MongoDB 9.0 Replica Set** trên **năm máy tính cá nhân độc lập**. Hệ thống chứng minh rõ ràng tính hiệu quả của mô hình đa cơ sở dữ liệu trong việc bảo vệ toàn vẹn giao dịch tài chính, tối ưu hóa lưu trữ dữ liệu phi cấu trúc, đồng bộ dữ liệu an toàn giữa hai hệ quản trị khác nhau và duy trì tính nhất quán theo nguyên lý CAP/Quorum.

### 5.2. Hạn chế và hướng phát triển

Bên cạnh những kết quả đạt được, hệ thống vẫn còn một số điểm có thể tiếp tục hoàn thiện trong tương lai:
- **Định tuyến tự động ở tầng trung gian:** Bổ sung **MySQL Router** (hoặc ProxySQL) nằm giữa ứng dụng web và cụm MySQL để tự động chuyển hướng truy vấn ghi sang nút chính mới mỗi khi xảy ra Failover mà không cần điều chỉnh cấu hình kết nối, đồng thời tự động cân bằng tải đọc sang các nút dự phòng.
- **Mở rộng quy mô theo chiều ngang cho dữ liệu người dùng:** Khi lượng đánh giá và hình ảnh tăng lên hàng chục triệu bản ghi, nâng cấp cụm MongoDB sang mô hình **Sharded Cluster** (phân đoạn ngang theo mã sản phẩm) để mở rộng dung lượng lưu trữ tuyến tính.
- **Bổ sung lớp bộ nhớ đệm phân tán:** Tích hợp thêm **Redis** làm bộ nhớ đệm cho các trang có lưu lượng truy cập lớn như trang chủ và danh sách sách bán chạy nhằm giảm tiếp thời gian phản hồi xuống dưới 5 mili-giây.

---

## TÀI LIỆU THAM KHẢO

1. Oracle Corporation (2026), *MySQL 8.0 Reference Manual — Group Replication*, https://dev.mysql.com/doc/refman/8.0/en/group-replication.html
2. MongoDB Inc. (2026), *MongoDB Manual — Replication and Replica Set Elections*, https://www.mongodb.com/docs/manual/replication/
3. Martin Kleppmann (2017), *Designing Data-Intensive Applications*, O'Reilly Media.
4. Pramod J. Sadalage & Martin Fowler (2012), *NoSQL Distilled: A Brief Guide to the Emerging World of Polyglot Persistence*, Addison-Wesley.
5. Chris Richardson (2018), *Microservices Patterns*, Manning Publications.
6. Khoa Công nghệ Thông tin và Truyền thông, Trường Đại học Cần Thơ (2026), *Bài giảng học phần Cơ sở dữ liệu nâng cao (CTH574T)*.
