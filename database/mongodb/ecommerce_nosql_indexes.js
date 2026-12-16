// =============================================================================
// KHOI TAO COLLECTIONS & CHI MUC TOI UU CHO MONGODB REPLICA SET (rs0)
// He thong: IBookStore Polyglot - CSDL Nang cao (CTH574T)
// Chay bang mongosh: mongosh "mongodb://10.179.137.150:27017/" ecommerce_nosql_indexes.js
// =============================================================================

use("ecommerce_nosql");

// 1. book_reviews: Danh gia san pham kem mang anh (Images[]) va phan hoi (Replies[])
db.createCollection("book_reviews");
db.book_reviews.createIndex({ BookId: 1, Status: 1, CreatedDate: -1 }, { name: "idx_reviews_book_status_date" });
db.book_reviews.createIndex({ UserId: 1 }, { name: "idx_reviews_user" });

// 2. book_catalog_view: Ban doc nhanh duoc dong bo tu MySQL qua Transactional Outbox
db.createCollection("book_catalog_view");
db.book_catalog_view.createIndex({ total_sold: -1 }, { name: "idx_catalog_sold" });

// 3. news: Tin tuc & bai viet phi cau truc (HTML/van ban dai)
db.createCollection("news");
db.news.createIndex({ CreatedDate: -1 }, { name: "idx_news_created" });

// 4. contacts: Phan hoi & lien he tu khach hang
db.createCollection("contacts");
db.contacts.createIndex({ CreatedDate: -1 }, { name: "idx_contacts_created" });

// 5. _counters: Bo dem tu dong tang nguyen tu ($inc) cho khoa _id
db.createCollection("_counters");

print("Da khoi tao 5 collections va chi muc toi uu cho ecommerce_nosql thanh cong!");
