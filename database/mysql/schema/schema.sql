-- =============================================================================
-- HE THONG THUONG MAI DIEN TU PHAN TAN (POLYGLOT PERSISTENCE)
-- Mon hoc: Co so du lieu nang cao (CTH574T) - Cao hoc K33
-- Thanh vien phu trach: TV1 (MySQL Lead)
-- Engine yeu cau: InnoDB (bat buoc cho Group Replication va ACID Transactions)
-- =============================================================================

CREATE DATABASE IF NOT EXISTS ecommerce_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE ecommerce_db;

-- 1. Bang Danh muc san pham
CREATE TABLE IF NOT EXISTS categories (
    category_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 2. Bang San pham (Thong tin goc giao dich)
CREATE TABLE IF NOT EXISTS products (
    product_id INT AUTO_INCREMENT PRIMARY KEY,
    category_id INT NOT NULL,
    sku VARCHAR(64) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    image_url VARCHAR(500),
    base_price DECIMAL(12, 2) NOT NULL,
    status ENUM('ACTIVE', 'INACTIVE') DEFAULT 'ACTIVE',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_products_categories FOREIGN KEY (category_id) REFERENCES categories(category_id)
) ENGINE=InnoDB;

-- Chi muc toi uu hoa truy van danh muc va loc trang thai (Covering Index)
CREATE INDEX idx_products_status_cat_id ON products(status, category_id, product_id);

-- 3. Bang Ton kho (Khoa chat che voi giao dich dat hang)
CREATE TABLE IF NOT EXISTS inventory (
    product_id INT PRIMARY KEY,
    quantity_available INT NOT NULL DEFAULT 0,
    quantity_reserved INT NOT NULL DEFAULT 0,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_inventory_products FOREIGN KEY (product_id) REFERENCES products(product_id)
) ENGINE=InnoDB;

-- Chi muc phuc vu khoa dong va kiem tra ton kho
CREATE INDEX idx_inventory_product_qty ON inventory(product_id, quantity_available);

-- 4. Bang Khach hang / Nguoi dung
CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(20),
    address TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 5. Bang Don hang
CREATE TABLE IF NOT EXISTS orders (
    order_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    total_amount DECIMAL(12, 2) NOT NULL,
    order_status ENUM('PENDING', 'PAID', 'CANCELLED', 'COMPLETED') DEFAULT 'PENDING',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_orders_users FOREIGN KEY (user_id) REFERENCES users(user_id)
) ENGINE=InnoDB;

-- Chi muc truy van don hang theo nguoi dung theo thu tu thoi gian giam dan (Index Scan)
CREATE INDEX idx_orders_user_created ON orders(user_id, created_at DESC);

-- 6. Bang Chi tiet don hang
CREATE TABLE IF NOT EXISTS order_items (
    order_item_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity INT NOT NULL,
    unit_price DECIMAL(12, 2) NOT NULL,
    CONSTRAINT fk_items_orders FOREIGN KEY (order_id) REFERENCES orders(order_id),
    CONSTRAINT fk_items_products FOREIGN KEY (product_id) REFERENCES products(product_id)
) ENGINE=InnoDB;

CREATE INDEX idx_order_items_order_id ON order_items(order_id);

-- 7. Bang Thanh toan mo phong
CREATE TABLE IF NOT EXISTS payments (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    amount DECIMAL(12, 2) NOT NULL,
    payment_method ENUM('COD', 'MOCK_BANKING', 'E_WALLET') DEFAULT 'MOCK_BANKING',
    payment_status ENUM('PENDING', 'SUCCESS', 'FAILED') DEFAULT 'SUCCESS',
    transaction_code VARCHAR(100) UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_payments_orders FOREIGN KEY (order_id) REFERENCES orders(order_id)
) ENGINE=InnoDB;

-- 8. Bang Transactional Outbox (Nen tang dong bo Eventual Consistency sang MongoDB)
CREATE TABLE IF NOT EXISTS outbox_events (
    event_id VARCHAR(64) PRIMARY KEY,
    aggregate_type VARCHAR(64) NOT NULL,    -- 'PRODUCT', 'ORDER'
    aggregate_id VARCHAR(64) NOT NULL,      -- Ma khoa product_id, order_id
    event_type VARCHAR(64) NOT NULL,        -- 'PRODUCT_CREATED', 'PRODUCT_UPDATED'
    payload JSON NOT NULL,
    status ENUM('PENDING', 'PROCESSED', 'FAILED') DEFAULT 'PENDING',
    retry_count INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processed_at TIMESTAMP NULL
) ENGINE=InnoDB;

-- Chi muc chuyen biet cho Outbox Polling Worker voi SELECT ... FOR UPDATE SKIP LOCKED
CREATE INDEX idx_outbox_poll_status_retry ON outbox_events(status, retry_count, created_at);
