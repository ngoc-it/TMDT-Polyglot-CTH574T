/**
 * HE THONG THUONG MAI DIEN TU PHAN TAN (POLYGLOT PERSISTENCE)
 * Mon hoc: Co so du lieu nang cao (CTH574T) - Cao hoc K33
 * Thanh vien phu trach: TV2 (MongoDB Lead)
 * Huong dan chay: mongosh "mongodb://localhost:27017/ecommerce_nosql" collections.js
 */

const dbName = 'ecommerce_nosql';
const db = db.getSiblingDB(dbName);

print(`--- Bat dau khoi tao Collections & Optimized Indexes cho CSDL: ${dbName} ---`);

// 1. Collection: product_reviews (Danh gia san pham & hinh anh da phuong tien)
if (!db.getCollectionNames().includes('product_reviews')) {
    db.createCollection('product_reviews');
}

// Compound Index de Aggregation Pipeline chay truc tiep tren RAM (Covered Query), khong can scan toan bo document
db.product_reviews.createIndex({ product_id: 1, rating: -1, created_at: -1 }, { name: "idx_reviews_polyglot_covering" });
db.product_reviews.createIndex({ user_id: 1 }, { name: "idx_reviews_user" });

// 2. Collection: product_comments (Hoi dap & binh luan linh hoat)
if (!db.getCollectionNames().includes('product_comments')) {
    db.createCollection('product_comments');
}
db.product_comments.createIndex({ product_id: 1, created_at: -1 }, { name: "idx_comments_product" });

// 3. Collection: product_catalog_view (Read Model duoc dong bo tu MySQL qua Outbox Worker)
if (!db.getCollectionNames().includes('product_catalog_view')) {
    db.createCollection('product_catalog_view');
}

// Compound Index cho loc san pham theo danh muc va khoang gia
db.product_catalog_view.createIndex({ category: 1, price: 1 }, { name: "idx_catalog_cat_price" });
db.product_catalog_view.createIndex({ total_sold: -1 }, { name: "idx_catalog_bestseller" });

print('--- Hoan tat khoi tao Collections va Optimized Indexes MongoDB ---');
