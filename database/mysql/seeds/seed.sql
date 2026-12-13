-- =============================================================================
-- DU LIEU MAU KHOI TAO CHO MYSQL (ecommerce_db)
-- Mon hoc: Co so du lieu nang cao (CTH574T)
-- =============================================================================

USE ecommerce_db;

-- 1. Them Danh muc
INSERT INTO categories (category_id, name, description) VALUES
(1, 'Dien thoai & Tablet', 'Dien thoai thong minh, may tinh bang cac hang'),
(2, 'Laptop & May tinh', 'Laptop van phong, gaming, linh kien may tinh'),
(3, 'Thiet bi am thanh', 'Tai nghe bluetooth, loa khong day, micro'),
(4, 'Phu kien cong nghe', 'Sac nhanh, cap, bao da, gia do')
ON DUPLICATE KEY UPDATE name=VALUES(name);

-- 2. Them San pham goc
INSERT INTO products (product_id, category_id, sku, name, description, base_price, status) VALUES
(101, 3, 'AUDIO-WH1000XM5', 'Tai nghe Sony WH-1000XM5', 'Tai nghe chong on chu dong hang dau the gioi', 7490000, 'ACTIVE'),
(102, 3, 'AUDIO-APP2', 'Apple AirPods Pro 2', 'Tai nghe true wireless Apple chip H2', 5690000, 'ACTIVE'),
(103, 1, 'PHONE-IP16PM', 'iPhone 16 Pro Max 256GB', 'Dien thoai flagship cao cap Apple 2024', 33990000, 'ACTIVE'),
(104, 1, 'PHONE-S24U', 'Samsung Galaxy S24 Ultra', 'Flagship AI Phone Galaxy manh me nhat', 28990000, 'ACTIVE'),
(105, 2, 'LAP-MBP14M3', 'MacBook Pro 14 inch M3 Pro', 'Laptop do hoa chuyen nghiep Apple Silicon', 48990000, 'ACTIVE')
ON DUPLICATE KEY UPDATE base_price=VALUES(base_price);

-- 3. Them Ton kho ban dau (Inventory)
INSERT INTO inventory (product_id, quantity_available, quantity_reserved) VALUES
(101, 50, 0),
(102, 30, 0),
(103, 15, 0),
(104, 20, 0),
(105, 10, 0)
ON DUPLICATE KEY UPDATE quantity_available=VALUES(quantity_available);

-- 4. Them Khach hang thu nghiem
INSERT INTO users (user_id, full_name, email, phone, address) VALUES
(1, 'Nguyen Van A', 'nguyenvana@gmail.com', '0901234567', 'Can Tho, Viet Nam'),
(2, 'Tran Thi B', 'tranthib@gmail.com', '0912345678', 'Ninh Kieu, Can Tho'),
(3, 'Le Van C', 'levanc@gmail.com', '0987654321', 'Binh Thuy, Can Tho')
ON DUPLICATE KEY UPDATE full_name=VALUES(full_name);
