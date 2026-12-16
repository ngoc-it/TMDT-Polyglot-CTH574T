-- MySQL dump 10.13  Distrib 8.0.46, for Win64 (x86_64)
--
-- Host: 127.0.0.1    Database: ecommerce_db
-- ------------------------------------------------------
-- Server version	8.0.46

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Current Database: `ecommerce_db`
--

/*!40000 DROP DATABASE IF EXISTS `ecommerce_db`*/;

CREATE DATABASE /*!32312 IF NOT EXISTS*/ `ecommerce_db` /*!40100 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci */ /*!80016 DEFAULT ENCRYPTION='N' */;

USE `ecommerce_db`;

--
-- Table structure for table `books`
--

DROP TABLE IF EXISTS `books`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `books` (
  `Id` int NOT NULL AUTO_INCREMENT,
  `BookId` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `BookName` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `BookImage` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `Author` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci DEFAULT NULL,
  `Publisher` varchar(200) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci DEFAULT NULL,
  `CategoryId` int NOT NULL,
  `CategoryName` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `Quantity` int NOT NULL,
  `SoldQuantity` int NOT NULL,
  `Price` int NOT NULL,
  `PriceDiscount` int DEFAULT NULL,
  `Description` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci,
  `InfoImage` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `IsActive` tinyint(1) NOT NULL,
  `CreatedDate` datetime(6) NOT NULL,
  `UpdatedDate` datetime(6) NOT NULL,
  PRIMARY KEY (`Id`),
  UNIQUE KEY `idx_books_code` (`BookId`),
  KEY `idx_books_active_cat_id` (`IsActive`,`CategoryId`,`Id`),
  KEY `IX_Books_CategoryId` (`CategoryId`),
  CONSTRAINT `FK_Books_Categories_CategoryId` FOREIGN KEY (`CategoryId`) REFERENCES `categories` (`Id`) ON DELETE RESTRICT
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `books`
--

/*!40000 ALTER TABLE `books` DISABLE KEYS */;
INSERT INTO `books` VALUES (1,'BK-DDIA-01','Designing Data-Intensive Applications','84590820-21c4-4dad-805a-b8b576cd1c95.jpg','Martin Kleppmann','O\'Reilly Media',1,'Cong nghe & CSDL',40,0,650000,590000,'Cuon sach kinh dien ve kien truc he thong du lieu phan tan, Replication, Consensus va CAP.','36e7cc69-f1b4-4abb-8973-570a0f48ab1e.jpg',1,'2026-12-13 00:00:00.000000','2026-12-15 22:05:36.967061'),(2,'BK-SQL-02','High Performance MySQL (4th Edition)','03bafe22-a78b-4e5e-9691-472fe945ca7e.jpg','Silvia Botros & Jeremy Tinley','O\'Reilly Media',1,'Cong nghe & CSDL',35,9,540000,490000,'Toi uu hoa truy van, chi muc bao phu, InnoDB locking va MySQL Group Replication.','03bafe22-a78b-4e5e-9691-472fe945ca7e.jpg',1,'2026-12-13 13:46:09.038923','2026-12-13 13:46:09.038923'),(3,'BK-MONGO-03','MongoDB: The Definitive Guide','0a30b0fe-8475-4432-b679-29c9d01b9a4b.jpg','Shannon Bradshaw','O\'Reilly Media',1,'Cong nghe & CSDL',28,7,480000,450000,'Thiet ke document, Aggregation Pipeline, Replica Set va Sharding tren MongoDB.','0a30b0fe-8475-4432-b679-29c9d01b9a4b.jpg',1,'2026-12-13 13:46:09.038923','2026-12-13 13:46:09.038923'),(4,'BK-BIZ-04','Nha Gia Kim','23a2e7d3-f9c2-4951-bf62-067fda5e46b0.jpg','Paulo Coelho','NXB Hoi Nha Van',3,'Van hoc & Ky nang',50,25,95000,79000,'Tac pham van hoc kinh dien ban chay toan cau.','23a2e7d3-f9c2-4951-bf62-067fda5e46b0.jpg',1,'2026-12-13 13:46:09.038923','2026-12-13 13:46:09.038923'),(5,'BK-BIZ-05','Tu Tot Den Vi Dai (Good to Great)','25461649-ff8d-49c1-97f2-3dc4233d6b7c.jpg','Jim Collins','NXB Tre',2,'Kinh te & Quan tri',30,15,165000,145000,'Nghien cuu ve cach cac doanh nghiep but pha ben vung.','25461649-ff8d-49c1-97f2-3dc4233d6b7c.jpg',1,'2026-12-13 13:46:09.038923','2026-12-13 13:46:09.038923'),(7,'BK-DDIA-03','Designing Data-Intensive ','bdebda11-3c45-4bb2-aba1-2038884e2d65.jpg','Martin ','O\'Reilly ',1,'Cong nghe & CSDL',14,2,500000,150000,'Sách hay','d5899261-93a1-434d-91ba-2ac41b15768b.jpg;dba7cd7f-1c72-46ce-8ce1-ee4e9d349f9d.jpg',1,'2026-12-15 17:44:27.187653','2026-12-15 17:45:55.506306'),(8,'DL001','Deep Learning','24d85485-2260-4450-9452-d8079bd8c7aa.jpg','Nguyễn Thanh Tuấn','Trí Thức',1,'Cong nghe & CSDL',5,0,250000,200000,NULL,'0bb29fd1-0438-4c1a-8ad6-45121c64db33.jpg',1,'2026-12-15 21:32:15.854596','2026-12-15 21:32:15.854596');
/*!40000 ALTER TABLE `books` ENABLE KEYS */;

--
-- Table structure for table `carts`
--

DROP TABLE IF EXISTS `carts`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `carts` (
  `Id` int NOT NULL AUTO_INCREMENT,
  `UserId` int NOT NULL,
  `BookId` int NOT NULL,
  `Quantity` int NOT NULL,
  `CreatedDate` datetime(6) NOT NULL,
  `UpdatedDate` datetime(6) NOT NULL,
  PRIMARY KEY (`Id`),
  KEY `idx_carts_user_book` (`UserId`,`BookId`),
  KEY `IX_Carts_BookId` (`BookId`),
  CONSTRAINT `FK_Carts_Books_BookId` FOREIGN KEY (`BookId`) REFERENCES `books` (`Id`) ON DELETE CASCADE,
  CONSTRAINT `FK_Carts_Users_UserId` FOREIGN KEY (`UserId`) REFERENCES `users` (`Id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `carts`
--

/*!40000 ALTER TABLE `carts` DISABLE KEYS */;
INSERT INTO `carts` VALUES (9,1,1,4,'2026-12-15 21:25:55.890329','2026-12-15 21:37:11.302692');
/*!40000 ALTER TABLE `carts` ENABLE KEYS */;

--
-- Table structure for table `categories`
--

DROP TABLE IF EXISTS `categories`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `categories` (
  `Id` int NOT NULL AUTO_INCREMENT,
  `CategoryCode` int NOT NULL,
  `CategoryName` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `Description` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `IsActive` tinyint(1) NOT NULL,
  `CreatedDate` datetime(6) NOT NULL,
  `UpdatedDate` datetime(6) NOT NULL,
  PRIMARY KEY (`Id`),
  KEY `idx_categories_code` (`CategoryCode`)
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `categories`
--

/*!40000 ALTER TABLE `categories` DISABLE KEYS */;
INSERT INTO `categories` VALUES (1,101,'Cong nghe & CSDL','Sach khoa hoc may tinh, he co so du lieu phan tan',1,'0001-01-01 00:00:00.000000','2026-12-15 21:41:27.714287'),(2,102,'Kinh te & Quan tri','Sach kinh doanh, khoi nghiep, tai chinh',1,'2026-12-13 13:46:08.891894','2026-12-13 13:46:08.891894'),(3,103,'Van hoc & Ky nang','Tieu thuyet kinh dien va phat trien ban than',1,'2026-12-13 13:46:08.891894','2026-12-13 13:46:08.891894'),(4,104,'Sách Thiếu Nhi','',1,'0001-01-01 00:00:00.000000','2026-12-15 17:31:13.428928'),(7,105,'Truyên tranh','Truyện tranh giành cho thiếu nhi',1,'2026-12-15 17:35:39.972963','2026-12-15 17:35:39.972963');
/*!40000 ALTER TABLE `categories` ENABLE KEYS */;

--
-- Table structure for table `deliveries`
--

DROP TABLE IF EXISTS `deliveries`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `deliveries` (
  `Id` int NOT NULL AUTO_INCREMENT,
  `DeliveryCode` int NOT NULL,
  `DeliveryName` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `Cost` int NOT NULL,
  `IsActive` tinyint(1) NOT NULL,
  `CreatedDate` datetime(6) NOT NULL,
  `UpdatedDate` datetime(6) NOT NULL,
  PRIMARY KEY (`Id`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `deliveries`
--

/*!40000 ALTER TABLE `deliveries` DISABLE KEYS */;
INSERT INTO `deliveries` VALUES (1,1,'Giao hang tieu chuan',25000,1,'2026-12-13 13:46:08.927916','2026-12-13 13:46:08.927916'),(2,2,'Giao hang hoa toc',45000,1,'2026-12-13 13:46:08.927916','2026-12-13 13:46:08.927916');
/*!40000 ALTER TABLE `deliveries` ENABLE KEYS */;

--
-- Table structure for table `orderdetails`
--

DROP TABLE IF EXISTS `orderdetails`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `orderdetails` (
  `Id` int NOT NULL AUTO_INCREMENT,
  `OrderId` int NOT NULL,
  `UserId` int NOT NULL,
  `BookId` int NOT NULL,
  `BookImage` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `BookName` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `Quantity` int NOT NULL,
  `PriceBuy` int NOT NULL,
  `CreatedDate` datetime(6) NOT NULL,
  `UpdatedDate` datetime(6) NOT NULL,
  PRIMARY KEY (`Id`),
  KEY `idx_orderdetails_book_id` (`BookId`),
  KEY `idx_orderdetails_order_id` (`OrderId`),
  CONSTRAINT `FK_OrderDetails_Books_BookId` FOREIGN KEY (`BookId`) REFERENCES `books` (`Id`) ON DELETE RESTRICT,
  CONSTRAINT `FK_OrderDetails_Orders_OrderId` FOREIGN KEY (`OrderId`) REFERENCES `orders` (`Id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `orderdetails`
--

/*!40000 ALTER TABLE `orderdetails` DISABLE KEYS */;
INSERT INTO `orderdetails` VALUES (4,4,2,7,'bdebda11-3c45-4bb2-aba1-2038884e2d65.jpg','Designing Data-Intensive ',2,300000,'2026-12-15 17:45:55.506306','2026-12-15 17:45:55.506306');
/*!40000 ALTER TABLE `orderdetails` ENABLE KEYS */;

--
-- Table structure for table `orders`
--

DROP TABLE IF EXISTS `orders`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `orders` (
  `Id` int NOT NULL AUTO_INCREMENT,
  `UserId` int NOT NULL,
  `OrderCode` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `DeliveryId` int NOT NULL,
  `ShipCost` int NOT NULL,
  `VoucherId` int DEFAULT NULL,
  `Discount` int NOT NULL,
  `TotalMoney` int NOT NULL,
  `Status` int NOT NULL,
  `CustomerName` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `PhoneNumber` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `CustomerAddress` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `OrderNote` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci,
  `PaymentType` int NOT NULL,
  `PaymentName` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `CancelReason` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci,
  `CreatedDate` datetime(6) NOT NULL,
  `UpdatedDate` datetime(6) NOT NULL,
  PRIMARY KEY (`Id`),
  UNIQUE KEY `idx_orders_code` (`OrderCode`),
  KEY `idx_orders_user_created` (`UserId`,`CreatedDate`),
  KEY `IX_Orders_DeliveryId` (`DeliveryId`),
  CONSTRAINT `FK_Orders_Deliveries_DeliveryId` FOREIGN KEY (`DeliveryId`) REFERENCES `deliveries` (`Id`) ON DELETE RESTRICT,
  CONSTRAINT `FK_Orders_Users_UserId` FOREIGN KEY (`UserId`) REFERENCES `users` (`Id`) ON DELETE RESTRICT
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `orders`
--

/*!40000 ALTER TABLE `orders` DISABLE KEYS */;
INSERT INTO `orders` VALUES (4,2,'SEBJFEZNIO',2,45000,NULL,0,345000,3,'Ngoc','0123456789','Cần Thơ',NULL,1,'Thanh toán khi nhận hàng','','2026-12-15 17:45:55.506306','2026-12-15 17:47:00.406661');
/*!40000 ALTER TABLE `orders` ENABLE KEYS */;

--
-- Table structure for table `outboxevents`
--

DROP TABLE IF EXISTS `outboxevents`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `outboxevents` (
  `EventId` varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `AggregateType` varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `AggregateId` varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `EventType` varchar(64) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `Payload` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `Status` varchar(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `RetryCount` int NOT NULL,
  `CreatedAt` datetime(6) NOT NULL,
  `ProcessedAt` datetime(6) DEFAULT NULL,
  PRIMARY KEY (`EventId`),
  KEY `idx_outbox_poll_status_retry` (`Status`,`RetryCount`,`CreatedAt`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `outboxevents`
--

/*!40000 ALTER TABLE `outboxevents` DISABLE KEYS */;
INSERT INTO `outboxevents` VALUES ('a41b6a4a-829f-44dc-a81e-a56390cd45fd','ORDER','4','ORDER_COMPLETED','{\"order_id\":4,\"transaction_code\":\"TXN_DABC19AECAF4\",\"total_amount\":345000,\"items\":[{\"book_id\":7,\"book_name\":\"Designing Data-Intensive \",\"quantity\":2}]}','PROCESSED',0,'2026-12-15 10:45:55.932735','2026-12-15 10:45:57.663396');
/*!40000 ALTER TABLE `outboxevents` ENABLE KEYS */;

--
-- Table structure for table `payments`
--

DROP TABLE IF EXISTS `payments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `payments` (
  `Id` int NOT NULL AUTO_INCREMENT,
  `OrderId` int NOT NULL,
  `Amount` decimal(12,2) NOT NULL,
  `PaymentMethod` varchar(40) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `PaymentStatus` varchar(30) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `TransactionCode` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `CreatedDate` datetime(6) NOT NULL,
  `UpdatedDate` datetime(6) NOT NULL,
  PRIMARY KEY (`Id`),
  UNIQUE KEY `idx_payments_txn_code` (`TransactionCode`),
  KEY `idx_payments_order_id` (`OrderId`),
  CONSTRAINT `FK_Payments_Orders_OrderId` FOREIGN KEY (`OrderId`) REFERENCES `orders` (`Id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `payments`
--

/*!40000 ALTER TABLE `payments` DISABLE KEYS */;
INSERT INTO `payments` VALUES (4,4,345000.00,'COD','SUCCESS','TXN_DABC19AECAF4','2026-12-15 17:45:55.506306','2026-12-15 17:45:55.506306');
/*!40000 ALTER TABLE `payments` ENABLE KEYS */;

--
-- Table structure for table `users`
--

DROP TABLE IF EXISTS `users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `users` (
  `Id` int NOT NULL AUTO_INCREMENT,
  `UserName` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `FirstName` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `LastName` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `Email` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `Password` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `BirthDay` datetime(6) DEFAULT NULL,
  `DienThoai` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `Gender` int DEFAULT NULL,
  `Infomation` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci,
  `IsDelete` tinyint(1) NOT NULL,
  `IsActive` tinyint(1) NOT NULL,
  `RoleType` int NOT NULL,
  `RoleName` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci,
  `CreatedDate` datetime(6) NOT NULL,
  `UpdatedDate` datetime(6) NOT NULL,
  PRIMARY KEY (`Id`),
  UNIQUE KEY `idx_users_username` (`UserName`),
  KEY `idx_users_email` (`Email`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `users`
--

/*!40000 ALTER TABLE `users` DISABLE KEYS */;
INSERT INTO `users` VALUES (1,'admin','Quan Tri','He Thong','admin@ibookstore.vn','123',NULL,'0901000001',NULL,NULL,0,1,1,'Admin','2026-12-13 13:46:08.700042','2026-12-13 13:46:08.700042'),(2,'nguyenvana','Van A','Nguyen','nguyenvana@gmail.com','123',NULL,'0901234567',NULL,NULL,0,1,0,'Người dùng','2026-12-13 13:46:08.700042','2026-12-15 22:05:40.422147'),(3,'huytq8','Trần','Quốc Huy','huyb2203504@student.ctu.edu.vn','123',NULL,'0123456789',NULL,NULL,0,1,0,'Người dùng','2026-12-15 21:56:12.079393','2026-12-15 21:56:12.079393');
/*!40000 ALTER TABLE `users` ENABLE KEYS */;

--
-- Table structure for table `vouchers`
--

DROP TABLE IF EXISTS `vouchers`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `vouchers` (
  `Id` int NOT NULL AUTO_INCREMENT,
  `VoucherCode` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `VoucherName` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `Quantity` int NOT NULL,
  `UsedNumber` int NOT NULL,
  `Discount` int NOT NULL,
  `MinAmount` int NOT NULL,
  `IsActive` tinyint(1) NOT NULL,
  `CreatedDate` datetime(6) NOT NULL,
  `UpdatedDate` datetime(6) NOT NULL,
  PRIMARY KEY (`Id`)
) ENGINE=InnoDB AUTO_INCREMENT=119 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `vouchers`
--

/*!40000 ALTER TABLE `vouchers` DISABLE KEYS */;
INSERT INTO `vouchers` VALUES (1,'BOOK2026','Giam 20.000d cho don tu 150.000d',100,0,20000,150000,1,'2026-12-13 13:46:08.953353','2026-12-13 13:46:08.953353');
/*!40000 ALTER TABLE `vouchers` ENABLE KEYS */;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-12-15 23:44:38
