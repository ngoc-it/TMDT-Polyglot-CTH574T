-- =============================================================================
-- KHOI TAO USER DONG BO CHO MYSQL GROUP REPLICATION (Chay tren ca 3 node)
-- Mon hoc: Co so du lieu nang cao (CTH574T)
-- =============================================================================

-- 1. Tat ghi log binary tam thoi de user khong bi conflict khi clone
SET SQL_LOG_BIN=0;

-- 2. Tao user root tu xa va user replication chuyen dung
CREATE USER IF NOT EXISTS 'root'@'%' IDENTIFIED BY 'Abc@123456';
GRANT ALL PRIVILEGES ON *.* TO 'root'@'%' WITH GRANT OPTION;
CREATE USER IF NOT EXISTS 'repl'@'%' IDENTIFIED BY 'Abc@123456';
GRANT REPLICATION SLAVE, BACKUP_ADMIN, CLONE_ADMIN, SYSTEM_VARIABLES_ADMIN ON *.* TO 'repl'@'%';
FLUSH PRIVILEGES;

-- 3. Bat lai log binary
SET SQL_LOG_BIN=1;

-- 4. Cau hinh channel recovery su dung user nay
CHANGE REPLICATION SOURCE TO SOURCE_USER='repl', SOURCE_PASSWORD='Abc@123456' FOR CHANNEL 'group_replication_recovery';

SELECT "Replication User Configured Successfully!" AS status;
