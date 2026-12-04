-- MariaDB dump 10.19  Distrib 10.4.32-MariaDB, for Win64 (AMD64)
--
-- Host: localhost    Database: repairhub_db
-- ------------------------------------------------------
-- Server version	10.4.32-MariaDB

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Current Database: `repairhub_db`
--

CREATE DATABASE /*!32312 IF NOT EXISTS*/ `repairhub_db` /*!40100 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci */;

USE `repairhub_db`;

--
-- Table structure for table `account_lockouts`
--

DROP TABLE IF EXISTS `account_lockouts`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `account_lockouts` (
  `user_id` char(9) NOT NULL,
  `consecutive_failures` int(10) unsigned NOT NULL DEFAULT 0,
  `current_tier` tinyint(3) unsigned NOT NULL DEFAULT 0,
  `locked_until` datetime DEFAULT NULL,
  `updated_at` timestamp NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`user_id`),
  CONSTRAINT `fk_lockout_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id_number`),
  CONSTRAINT `chk_lockout_tier` CHECK (`current_tier` <= 3)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `account_lockouts`
--

LOCK TABLES `account_lockouts` WRITE;
/*!40000 ALTER TABLE `account_lockouts` DISABLE KEYS */;
INSERT INTO `account_lockouts` VALUES ('2026-0001',0,0,NULL,'2026-12-01 07:48:40'),('2026-0002',0,0,NULL,'2026-12-01 07:05:18'),('2026-0003',0,0,NULL,'2026-12-04 15:36:24'),('2026-0004',0,0,NULL,'2026-12-04 15:26:20'),('2026-1234',0,0,NULL,'2026-12-04 15:26:20');
/*!40000 ALTER TABLE `account_lockouts` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `activity_logs`
--

DROP TABLE IF EXISTS `activity_logs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `activity_logs` (
  `log_id` bigint(20) unsigned NOT NULL AUTO_INCREMENT,
  `event_type` varchar(40) NOT NULL,
  `username_typed` varchar(255) DEFAULT NULL,
  `user_id` char(9) DEFAULT NULL,
  `ip_address` varchar(45) NOT NULL,
  `user_agent` text DEFAULT NULL,
  `details` text DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`log_id`),
  KEY `idx_event_time` (`event_type`,`created_at`),
  KEY `idx_log_ip_time` (`ip_address`,`created_at`),
  KEY `idx_log_username_time` (`username_typed`,`created_at`),
  KEY `idx_log_user_time` (`user_id`,`created_at`),
  CONSTRAINT `fk_activity_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id_number`)
) ENGINE=InnoDB AUTO_INCREMENT=190 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `activity_logs`
--

LOCK TABLES `activity_logs` WRITE;
/*!40000 ALTER TABLE `activity_logs` DISABLE KEYS */;
INSERT INTO `activity_logs` VALUES (1,'LOGIN_FAILED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-11-25 04:38:45'),(2,'CAPTCHA_FAILED','Johnaks',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login CAPTCHA validation failed.','2026-11-25 04:42:47'),(3,'CAPTCHA_FAILED','Johnaks',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login CAPTCHA validation failed.','2026-11-25 04:42:54'),(4,'OTP_SENT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 04:43:16'),(5,'LOGIN_SUCCESS','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-25 04:43:46'),(6,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-25 04:43:47'),(7,'OTP_SENT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 04:55:28'),(8,'LOGIN_SUCCESS','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-25 04:55:49'),(9,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-25 04:55:50'),(10,'OTP_SENT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 06:45:52'),(11,'LOGIN_SUCCESS','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-25 06:46:17'),(12,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-25 06:46:17'),(13,'LOGIN_FAILED','TTT',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-11-25 06:48:03'),(14,'LOGIN_FAILED','TTT',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-11-25 06:48:15'),(15,'REGISTERED','Peterhen','2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','New customer account registered; email verification pending.','2026-11-25 06:56:36'),(16,'OTP_SENT','Peterhen','2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Registration verification OTP sent.','2026-11-25 06:56:38'),(17,'OTP_FAILED',NULL,'2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Incorrect registration OTP.','2026-11-25 06:57:32'),(18,'ACCOUNT_VERIFIED',NULL,'2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Email address verified successfully.','2026-11-25 06:57:42'),(19,'OTP_SENT','Peterhen','2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 06:58:16'),(20,'OTP_FAILED',NULL,'2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Incorrect login OTP.','2026-11-25 06:58:32'),(21,'LOGIN_SUCCESS','Peterhen','2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-25 06:58:40'),(22,'OTP_SENT','Peterhen','2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 07:00:24'),(23,'CAPTCHA_FAILED','Johnaks',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login CAPTCHA validation failed.','2026-11-25 07:00:52'),(24,'OTP_SENT','Peterhen','2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 07:03:31'),(25,'OTP_FAILED',NULL,'2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Incorrect login OTP.','2026-11-25 07:04:30'),(26,'OTP_FAILED',NULL,'2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Incorrect login OTP.','2026-11-25 07:04:38'),(27,'OTP_FAILED',NULL,'2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Incorrect login OTP.','2026-11-25 07:04:58'),(28,'OTP_SENT',NULL,'2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP resent.','2026-11-25 07:05:07'),(29,'OTP_SENT','Peterhen','2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 07:06:38'),(30,'LOGIN_SUCCESS','Peterhen','2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-25 07:07:03'),(31,'CAPTCHA_FAILED','Peterhen',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login CAPTCHA validation failed.','2026-11-25 07:07:37'),(32,'OTP_SENT','Peterhen','2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 07:07:59'),(33,'LOGIN_SUCCESS','Peterhen','2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-25 07:08:17'),(34,'OTP_SENT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 07:09:15'),(35,'LOGIN_SUCCESS','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-25 07:09:38'),(36,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-25 07:09:38'),(37,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-25 07:09:57'),(38,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-25 07:10:03'),(39,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-25 07:10:16'),(40,'OTP_SENT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 07:11:04'),(41,'LOGIN_SUCCESS','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-25 07:11:26'),(42,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-25 07:11:26'),(43,'OTP_SENT','Peterhen','2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 07:25:22'),(44,'LOGIN_SUCCESS','Peterhen','2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-25 07:25:52'),(45,'OTP_SENT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 07:32:57'),(46,'LOGIN_SUCCESS','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-25 07:33:30'),(47,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-25 07:33:30'),(48,'OTP_SENT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 07:33:58'),(49,'LOGIN_SUCCESS','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-25 07:34:11'),(50,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-25 07:34:11'),(51,'LOGIN_FAILED','Peterhen','2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-11-25 07:40:23'),(52,'LOGIN_FAILED','Peterhen','2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-11-25 07:40:37'),(53,'RESET_REQUESTED','Peterhen','2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password recovery was requested.','2026-11-25 07:42:03'),(54,'OTP_SENT',NULL,'2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password reset OTP sent.','2026-11-25 07:42:24'),(55,'RESET_REQUESTED','Peterhen','2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password recovery was requested.','2026-11-25 07:45:57'),(56,'OTP_SENT',NULL,'2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password reset OTP sent.','2026-11-25 07:46:08'),(57,'CAPTCHA_FAILED','Peterhen',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login CAPTCHA validation failed.','2026-11-25 10:21:15'),(58,'OTP_SENT','Peterhen','2026-0002','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 10:21:46'),(59,'REGISTERED','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','New customer account registered; email verification pending.','2026-11-25 10:25:28'),(60,'OTP_SENT','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Registration verification OTP sent.','2026-11-25 10:25:30'),(61,'ACCOUNT_VERIFIED',NULL,'2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Email address verified successfully.','2026-11-25 10:26:35'),(62,'OTP_SENT','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 10:30:13'),(63,'OTP_SENT','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 10:38:45'),(64,'OTP_SENT','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 11:06:44'),(65,'LOGIN_SUCCESS','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-25 11:07:38'),(66,'OTP_SENT','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 11:12:59'),(67,'OTP_FAILED',NULL,'2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Incorrect login OTP.','2026-11-25 11:13:20'),(68,'LOGIN_SUCCESS','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-25 11:13:30'),(69,'OTP_SENT','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 11:58:32'),(70,'LOGIN_SUCCESS','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-25 11:58:50'),(71,'CAPTCHA_FAILED','Johnaks864',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login CAPTCHA validation failed.','2026-11-25 23:32:44'),(72,'LOGIN_FAILED','Johnaks864',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-11-25 23:33:01'),(73,'CAPTCHA_FAILED','Johnaks864',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login CAPTCHA validation failed.','2026-11-25 23:35:19'),(74,'LOGIN_FAILED','Johnaks864',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-11-25 23:35:37'),(75,'RESET_REQUESTED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password recovery was requested.','2026-11-25 23:36:05'),(76,'OTP_SENT',NULL,'2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password reset OTP sent.','2026-11-25 23:36:24'),(77,'PASSWORD_CHANGED',NULL,'2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password changed through verified recovery; all remembered devices signed out.','2026-11-25 23:37:11'),(78,'ALERT_EMAIL_SENT',NULL,'2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password change notification email sent.','2026-11-25 23:37:13'),(79,'OTP_SENT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 23:37:50'),(80,'LOGIN_SUCCESS','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-25 23:38:34'),(81,'REMEMBER_ME_SET',NULL,'2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Remember-me enabled on this device for 7 days.','2026-11-25 23:38:34'),(82,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-25 23:38:34'),(83,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-25 23:39:44'),(84,'LOGIN_SUCCESS','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password verified on a remembered device (OTP skipped).','2026-11-25 23:40:40'),(85,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-25 23:40:40'),(86,'OTP_SENT','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-25 23:43:58'),(87,'LOGIN_SUCCESS','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-25 23:44:20'),(88,'APPOINTMENT_CREATED','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Appointment #1 requested for 2026-11-28 09:00.','2026-11-25 23:53:50'),(89,'LOGIN_SUCCESS','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password verified on a remembered device (OTP skipped).','2026-11-25 23:54:30'),(90,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-25 23:54:30'),(91,'APPOINTMENT_ACCEPTED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin accepted appointment #1 for 2026-11-28 09:00.','2026-11-25 23:55:56'),(92,'CAPTCHA_FAILED','Zannyzyy',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login CAPTCHA validation failed.','2026-11-25 23:56:37'),(93,'LOGIN_FAILED','Zannyzyy',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-11-25 23:56:56'),(94,'LOGIN_FAILED','Zannyzyy',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-11-25 23:57:13'),(95,'LOGIN_FAILED','Zannyzyy',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-11-25 23:57:39'),(96,'LOGIN_FAILED','Zannyzyy',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-11-25 23:58:07'),(97,'CAPTCHA_FAILED','Zannyzz',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login CAPTCHA validation failed.','2026-11-26 00:01:48'),(98,'OTP_SENT','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-26 00:02:08'),(99,'LOGIN_SUCCESS','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-26 00:02:30'),(100,'REMEMBER_ME_SET',NULL,'2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Remember-me enabled on this device for 7 days.','2026-11-26 00:02:30'),(101,'OTP_SENT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-26 00:03:23'),(102,'OTP_FAILED',NULL,'2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Incorrect login OTP.','2026-11-26 00:03:46'),(103,'LOGIN_SUCCESS','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-26 00:03:58'),(104,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-26 00:03:58'),(105,'SETTINGS_CHANGED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','idle_seconds: 900 seconds -> 60 seconds','2026-11-26 00:07:36'),(106,'SESSION_TIMEOUT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Session ended after 1 minute of inactivity.','2026-11-26 00:08:44'),(107,'OTP_SENT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-26 00:09:25'),(108,'LOGIN_SUCCESS','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-26 00:10:00'),(109,'REMEMBER_ME_SET',NULL,'2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Remember-me enabled on this device for 7 days.','2026-11-26 00:10:00'),(110,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-26 00:10:00'),(111,'SETTINGS_CHANGED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','idle_seconds: 60 seconds -> 900 seconds','2026-11-26 00:10:22'),(112,'REMEMBER_ME_LOGIN','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Automatic sign-in from a remembered device.','2026-11-26 05:49:33'),(113,'LOGIN_SUCCESS','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Signed in automatically with a remember-me token (OTP skipped).','2026-11-26 05:49:33'),(114,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-26 05:49:33'),(115,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-26 05:49:41'),(116,'OTP_SENT','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-26 05:50:14'),(117,'LOGIN_SUCCESS','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-26 05:50:35'),(118,'REMEMBER_ME_SET',NULL,'2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Remember-me enabled on this device for 7 days.','2026-11-26 05:50:35'),(119,'OTP_SENT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-26 05:51:31'),(120,'LOGIN_SUCCESS','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password verified on a remembered device (OTP skipped).','2026-11-26 05:55:22'),(121,'OTP_SENT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-26 05:55:54'),(122,'LOGIN_SUCCESS','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-26 05:56:08'),(123,'REMEMBER_ME_SET',NULL,'2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Remember-me enabled on this device for 7 days.','2026-11-26 05:56:08'),(124,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-26 05:56:08'),(125,'SETTINGS_CHANGED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','idle_seconds: 900 seconds -> 60 seconds','2026-11-26 05:56:24'),(126,'SESSION_TIMEOUT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Session ended after 1 minute of inactivity.','2026-11-26 05:57:30'),(127,'LOGIN_SUCCESS','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password verified on a remembered device (OTP skipped).','2026-11-26 05:57:48'),(128,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-26 05:57:48'),(129,'APPOINTMENT_COMPLETED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin marked appointment #1 as completed.','2026-11-26 05:58:05'),(130,'OTP_SENT','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-26 05:58:41'),(131,'LOGIN_SUCCESS','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-26 05:59:14'),(132,'SESSION_TIMEOUT','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Session ended after 1 minute of inactivity.','2026-11-26 06:00:32'),(133,'OTP_SENT','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-11-26 06:01:12'),(134,'LOGIN_SUCCESS','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-11-26 06:01:34'),(135,'REMEMBER_ME_SET',NULL,'2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Remember-me enabled on this device for 7 days.','2026-11-26 06:01:34'),(136,'LOGIN_FAILED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-11-26 06:03:19'),(137,'LOGIN_SUCCESS','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password verified on a remembered device (OTP skipped).','2026-11-26 06:03:37'),(138,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-26 06:03:37'),(139,'SETTINGS_CHANGED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','idle_seconds: 60 seconds -> 900 seconds','2026-11-26 06:03:52'),(140,'LOGIN_SUCCESS','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password verified on a remembered device (OTP skipped).','2026-11-26 06:04:31'),(141,'LOGIN_FAILED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-11-26 06:38:57'),(142,'LOGIN_SUCCESS','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password verified on a remembered device (OTP skipped).','2026-11-26 06:39:14'),(143,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-11-26 06:39:15'),(144,'OTP_SENT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login OTP sent.','2026-12-01 05:40:38'),(145,'LOGIN_SUCCESS','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password and login OTP verified successfully.','2026-12-01 05:41:15'),(146,'REMEMBER_ME_SET',NULL,'2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Remember-me enabled on this device for 7 days.','2026-12-01 05:41:15'),(147,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-12-01 05:41:15'),(148,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-12-01 05:43:42'),(149,'REGISTERED','Jianpogi123','2026-1234','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','New customer account registered; email verification pending.','2026-12-01 06:25:04'),(150,'OTP_SENT','Jianpogi123','2026-1234','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Registration verification OTP sent.','2026-12-01 06:25:08'),(151,'ACCOUNT_VERIFIED',NULL,'2026-1234','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Email address verified successfully.','2026-12-01 06:25:43'),(152,'LOGIN_FAILED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-12-01 06:30:19'),(153,'LOGIN_FAILED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-12-01 06:30:46'),(154,'LOGIN_FAILED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-12-01 06:30:55'),(155,'LOCKOUT_TIER_1','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Account lockout tier 1 activated for 15 seconds.','2026-12-01 06:30:55'),(156,'ALERT_EMAIL_SENT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Lockout tier 1 alert email sent.','2026-12-01 06:30:59'),(157,'LOGIN_FAILED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-12-01 06:52:24'),(158,'CAPTCHA_FAILED','Johnaks',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login CAPTCHA validation failed.','2026-12-01 06:52:44'),(159,'LOGIN_FAILED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-12-01 06:52:53'),(160,'LOGIN_FAILED','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-12-01 06:53:19'),(161,'LOGIN_FAILED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-12-01 06:58:18'),(162,'LOCKOUT_TIER_2','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Account lockout tier 2 activated for 30 seconds.','2026-12-01 06:58:18'),(163,'ALERT_EMAIL_SENT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Lockout tier 2 alert email sent.','2026-12-01 06:58:22'),(164,'LOGIN_FAILED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-12-01 07:39:05'),(165,'ALERT_EMAIL_SENT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login attempt alert email sent.','2026-12-01 07:39:09'),(166,'CAPTCHA_FAILED','Johnaks',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login CAPTCHA validation failed.','2026-12-01 07:39:25'),(167,'LOGIN_FAILED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-12-01 07:39:38'),(168,'CAPTCHA_FAILED','Johnaks',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login CAPTCHA validation failed.','2026-12-01 07:39:48'),(169,'LOGIN_FAILED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-12-01 07:39:57'),(170,'LOCKOUT_TIER_1','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Account lockout tier 1 activated for 15 seconds.','2026-12-01 07:39:57'),(171,'ALERT_EMAIL_SENT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Lockout tier 1 alert email sent.','2026-12-01 07:40:01'),(172,'LOGIN_FAILED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-12-01 07:41:57'),(173,'ALERT_EMAIL_SENT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login attempt alert email sent.','2026-12-01 07:42:01'),(174,'LOGIN_FAILED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-12-01 07:42:13'),(175,'LOGIN_FAILED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-12-01 07:42:22'),(176,'LOCKOUT_TIER_2','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Account lockout tier 2 activated for 30 seconds.','2026-12-01 07:42:22'),(177,'ALERT_EMAIL_SENT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Lockout tier 2 alert email sent.','2026-12-01 07:42:26'),(178,'CAPTCHA_FAILED','Johnaks',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login CAPTCHA validation failed.','2026-12-01 07:48:12'),(179,'LOGIN_SUCCESS','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Password verified on a remembered device (OTP skipped).','2026-12-01 07:48:40'),(180,'ADMIN_VIEWED_DASHBOARD','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Admin viewed security dashboard.','2026-12-01 07:48:40'),(181,'SETTINGS_CHANGED','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','idle_seconds: 900 seconds -> 60 seconds','2026-12-01 07:49:24'),(182,'SESSION_TIMEOUT','Johnaks','2026-0001','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Session ended after 1 minute of inactivity.','2026-12-01 07:50:43'),(183,'LOGIN_FAILED','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-12-01 07:51:18'),(184,'ALERT_EMAIL_SENT','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login attempt alert email sent.','2026-12-01 07:51:22'),(185,'CAPTCHA_FAILED','Zannyzz',NULL,'127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Login CAPTCHA validation failed.','2026-12-01 07:51:34'),(186,'LOGIN_FAILED','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-12-01 07:51:43'),(187,'LOGIN_FAILED','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Failed login authentication attempt.','2026-12-01 07:51:52'),(188,'LOCKOUT_TIER_1','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Account lockout tier 1 activated for 15 seconds.','2026-12-01 07:51:52'),(189,'ALERT_EMAIL_SENT','Zannyzz','2026-0003','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','Lockout tier 1 alert email sent.','2026-12-01 07:51:56');
/*!40000 ALTER TABLE `activity_logs` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `appointments`
--

DROP TABLE IF EXISTS `appointments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `appointments` (
  `appointment_id` bigint(20) unsigned NOT NULL AUTO_INCREMENT,
  `user_id` char(9) NOT NULL,
  `device_id` bigint(20) unsigned NOT NULL,
  `issue_category` varchar(60) NOT NULL,
  `issue_description` text NOT NULL,
  `requested_date` date NOT NULL,
  `requested_time` char(5) NOT NULL,
  `scheduled_date` date NOT NULL,
  `scheduled_time` char(5) NOT NULL,
  `status` enum('Pending','Accepted','Reschedule Proposed','Declined','Cancelled','Completed') NOT NULL DEFAULT 'Pending',
  `admin_note` varchar(500) DEFAULT NULL,
  `customer_note` varchar(500) DEFAULT NULL,
  `reviewed_by` char(9) DEFAULT NULL,
  `reviewed_at` datetime DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `updated_at` timestamp NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`appointment_id`),
  KEY `idx_appt_user` (`user_id`),
  KEY `idx_appt_status_date` (`status`,`scheduled_date`),
  KEY `fk_appt_device_owner` (`device_id`,`user_id`),
  CONSTRAINT `fk_appt_device_owner` FOREIGN KEY (`device_id`, `user_id`) REFERENCES `devices` (`device_id`, `user_id`),
  CONSTRAINT `fk_appt_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id_number`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `appointments`
--

LOCK TABLES `appointments` WRITE;
/*!40000 ALTER TABLE `appointments` DISABLE KEYS */;
INSERT INTO `appointments` VALUES (1,'2026-0003',3,'Will not turn on','the laptop won\'t power on or turn on','2026-11-28','09:00','2026-11-28','09:00','Completed',NULL,NULL,'2026-0001','2026-11-26 13:58:05','2026-11-25 23:53:50','2026-11-26 05:58:05');
/*!40000 ALTER TABLE `appointments` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_questions`
--

DROP TABLE IF EXISTS `auth_questions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `auth_questions` (
  `question_id` tinyint(3) unsigned NOT NULL,
  `question_text` varchar(255) NOT NULL,
  PRIMARY KEY (`question_id`),
  UNIQUE KEY `question_text` (`question_text`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_questions`
--

LOCK TABLES `auth_questions` WRITE;
/*!40000 ALTER TABLE `auth_questions` DISABLE KEYS */;
INSERT INTO `auth_questions` VALUES (8,'What dish did you cook for the first time?'),(4,'What is your mother\'s maiden first name?'),(5,'What street did you live on in Grade 1?'),(6,'What was the first song you learned by heart?'),(7,'What was the name of your elementary school?'),(1,'What was the name of your first pet?'),(2,'Who was your best friend in elementary school?'),(3,'Who was your favorite teacher in high school?');
/*!40000 ALTER TABLE `auth_questions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `devices`
--

DROP TABLE IF EXISTS `devices`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `devices` (
  `device_id` bigint(20) unsigned NOT NULL AUTO_INCREMENT,
  `user_id` char(9) NOT NULL,
  `device_type` enum('Laptop','Desktop') NOT NULL,
  `brand` varchar(50) NOT NULL,
  `purchase_date` date DEFAULT NULL,
  `serial_ciphertext` longblob DEFAULT NULL,
  `serial_nonce` varbinary(12) DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`device_id`),
  UNIQUE KEY `uq_device_owner` (`device_id`,`user_id`),
  KEY `idx_devices_user` (`user_id`),
  CONSTRAINT `fk_devices_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id_number`),
  CONSTRAINT `chk_serial_encryption` CHECK (`serial_ciphertext` is null and `serial_nonce` is null or `serial_ciphertext` is not null and `serial_nonce` is not null)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `devices`
--

LOCK TABLES `devices` WRITE;
/*!40000 ALTER TABLE `devices` DISABLE KEYS */;
INSERT INTO `devices` VALUES (1,'2026-0001','Laptop','Acer','2026-06-16',NULL,NULL,'2026-11-23 10:38:12'),(2,'2026-0002','Laptop','Lenovo','2026-01-27',NULL,NULL,'2026-11-25 06:56:36'),(3,'2026-0003','Laptop','Lenovo','2025-01-30',NULL,NULL,'2026-11-25 10:25:28'),(4,'2026-0004','Desktop','ASUS','2024-06-15',0x27A94C41B8DC15DB7AEBB8EE6F9A6BECA87F3D2DFCEE060DAE382EC30ECEDCFF27,0x1F1639BCEA6AC137DABD1F50,'2026-12-04 15:26:20'),(5,'2026-1234','Laptop','Dell','2025-01-10',0x155A568660FC062E49E196963A148F1A37A19D3619104C664B293F9B33E05EE786,0xEB467EEDF77097CEDA62C131,'2026-12-04 15:26:20');
/*!40000 ALTER TABLE `devices` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `ip_blocks`
--

DROP TABLE IF EXISTS `ip_blocks`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `ip_blocks` (
  `block_id` bigint(20) unsigned NOT NULL AUTO_INCREMENT,
  `ip_address` varchar(45) NOT NULL,
  `blocked_at` datetime NOT NULL,
  `expires_at` datetime NOT NULL,
  `reason` varchar(255) NOT NULL,
  PRIMARY KEY (`block_id`),
  KEY `idx_ip_block_expiry` (`ip_address`,`expires_at`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `ip_blocks`
--

LOCK TABLES `ip_blocks` WRITE;
/*!40000 ALTER TABLE `ip_blocks` DISABLE KEYS */;
INSERT INTO `ip_blocks` VALUES (1,'198.51.100.11','2026-12-03 21:26:20','2026-12-03 21:36:20','10 failed login attempts within 10 minutes'),(2,'198.51.100.12','2026-12-02 21:26:20','2026-12-02 21:36:20','10 failed login attempts within 10 minutes'),(3,'198.51.100.13','2026-12-01 21:26:20','2026-12-01 21:36:20','10 failed login attempts within 10 minutes'),(4,'198.51.100.14','2026-11-30 21:26:20','2026-11-30 21:36:20','10 failed login attempts within 10 minutes'),(5,'198.51.100.15','2026-11-29 21:26:20','2026-11-29 21:36:20','10 failed login attempts within 10 minutes');
/*!40000 ALTER TABLE `ip_blocks` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `login_attempts`
--

DROP TABLE IF EXISTS `login_attempts`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `login_attempts` (
  `attempt_id` bigint(20) unsigned NOT NULL AUTO_INCREMENT,
  `username_typed` varchar(255) DEFAULT NULL,
  `user_id` char(9) DEFAULT NULL,
  `attempt_type` enum('login','security_answer') NOT NULL DEFAULT 'login',
  `ip_address` varchar(45) NOT NULL,
  `successful` tinyint(1) NOT NULL DEFAULT 0,
  `attempted_at` timestamp NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`attempt_id`),
  KEY `idx_ip_attempt_time` (`ip_address`,`attempted_at`),
  KEY `idx_user_attempt_time` (`user_id`,`attempted_at`),
  KEY `idx_attempt_type_time` (`attempt_type`,`attempted_at`),
  CONSTRAINT `fk_attempt_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id_number`)
) ENGINE=InnoDB AUTO_INCREMENT=87 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `login_attempts`
--

LOCK TABLES `login_attempts` WRITE;
/*!40000 ALTER TABLE `login_attempts` DISABLE KEYS */;
INSERT INTO `login_attempts` VALUES (1,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-23 15:09:37'),(2,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-24 01:39:12'),(3,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-24 01:40:01'),(4,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-24 01:43:31'),(5,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-11-24 14:04:05'),(6,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-11-24 14:04:22'),(7,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-25 00:25:25'),(8,'Johnaks864',NULL,'login','127.0.0.1',0,'2026-11-25 00:26:59'),(9,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-11-25 00:28:16'),(10,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-11-25 00:33:39'),(11,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-11-25 00:34:09'),(12,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-11-25 01:07:53'),(13,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-11-25 01:08:20'),(14,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-11-25 01:08:36'),(15,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-11-25 01:08:53'),(16,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-25 01:09:36'),(17,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-11-25 01:24:08'),(18,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-11-25 01:24:28'),(19,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-11-25 01:24:44'),(20,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-11-25 04:38:45'),(21,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-25 04:43:13'),(22,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-25 04:55:25'),(23,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-25 06:45:49'),(24,'TTT',NULL,'login','127.0.0.1',0,'2026-11-25 06:48:03'),(25,'TTT',NULL,'login','127.0.0.1',0,'2026-11-25 06:48:15'),(26,'Peterhen','2026-0002','login','127.0.0.1',1,'2026-11-25 06:58:13'),(27,'Peterhen','2026-0002','login','127.0.0.1',1,'2026-11-25 07:00:20'),(28,'Peterhen','2026-0002','login','127.0.0.1',1,'2026-11-25 07:03:29'),(29,'Peterhen','2026-0002','login','127.0.0.1',1,'2026-11-25 07:06:36'),(30,'Peterhen','2026-0002','login','127.0.0.1',1,'2026-11-25 07:07:57'),(31,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-25 07:09:13'),(32,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-25 07:11:02'),(33,'Peterhen','2026-0002','login','127.0.0.1',1,'2026-11-25 07:25:20'),(34,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-25 07:32:55'),(35,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-25 07:33:56'),(36,'Peterhen','2026-0002','login','127.0.0.1',0,'2026-11-25 07:40:23'),(37,'Peterhen','2026-0002','login','127.0.0.1',0,'2026-11-25 07:40:37'),(38,'Peterhen','2026-0002','login','127.0.0.1',1,'2026-11-25 10:21:43'),(39,'Zannyzz','2026-0003','login','127.0.0.1',1,'2026-11-25 10:30:11'),(40,'Zannyzz','2026-0003','login','127.0.0.1',1,'2026-11-25 10:38:43'),(41,'Zannyzz','2026-0003','login','127.0.0.1',1,'2026-11-25 11:06:42'),(42,'Zannyzz','2026-0003','login','127.0.0.1',1,'2026-11-25 11:12:57'),(43,'Zannyzz','2026-0003','login','127.0.0.1',1,'2026-11-25 11:58:29'),(44,'Johnaks864',NULL,'login','127.0.0.1',0,'2026-11-25 23:33:01'),(45,'Johnaks864',NULL,'login','127.0.0.1',0,'2026-11-25 23:35:37'),(46,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-25 23:37:47'),(47,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-25 23:40:40'),(48,'Zannyzz','2026-0003','login','127.0.0.1',1,'2026-11-25 23:43:55'),(49,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-25 23:54:30'),(50,'Zannyzyy',NULL,'login','127.0.0.1',0,'2026-11-25 23:56:56'),(51,'Zannyzyy',NULL,'login','127.0.0.1',0,'2026-11-25 23:57:13'),(52,'Zannyzyy',NULL,'login','127.0.0.1',0,'2026-11-25 23:57:39'),(53,'Zannyzyy',NULL,'login','127.0.0.1',0,'2026-11-25 23:58:07'),(54,'Zannyzz','2026-0003','login','127.0.0.1',1,'2026-11-26 00:02:05'),(55,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-26 00:03:20'),(56,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-26 00:09:23'),(57,'Zannyzz','2026-0003','login','127.0.0.1',1,'2026-11-26 05:50:11'),(58,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-26 05:51:27'),(59,'Zannyzz','2026-0003','login','127.0.0.1',1,'2026-11-26 05:55:22'),(60,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-26 05:55:44'),(61,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-26 05:57:48'),(62,'Zannyzz','2026-0003','login','127.0.0.1',1,'2026-11-26 05:58:37'),(63,'Zannyzz','2026-0003','login','127.0.0.1',1,'2026-11-26 06:01:06'),(64,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-11-26 06:03:19'),(65,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-26 06:03:37'),(66,'Zannyzz','2026-0003','login','127.0.0.1',1,'2026-11-26 06:04:31'),(67,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-11-26 06:38:57'),(68,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-11-26 06:39:14'),(69,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-12-01 05:40:36'),(70,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-12-01 06:30:19'),(71,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-12-01 06:30:46'),(72,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-12-01 06:30:55'),(73,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-12-01 06:52:24'),(74,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-12-01 06:52:53'),(75,'Zannyzz','2026-0003','login','127.0.0.1',0,'2026-12-01 06:53:19'),(76,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-12-01 06:58:18'),(77,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-12-01 07:39:05'),(78,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-12-01 07:39:38'),(79,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-12-01 07:39:57'),(80,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-12-01 07:41:57'),(81,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-12-01 07:42:13'),(82,'Johnaks','2026-0001','login','127.0.0.1',0,'2026-12-01 07:42:22'),(83,'Johnaks','2026-0001','login','127.0.0.1',1,'2026-12-01 07:48:40'),(84,'Zannyzz','2026-0003','login','127.0.0.1',0,'2026-12-01 07:51:18'),(85,'Zannyzz','2026-0003','login','127.0.0.1',0,'2026-12-01 07:51:43'),(86,'Zannyzz','2026-0003','login','127.0.0.1',0,'2026-12-01 07:51:52');
/*!40000 ALTER TABLE `login_attempts` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `otp_codes`
--

DROP TABLE IF EXISTS `otp_codes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `otp_codes` (
  `otp_id` bigint(20) unsigned NOT NULL AUTO_INCREMENT,
  `user_id` char(9) NOT NULL,
  `otp_hash` varchar(255) NOT NULL,
  `purpose` enum('registration','login','password_reset') NOT NULL,
  `expires_at` datetime NOT NULL,
  `attempts` tinyint(3) unsigned NOT NULL DEFAULT 0,
  `used_at` datetime DEFAULT NULL,
  `cancelled_at` datetime DEFAULT NULL,
  `resend_count` tinyint(3) unsigned NOT NULL DEFAULT 0,
  `last_sent_at` datetime NOT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`otp_id`),
  KEY `idx_otp_user_purpose` (`user_id`,`purpose`),
  KEY `idx_otp_expiry` (`expires_at`),
  CONSTRAINT `fk_otp_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id_number`),
  CONSTRAINT `chk_otp_attempts` CHECK (`attempts` <= 3)
) ENGINE=InnoDB AUTO_INCREMENT=50 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `otp_codes`
--

LOCK TABLES `otp_codes` WRITE;
/*!40000 ALTER TABLE `otp_codes` DISABLE KEYS */;
INSERT INTO `otp_codes` VALUES (1,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$JJ6U1mwI2nyrUwd3XPU+Qw$WyZ6l1gII3E8vq2HNEZ65GODmk1NXg284UuuzXPKIpc','registration','2026-11-23 18:43:12',0,'2026-11-23 18:39:47',NULL,0,'2026-11-23 18:38:12','2026-11-23 10:38:12'),(2,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$4v/WyiL6D+k7Sxpb22MPww$Bwj3LU/aR0G18vDNLfJQUrDrjc1cyDb2fJg6mXy19Nc','login','2026-11-23 23:14:37',0,NULL,'2026-11-23 23:11:01',0,'2026-11-23 23:09:37','2026-11-23 15:09:37'),(3,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$mQrg4RhL1JSILp8Ddp+qfw$jhU2Xq5hKqykOUclM8g5eEXuW+srkuhq0k7Fowr/WZM','login','2026-11-23 23:16:01',0,NULL,'2026-11-24 09:39:12',1,'2026-11-23 23:11:01','2026-11-23 15:11:01'),(4,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$XMkhTannhnKGSFXUtxRpEg$VYiv0kjbQNiYl2ClOft0GSf4vOw14uSQwor463+05Cc','login','2026-11-24 09:44:13',0,NULL,'2026-11-24 09:40:01',0,'2026-11-24 09:39:13','2026-11-24 01:39:13'),(5,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$zSOa1QgEyPkssoFZKj6q0Q$vYH4VUjwIbQ8YEIpFCYjpfq55VC8Hd9bE23SV2bL+us','login','2026-11-24 09:45:01',0,NULL,'2026-11-24 09:43:31',0,'2026-11-24 09:40:01','2026-11-24 01:40:01'),(6,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$j4RHtAvB7yNhX4VvInQ0Ww$fvoitfwgx+SBw3mRTzZE2v/NSMLUV858DPc6fdVViGQ','login','2026-11-24 09:48:31',0,NULL,'2026-11-24 09:44:44',0,'2026-11-24 09:43:31','2026-11-24 01:43:31'),(7,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$6fYqyX6E53ieLqXodXKttQ$A/FnjqqRAjih8QDr919zPk4Sz7a34mK9A+e7nujhSbU','login','2026-11-24 09:49:44',0,NULL,'2026-11-25 08:25:25',1,'2026-11-24 09:44:44','2026-11-24 01:44:44'),(8,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$lsW+VhK78VJnDp6nSQrLiQ$9DuphQkZTFxk63QPhIdXA0hT+NeLyskeJiGbQvnVjPA','password_reset','2026-11-24 22:23:02',0,'2026-11-24 22:19:36',NULL,0,'2026-11-24 22:18:02','2026-11-24 14:18:02'),(9,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$ddbiA08EKL8EmhFG/hQZxA$04xl7SjV6kk+8r6rxFVEWrz0VNaqrX1dVgckeoi8O30','login','2026-11-25 08:30:25',0,'2026-11-25 08:26:04',NULL,0,'2026-11-25 08:25:25','2026-11-25 00:25:25'),(10,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$Jp31YnJLSgI3N+EPikMX2g$mFEYiEFnB0UuDR0GAkV7OlGyUzgXofDEb3T8R+CQLI0','password_reset','2026-11-25 08:33:43',1,'2026-11-25 08:29:31',NULL,0,'2026-11-25 08:28:43','2026-11-25 00:28:43'),(11,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$zVZZY6thGzbxELQghOFw7w$Zmj3VYwVRdCNI0lc+XzQ6DhR/ZYtcm1xabwKPNctUBo','password_reset','2026-11-25 08:39:30',1,NULL,'2026-11-26 07:36:21',0,'2026-11-25 08:34:30','2026-11-25 00:34:30'),(12,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$9RHoZmuwaRtZr98TLRXNeA$BmwgeZWCVDJ1P1kCaka7eTUbJDfl9wZPGVF+q0xOcb0','login','2026-11-25 09:14:36',0,NULL,'2026-11-25 12:43:13',0,'2026-11-25 09:09:36','2026-11-25 01:09:36'),(13,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$HbcdkZrdeEo5HjkDm3JP5A$8bNGa+FVffjuamfPTxvetkHOBi4JvSbxm8/Sfx5UIOE','login','2026-11-25 12:48:13',0,'2026-11-25 12:43:46',NULL,0,'2026-11-25 12:43:13','2026-11-25 04:43:13'),(14,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$oTLxK97FsviS7sWpWnEViQ$/a+LEbfV+IzofJ8qMNt1TDrUgVIU6ahHeCuu2gTznDk','login','2026-11-25 13:00:25',0,'2026-11-25 12:55:49',NULL,0,'2026-11-25 12:55:25','2026-11-25 04:55:25'),(15,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$Dtny+2WNcjf5X95ZRMbNdw$XnT0i+TlAnO1lbMHOa0T4uB2FZfX9c3FiJZzMHFwLKQ','login','2026-11-25 14:50:49',0,'2026-11-25 14:46:17',NULL,0,'2026-11-25 14:45:49','2026-11-25 06:45:49'),(16,'2026-0002','$argon2id$v=19$m=65536,t=3,p=4$EkvXPFF37C3H9KHCx76FPA$5AbKPWqlVl7wGBBGRpll2Ozmi/aQ9y5QwBn53ns8jFo','registration','2026-11-25 15:01:36',1,'2026-11-25 14:57:42',NULL,0,'2026-11-25 14:56:36','2026-11-25 06:56:36'),(17,'2026-0002','$argon2id$v=19$m=65536,t=3,p=4$I3eTe+y0oZjQgvY2B4jCEQ$5xrY6sLL3yf7kGRLVMgVHNvy012LG0JbKHJdzecL9Ss','login','2026-11-25 15:03:14',1,'2026-11-25 14:58:40',NULL,0,'2026-11-25 14:58:14','2026-11-25 06:58:14'),(18,'2026-0002','$argon2id$v=19$m=65536,t=3,p=4$YjEe4Rz+Z1gaHRsFV5WEHg$Z++HpoTHiO/1cwHtNbhs3WCUSKeHwI3T3I+SnE800t4','login','2026-11-25 15:05:20',0,NULL,'2026-11-25 15:03:29',0,'2026-11-25 15:00:20','2026-11-25 07:00:20'),(19,'2026-0002','$argon2id$v=19$m=65536,t=3,p=4$NFCPIbi6K/IjkyTsZe0OTQ$+WFqOiw1KmuqCGCOVB13MVfQ+ukhdklcy8XbpbXt6qk','login','2026-11-25 15:08:29',3,NULL,'2026-11-25 15:04:58',0,'2026-11-25 15:03:29','2026-11-25 07:03:29'),(20,'2026-0002','$argon2id$v=19$m=65536,t=3,p=4$0bVRcgrDcr/Qzob1EsTcKQ$z62PIr32HpQRI1G1AxENUdYojCafxfUC50H99h6Z+3c','login','2026-11-25 15:10:04',0,NULL,'2026-11-25 15:06:36',1,'2026-11-25 15:05:04','2026-11-25 07:05:04'),(21,'2026-0002','$argon2id$v=19$m=65536,t=3,p=4$a02NzWUdEiNZTS5iGsGzzw$VxPBh8sEdLem64/Ij3ZxlBud8BS7iWCCxM+RVjzMRug','login','2026-11-25 15:11:36',0,'2026-11-25 15:07:03',NULL,0,'2026-11-25 15:06:36','2026-11-25 07:06:36'),(22,'2026-0002','$argon2id$v=19$m=65536,t=3,p=4$Ofxj/uibIoqs8fpkxnU/Ig$iDJgEMXNiLTAZPWUuEEkESDEwQMBmvy+CQTjEcOg0VA','login','2026-11-25 15:12:57',0,'2026-11-25 15:08:17',NULL,0,'2026-11-25 15:07:57','2026-11-25 07:07:57'),(23,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$LPB/EXMokx70LbkrtoOetw$ndeE0LIxeKRY4mspqL/ZAWop40Jz1JWatH6fIsasgrc','login','2026-11-25 15:14:13',0,'2026-11-25 15:09:38',NULL,0,'2026-11-25 15:09:13','2026-11-25 07:09:13'),(24,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$X3lMJExmW7YR9EmRrLLohQ$cCla6vfej+afQYf2kzcDwkGXqSDqUDc1RIgHQPNfBCI','login','2026-11-25 15:16:02',0,'2026-11-25 15:11:26',NULL,0,'2026-11-25 15:11:02','2026-11-25 07:11:02'),(25,'2026-0002','$argon2id$v=19$m=65536,t=3,p=4$3zvM+nOjnooWk1qvKQsayA$Z1q30aLs6r9qlELCwbXUV1Jiku9QzXj6Vgdvml9vQSE','login','2026-11-25 15:30:20',0,'2026-11-25 15:25:52',NULL,0,'2026-11-25 15:25:20','2026-11-25 07:25:20'),(26,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$R0g7viSTIro/h/roRUUW0Q$2XVCMOsZ0k/iOn3EMC6+jqT/YLLsh0Yz2qW2X+a4ip4','login','2026-11-25 15:37:55',0,'2026-11-25 15:33:30',NULL,0,'2026-11-25 15:32:55','2026-11-25 07:32:55'),(27,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$3os8R3VGvjXC2JnEzsD0mA$kVTLRf1zC1B+aIRwjPSNNVY6QDPsBZllwzDjQ5mye1E','login','2026-11-25 15:38:56',0,'2026-11-25 15:34:11',NULL,0,'2026-11-25 15:33:56','2026-11-25 07:33:56'),(28,'2026-0002','$argon2id$v=19$m=65536,t=3,p=4$Ovk+Flknjw2XAmnX3g+42g$1yOfS16ANkhlnFtS7RGXxXI8EwkuvzwLiitv6Zl1eJA','password_reset','2026-11-25 15:47:22',0,'2026-11-25 15:42:47',NULL,0,'2026-11-25 15:42:22','2026-11-25 07:42:22'),(29,'2026-0002','$argon2id$v=19$m=65536,t=3,p=4$onu8+sHv6mauKeokRPvNoQ$i2pHFu1J4QR+CtaZSZTuQBCKOkOWl/GtAsab8wemooA','password_reset','2026-11-25 15:51:05',0,'2026-11-25 15:46:55',NULL,0,'2026-11-25 15:46:05','2026-11-25 07:46:05'),(30,'2026-0002','$argon2id$v=19$m=65536,t=3,p=4$K2tt6yW0/6angwH1krU+QQ$28RTK4obiGSyBkKeLsGvhHP6OcvaJEBab6Gq3b6JTEQ','login','2026-11-25 18:26:43',0,NULL,NULL,0,'2026-11-25 18:21:43','2026-11-25 10:21:43'),(31,'2026-0003','$argon2id$v=19$m=65536,t=3,p=4$+VKS/XBFCBTMdQMmYbL2MQ$K7evSvQKrls1qZXNNUcyPzkyp00TUpixImO8ilgY0v0','registration','2026-11-25 18:30:28',0,'2026-11-25 18:26:35',NULL,0,'2026-11-25 18:25:28','2026-11-25 10:25:28'),(32,'2026-0003','$argon2id$v=19$m=65536,t=3,p=4$Bdpddtzvq5+AAzceiIM5rw$Y6esd1bHel2QemLzTgHhs1t3iHy2vCXddogt077oHh4','login','2026-11-25 18:35:11',0,NULL,'2026-11-25 18:38:43',0,'2026-11-25 18:30:11','2026-11-25 10:30:11'),(33,'2026-0003','$argon2id$v=19$m=65536,t=3,p=4$qafPWa6Zdlxrz14CI+9ugw$aPybsi2NZw0xvRpXtksv3ekmh6uA7tblz1otlVs1qJo','login','2026-11-25 18:43:43',0,NULL,'2026-11-25 19:06:42',0,'2026-11-25 18:38:43','2026-11-25 10:38:43'),(34,'2026-0003','$argon2id$v=19$m=65536,t=3,p=4$gVK5z01jvQx0JxpTsnf/Hg$Azbx2aqfYi08cG8LE4MG3EDeGqqW+voSoOJwUYizq6g','login','2026-11-25 19:11:42',0,'2026-11-25 19:07:38',NULL,0,'2026-11-25 19:06:42','2026-11-25 11:06:42'),(35,'2026-0003','$argon2id$v=19$m=65536,t=3,p=4$b/8h70c++CqdzV33tfyLPQ$zysb+STKEh7udb/gdoiRu9ctxpKQdgxoWHzIItBj0nA','login','2026-11-25 19:17:57',1,'2026-11-25 19:13:30',NULL,0,'2026-11-25 19:12:57','2026-11-25 11:12:57'),(36,'2026-0003','$argon2id$v=19$m=65536,t=3,p=4$vJ2ngNx+WmJz1DzHl9HR3g$Tjc0rn7iWdvG07gCFppMKNUxO44Mmfd4eq3orGqc6U0','login','2026-11-25 20:03:29',0,'2026-11-25 19:58:50',NULL,0,'2026-11-25 19:58:29','2026-11-25 11:58:29'),(37,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$qS8FGySXztWg+70pOLs2yA$6aVRG1PL4yuTUWD0vtLIDmVBZj0PonUAU6Knbb2acVA','password_reset','2026-11-26 07:41:21',0,'2026-11-26 07:36:43',NULL,0,'2026-11-26 07:36:21','2026-11-25 23:36:21'),(38,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$OqiIdk5zqo1zx2sUe/FNUA$0DRXXIFc6gVcgW4FWHYktzP9pv1xqV06cfoUEm+n9y4','login','2026-11-26 07:42:48',0,'2026-11-26 07:38:34',NULL,0,'2026-11-26 07:37:48','2026-11-25 23:37:48'),(39,'2026-0003','$argon2id$v=19$m=65536,t=3,p=4$1Q4p3ucOiA9GDe1o/f0uVw$RgKg9QLFPnSuY3lrgMs60dHhBy4ZUYNWwlsH6B8BlaE','login','2026-11-26 07:48:55',0,'2026-11-26 07:44:20',NULL,0,'2026-11-26 07:43:55','2026-11-25 23:43:55'),(40,'2026-0003','$argon2id$v=19$m=65536,t=3,p=4$DOjkk5fBMbehv/MEkmjd6w$c3jOZnBb5iWwdjHUWcgvJDNG3fGHy3saD13XlSWbqUw','login','2026-11-26 08:07:06',0,'2026-11-26 08:02:30',NULL,0,'2026-11-26 08:02:06','2026-11-26 00:02:06'),(41,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$N7ki5SR0A5Npt/WqUou2Gw$lZQcqT725l+OACqx/hZdEe/LKS6or0CjZ1xe5R6tJGA','login','2026-11-26 08:08:20',1,'2026-11-26 08:03:58',NULL,0,'2026-11-26 08:03:20','2026-11-26 00:03:20'),(42,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$vUi1SXV2cmZr/AdEUa/18w$bXDZF5Jh46b/3AY3zZZJg3Ykpn3CxyFQ6VuYKuA4qXc','login','2026-11-26 08:14:23',0,'2026-11-26 08:10:00',NULL,0,'2026-11-26 08:09:23','2026-11-26 00:09:23'),(43,'2026-0003','$argon2id$v=19$m=65536,t=3,p=4$8BqDjz0+bK3exhtb9DJ+vw$8rsujfFjwLcrjKaKxeOg0Siw4ipgmma1TEyhbw+P/5I','login','2026-11-26 13:55:11',0,'2026-11-26 13:50:35',NULL,0,'2026-11-26 13:50:11','2026-11-26 05:50:11'),(44,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$iIjeZyaiGsEnXC0BFHHL3A$nR29hTIJk98u2MZSDJa3Gf9aueVo4C4SRutgsTqmm+I','login','2026-11-26 13:56:27',0,NULL,'2026-11-26 13:55:45',0,'2026-11-26 13:51:27','2026-11-26 05:51:27'),(45,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$Phi5yEN68LJNSgTYzyrC2A$FO7GUPNybSK2+eW8p88zezIA0DwgqlHkjZ9IzyfOZoM','login','2026-11-26 14:00:45',0,'2026-11-26 13:56:08',NULL,0,'2026-11-26 13:55:45','2026-11-26 05:55:45'),(46,'2026-0003','$argon2id$v=19$m=65536,t=3,p=4$J45HHhdcgNI/Zb5Z1tmaxA$EAQdzbGUv/M3DSg7tQf7BPmCDbUxtx+h+hsIuUo657w','login','2026-11-26 14:03:37',0,'2026-11-26 13:59:14',NULL,0,'2026-11-26 13:58:37','2026-11-26 05:58:37'),(47,'2026-0003','$argon2id$v=19$m=65536,t=3,p=4$ifmM053kLMxjwyMpjPNG4w$kM19dHS9IY8cGGWqid8jugHVgIihSK27/hW7mhafYcE','login','2026-11-26 14:06:06',0,'2026-11-26 14:01:34',NULL,0,'2026-11-26 14:01:06','2026-11-26 06:01:06'),(48,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$UgoelbLt0g5BAG44wtbemA$ZJXJuM5pG4chRuJHVGmeegjBFPV8dsQkuXvDheqxTrg','login','2026-12-01 13:45:36',0,'2026-12-01 13:41:15',NULL,0,'2026-12-01 13:40:36','2026-12-01 05:40:36'),(49,'2026-1234','$argon2id$v=19$m=65536,t=3,p=4$thRSbEdHIzl3b4weNWPgqQ$vgmIy6Zo+nJA7TBt3HuGpSFdhXrYwRtMkURrd/ZvngA','registration','2026-12-01 14:30:04',0,'2026-12-01 14:25:43',NULL,0,'2026-12-01 14:25:04','2026-12-01 06:25:04');
/*!40000 ALTER TABLE `otp_codes` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `password_history`
--

DROP TABLE IF EXISTS `password_history`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `password_history` (
  `history_id` bigint(20) unsigned NOT NULL AUTO_INCREMENT,
  `user_id` char(9) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`history_id`),
  KEY `idx_password_history_user` (`user_id`,`created_at`),
  CONSTRAINT `fk_password_history_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id_number`)
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `password_history`
--

LOCK TABLES `password_history` WRITE;
/*!40000 ALTER TABLE `password_history` DISABLE KEYS */;
INSERT INTO `password_history` VALUES (1,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$AWWNCVxljur/8L3c9BRYLw$Qlde4h/GVlWGy3oMTCBHSv+WtM85VgV5vxGmoApQ90A','2026-11-24 14:23:09'),(2,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$t7NLEzuE8eigD05ZdgFIxA$QJzrntVzpym3I+yhm7mEeXVhevRMizUV74DLNkGpWrs','2026-11-25 00:33:09'),(7,'2026-0001','$argon2id$v=19$m=65536,t=3,p=4$BbuG6UJNOmweg5A552XnhA$/UeN+efXjWOSJVbQ7YDLntmnWkYMR8Zpolq/xnr4JEk','2026-11-25 23:37:11'),(8,'2026-0004','$argon2id$v=19$m=65536,t=3,p=4$EEpLlwlUOVzgf5ERo+LQXw$YyaAX3w5O8QHI74OO54OQTyu4JoyRRlnsVuaFN9b5v8','2026-12-04 15:26:20'),(9,'2026-0004','$argon2id$v=19$m=65536,t=3,p=4$LfxiTp0tVTpDc5GGxzspPg$VcBG7xj2qZAIPM+2pH2W7KIxrXNN+wIxMa9646+ql3A','2026-12-04 15:26:20');
/*!40000 ALTER TABLE `password_history` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `remember_tokens`
--

DROP TABLE IF EXISTS `remember_tokens`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `remember_tokens` (
  `token_id` bigint(20) unsigned NOT NULL AUTO_INCREMENT,
  `user_id` char(9) NOT NULL,
  `token_hash` char(64) NOT NULL,
  `expires_at` datetime NOT NULL,
  `last_used_at` datetime DEFAULT NULL,
  `ip_address` varchar(45) NOT NULL,
  `user_agent` varchar(255) DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`token_id`),
  UNIQUE KEY `token_hash` (`token_hash`),
  KEY `idx_remember_user` (`user_id`),
  KEY `idx_remember_expiry` (`expires_at`),
  CONSTRAINT `fk_remember_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id_number`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `remember_tokens`
--

LOCK TABLES `remember_tokens` WRITE;
/*!40000 ALTER TABLE `remember_tokens` DISABLE KEYS */;
INSERT INTO `remember_tokens` VALUES (1,'2026-0001','4eda9619889b2d2f9d398aac52f4f19b23173b93d2897f881891066a6a3299d6','2026-12-03 07:38:34','2026-11-26 07:54:30','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','2026-11-25 23:38:34'),(2,'2026-0003','2faf34af260fff0abd25b3783f51c2e9d8ad2fab6b85b7f359ca5695b44a33fc','2026-12-03 08:02:30','2026-11-26 08:02:30','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','2026-11-26 00:02:30'),(3,'2026-0001','7e12196e42f32cc1ec1147dada760953d5b0f259dc6f26474f756e24b9224419','2026-12-03 08:10:00','2026-11-26 13:49:33','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','2026-11-26 00:10:00'),(4,'2026-0003','9b996d0a652c80da9f12a3b3b549bcb9d6921a615e38d8dcbcffa35de01ebf2b','2026-12-03 13:50:35','2026-11-26 13:55:22','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','2026-11-26 05:50:35'),(5,'2026-0001','7b01c73ee68f7a3595c6b388933b11e8d5fce4ded579c001d6831ff7fee7bccd','2026-12-03 13:56:08','2026-11-26 14:39:14','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','2026-11-26 05:56:08'),(6,'2026-0003','e56129448def9054e30ca7f63fa92767b5669a341093758c23a4b150db60f388','2026-12-03 14:01:34','2026-11-26 14:04:31','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','2026-11-26 06:01:34'),(7,'2026-0001','4d42d4ffad3c47ad4b65e0be2de34b84150412b99d3d0e5ae37b0cf69e3ce726','2026-12-08 13:41:15','2026-12-01 15:48:40','127.0.0.1','Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36','2026-12-01 05:41:15');
/*!40000 ALTER TABLE `remember_tokens` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `repair_requests`
--

DROP TABLE IF EXISTS `repair_requests`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `repair_requests` (
  `ticket_id` bigint(20) unsigned NOT NULL AUTO_INCREMENT,
  `user_id` char(9) NOT NULL,
  `device_id` bigint(20) unsigned NOT NULL,
  `assigned_technician_id` char(9) DEFAULT NULL,
  `issue_category` varchar(60) NOT NULL,
  `issue_description` text NOT NULL,
  `status` enum('Pending','Assigned','Diagnosing','In Repair','Waiting for Parts','Completed','Released','Cancelled') NOT NULL DEFAULT 'Pending',
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `updated_at` timestamp NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`ticket_id`),
  KEY `idx_repair_customer` (`user_id`),
  KEY `idx_repair_technician` (`assigned_technician_id`),
  KEY `idx_repair_status` (`status`),
  KEY `fk_repair_device_owner` (`device_id`,`user_id`),
  CONSTRAINT `fk_repair_customer` FOREIGN KEY (`user_id`) REFERENCES `users` (`id_number`),
  CONSTRAINT `fk_repair_device_owner` FOREIGN KEY (`device_id`, `user_id`) REFERENCES `devices` (`device_id`, `user_id`),
  CONSTRAINT `fk_repair_technician` FOREIGN KEY (`assigned_technician_id`) REFERENCES `users` (`id_number`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `repair_requests`
--

LOCK TABLES `repair_requests` WRITE;
/*!40000 ALTER TABLE `repair_requests` DISABLE KEYS */;
INSERT INTO `repair_requests` VALUES (1,'2026-0001',1,'2026-1234','Battery / Charging','Laptop battery drains rapidly and shuts off at 30%.','Diagnosing','2026-12-04 15:26:20','2026-12-04 15:26:20'),(2,'2026-0002',2,'2026-1234','Overheating / Fan','Thermal throttling and loud cooling fan noise under load.','In Repair','2026-12-04 15:26:20','2026-12-04 15:26:20'),(3,'2026-0003',3,'2026-1234','Display / Screen','Screen flickers intermittently when tilting the hinge.','Waiting for Parts','2026-12-04 15:26:20','2026-12-04 15:26:20'),(4,'2026-0004',4,'2026-1234','Operating System','Boot loop after system update; needs OS recovery.','Completed','2026-12-04 15:26:20','2026-12-04 15:26:20'),(5,'2026-1234',5,'2026-1234','Hardware Upgrade','Upgrade RAM from 8GB to 16GB and clean thermal paste.','Pending','2026-12-04 15:26:20','2026-12-04 15:26:20');
/*!40000 ALTER TABLE `repair_requests` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `repair_updates`
--

DROP TABLE IF EXISTS `repair_updates`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `repair_updates` (
  `update_id` bigint(20) unsigned NOT NULL AUTO_INCREMENT,
  `ticket_id` bigint(20) unsigned NOT NULL,
  `technician_id` char(9) NOT NULL,
  `status` varchar(40) NOT NULL,
  `diagnosis` text DEFAULT NULL,
  `repair_notes` text DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`update_id`),
  KEY `idx_updates_ticket` (`ticket_id`),
  KEY `idx_updates_technician` (`technician_id`),
  CONSTRAINT `fk_updates_technician` FOREIGN KEY (`technician_id`) REFERENCES `users` (`id_number`),
  CONSTRAINT `fk_updates_ticket` FOREIGN KEY (`ticket_id`) REFERENCES `repair_requests` (`ticket_id`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `repair_updates`
--

LOCK TABLES `repair_updates` WRITE;
/*!40000 ALTER TABLE `repair_updates` DISABLE KEYS */;
INSERT INTO `repair_updates` VALUES (1,1,'2026-1234','Diagnosing','Initial inspection for battery / charging.','Ticket #1 logged by technician Jian Reiner Dabi.','2026-12-04 15:26:20'),(2,2,'2026-1234','In Repair','Initial inspection for overheating / fan.','Ticket #2 logged by technician Jian Reiner Dabi.','2026-12-04 15:26:20'),(3,3,'2026-1234','Waiting for Parts','Initial inspection for display / screen.','Ticket #3 logged by technician Jian Reiner Dabi.','2026-12-04 15:26:20'),(4,4,'2026-1234','Completed','Initial inspection for operating system.','Ticket #4 logged by technician Jian Reiner Dabi.','2026-12-04 15:26:20'),(5,5,'2026-1234','Pending','Initial inspection for hardware upgrade.','Ticket #5 logged by technician Jian Reiner Dabi.','2026-12-04 15:26:20');
/*!40000 ALTER TABLE `repair_updates` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `security_flags`
--

DROP TABLE IF EXISTS `security_flags`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `security_flags` (
  `flag_id` bigint(20) unsigned NOT NULL AUTO_INCREMENT,
  `pattern_type` enum('IP_OVER_THRESHOLD','ACCOUNT_TARGETED','OTP_GUESSING','OFF_HOURS_LOGIN') NOT NULL,
  `target` varchar(255) NOT NULL,
  `details` text NOT NULL,
  `detected_at` datetime NOT NULL DEFAULT current_timestamp(),
  `detected_date` date GENERATED ALWAYS AS (cast(`detected_at` as date)) STORED,
  PRIMARY KEY (`flag_id`),
  UNIQUE KEY `uq_daily_security_flag` (`pattern_type`,`target`,`detected_date`),
  KEY `idx_flags_detected_at` (`detected_at`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `security_flags`
--

LOCK TABLES `security_flags` WRITE;
/*!40000 ALTER TABLE `security_flags` DISABLE KEYS */;
INSERT INTO `security_flags` VALUES (1,'IP_OVER_THRESHOLD','198.51.100.11','12 failed login attempts within 10 minutes.','2026-11-30 23:26:20','2026-11-30'),(2,'ACCOUNT_TARGETED','MariaClara04','7 failed login attempts from 3 distinct IP addresses in 24 hours.','2026-12-01 23:26:20','2026-12-01'),(3,'OTP_GUESSING','Peterhen','6 incorrect OTP entries within 1 hour.','2026-12-02 23:26:20','2026-12-02'),(4,'OFF_HOURS_LOGIN','Zannyzz','Successful login recorded at 02:14 Philippine time.','2026-12-03 23:26:20','2026-12-03'),(5,'IP_OVER_THRESHOLD','198.51.100.12','10 failed login attempts within 10 minutes.','2026-12-03 23:26:20','2026-12-03');
/*!40000 ALTER TABLE `security_flags` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `system_settings`
--

DROP TABLE IF EXISTS `system_settings`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `system_settings` (
  `setting_key` varchar(60) NOT NULL,
  `setting_value` varchar(1000) NOT NULL,
  `updated_by` char(9) DEFAULT NULL,
  `updated_at` timestamp NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`setting_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `system_settings`
--

LOCK TABLES `system_settings` WRITE;
/*!40000 ALTER TABLE `system_settings` DISABLE KEYS */;
INSERT INTO `system_settings` VALUES ('idle_seconds','60','2026-0001','2026-12-01 07:49:24');
/*!40000 ALTER TABLE `system_settings` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `user_auth_answers`
--

DROP TABLE IF EXISTS `user_auth_answers`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `user_auth_answers` (
  `answer_id` bigint(20) unsigned NOT NULL AUTO_INCREMENT,
  `user_id` char(9) NOT NULL,
  `question_id` tinyint(3) unsigned NOT NULL,
  `answer_hash` varchar(255) NOT NULL,
  PRIMARY KEY (`answer_id`),
  UNIQUE KEY `uq_user_question` (`user_id`,`question_id`),
  KEY `idx_auth_answers_user` (`user_id`),
  KEY `fk_answers_question` (`question_id`),
  CONSTRAINT `fk_answers_question` FOREIGN KEY (`question_id`) REFERENCES `auth_questions` (`question_id`),
  CONSTRAINT `fk_answers_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id_number`)
) ENGINE=InnoDB AUTO_INCREMENT=16 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `user_auth_answers`
--

LOCK TABLES `user_auth_answers` WRITE;
/*!40000 ALTER TABLE `user_auth_answers` DISABLE KEYS */;
INSERT INTO `user_auth_answers` VALUES (1,'2026-0001',1,'$argon2id$v=19$m=65536,t=3,p=4$OZ7yehoaDANaiKGepO8S3A$UdTKK5JPphb0mxDVxXLlBk9MQvhfMi69nvf1A+EQTWI'),(2,'2026-0001',6,'$argon2id$v=19$m=65536,t=3,p=4$nccqBJh3FybP56VdW0U14g$jg5QlLEdAveujUbxa8H11arlCm1vxltSL9KFE5INy0Q'),(3,'2026-0001',8,'$argon2id$v=19$m=65536,t=3,p=4$AKDpjjnkEn61ecYneWPa/Q$O2yfSu0CSuv6TnjOc4bOBB0IP7MOGa5idlw1MqFzeUM'),(4,'2026-0002',1,'$argon2id$v=19$m=65536,t=3,p=4$+ybPpREKKaZjQM+kqnnDEA$wVLUDjkMJ4wzdpNEecdaWVVgB8RswW9O2JBhKO6Thqk'),(5,'2026-0002',2,'$argon2id$v=19$m=65536,t=3,p=4$sFopr55kEMWkv8QoWoB/2g$gF39XGmYGQCIZ7D9ln835parpSKSjmvXHyRWoOPmUuU'),(6,'2026-0002',3,'$argon2id$v=19$m=65536,t=3,p=4$In6JG+sJrPStudW6xo4rfQ$iMwaaD7bgFYlskeP3uP8FdcNanQNbZmypUO4dqRqI74'),(7,'2026-0003',2,'$argon2id$v=19$m=65536,t=3,p=4$pDM5YYKyyKd4+4LI/T40wg$6iT9zf+4qvMS8XHehcKP/prUa7g5cYXxWknNNEG3SpA'),(8,'2026-0003',3,'$argon2id$v=19$m=65536,t=3,p=4$7zcgFoEROgEnNKy2M+SeWQ$l8vTPY+7BzqSdEgV5F521FBKpCR2Qhrmb9pFJJxcmPc'),(9,'2026-0003',8,'$argon2id$v=19$m=65536,t=3,p=4$RMRIaIyViaWNOchsIf6MdQ$nnk8uw2N+bHJSBWonevaH63IPiXdoAhU3pKFHXIoOr4'),(10,'2026-1234',1,'$argon2id$v=19$m=65536,t=3,p=4$OU9GUUISLy29zVvfpYUerA$Aqm7QAxE0lKAEULBrXf8ywW8+4xlY9I/Z4znifaLlcM'),(11,'2026-1234',3,'$argon2id$v=19$m=65536,t=3,p=4$PT/l5Elvbiq65rybOfmdDg$yxGOVmRSVu7B5OpvDTxYQeqtYrkdYPLbWvql0s3w5ls'),(12,'2026-1234',7,'$argon2id$v=19$m=65536,t=3,p=4$pnEwTPuAX5UK3UQZKrQ0ew$htunVCIVQw8uWXevG4SQt8gslywW1epIiV9cRpWrCes'),(13,'2026-0004',1,'$argon2id$v=19$m=65536,t=3,p=4$IJRotcDXrlN+pDgAtfOryg$PqgJKGTLQTnNDXFJulGphGPC3Ez267ToYYrmS8g5hZQ'),(14,'2026-0004',2,'$argon2id$v=19$m=65536,t=3,p=4$Ci6prAoN36h11RmVs2lZHA$9/Zik4sQ4i8uPwanvXgDLIGdzUyuZfFSc/zrXa+zu/A'),(15,'2026-0004',3,'$argon2id$v=19$m=65536,t=3,p=4$77m4HFY93wg9qGlh4xmiTw$5eziD4i2mnDexR+bc3LUOpbhLx3oDvbak+l9XFP/4Fw');
/*!40000 ALTER TABLE `user_auth_answers` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `users`
--

DROP TABLE IF EXISTS `users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `users` (
  `id_number` char(9) NOT NULL,
  `first_name` varchar(50) NOT NULL,
  `middle_name` varchar(50) DEFAULT NULL,
  `family_name` varchar(50) NOT NULL,
  `name_extension` varchar(10) DEFAULT NULL,
  `birthdate` date NOT NULL,
  `purok_street` varchar(50) NOT NULL,
  `barangay` varchar(50) NOT NULL,
  `municipality_city` varchar(50) NOT NULL,
  `province` varchar(50) NOT NULL,
  `country` varchar(50) NOT NULL,
  `zip_code` char(4) NOT NULL,
  `email` varchar(100) NOT NULL,
  `username` varchar(50) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `contact_number` char(11) NOT NULL,
  `preferred_contact_method` enum('Email','Contact Number') NOT NULL,
  `role` enum('customer','technician','admin') NOT NULL DEFAULT 'customer',
  `email_verified` tinyint(1) NOT NULL DEFAULT 0,
  `privacy_consent` tinyint(1) NOT NULL DEFAULT 0,
  `privacy_consent_at` datetime DEFAULT NULL,
  `account_status` enum('pending','active','disabled') NOT NULL DEFAULT 'pending',
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `updated_at` timestamp NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`id_number`),
  UNIQUE KEY `email` (`email`),
  UNIQUE KEY `username` (`username`),
  CONSTRAINT `chk_id_number` CHECK (`id_number` regexp '^[0-9]{4}-[0-9]{4}$'),
  CONSTRAINT `chk_zip_code` CHECK (`zip_code` regexp '^[0-9]{4}$'),
  CONSTRAINT `chk_contact_number` CHECK (`contact_number` regexp '^09[0-9]{9}$')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `users`
--

LOCK TABLES `users` WRITE;
/*!40000 ALTER TABLE `users` DISABLE KEYS */;
INSERT INTO `users` VALUES ('2026-0001','John','Pelotea','Nakila',NULL,'2003-03-16','Bay-Ang Purok 2','Bay-Ang','Cabadbaran City','Agusan Del Norte','Philippines','1603','Johnrusselnakila@gmail.com','Johnaks','$argon2id$v=19$m=65536,t=3,p=4$POAqSOirE/32Cn033/Zzyw$BpEN9bPbovmJPQiLkz9iEuFLXZfhLnD0LAtvaR2/u0Y','09945279557','Email','admin',1,1,'2026-11-23 18:38:12','active','2026-11-23 10:38:12','2026-11-25 23:37:11'),('2026-0002','Peter','Abis','Deloso',NULL,'2002-03-16','Cabadbaran City Agusan del Norte','Bay-Ang','Cabadbaran City','Cabadbaran City','Philippines','8605','johnrussel.nakila@csucc.edu.ph','Peterhen','$argon2id$v=19$m=65536,t=3,p=4$Rg9WeVdLFGI7QL8uAKi7mg$gWCzb/Cq1UiIA2m3IkhxJQcAk/4DlgwxZRKbNMfSwhI','09386503501','Email','customer',1,1,'2026-11-25 14:56:36','active','2026-11-25 06:56:36','2026-11-25 07:06:02'),('2026-0003','Zanny','Taketo','Hiroshi',NULL,'2001-03-08','Cabadbaran City Agusan del Norte','Bay-Ang','Cabadbaran City','Cabadbaran City','Philippines','8605','zanlucifer223@gmail.com','Zannyzz','$argon2id$v=19$m=65536,t=3,p=4$t51a7L4DvMcr8Eqra9aEsw$LQg2DKqLUOE2KbmO8pAFVzZix9L6LJC5Ab4bNwe/ovI','09386503501','Email','customer',1,1,'2026-11-25 18:25:28','active','2026-11-25 10:25:28','2026-11-25 10:26:35'),('2026-0004','Maria','Clara','Santos',NULL,'2002-05-14','Purok 3 Rizal St','Ampayon','Butuan City','Agusan Del Norte','Philippines','8600','mariaclara.test@example.com','MariaClara04','$argon2id$v=19$m=65536,t=3,p=4$OhZq2zHwdfIDK+agk9BUuw$PytP2khO+z8WWhS5Soz2oCuIm23RQpKJsizfFU/dj50','09171234567','Email','customer',1,1,'2026-12-04 23:26:20','active','2026-12-04 15:26:20','2026-12-04 15:26:20'),('2026-1234','Jian','Reiner','Dabi',NULL,'2003-03-19','Bay-Ang Purok 2','Bay-Ang','Cabadbaran City','Agusan Del Norte','Philippines','1603','styxniellexhiro@gmail.com','Jianpogi123','$argon2id$v=19$m=65536,t=3,p=4$ALs87E48Vthi2Lkq7qIpsw$u+NMALG2zba1AX9+2RsCioeUgDagMoIxfB5SejVnQlA','09945279557','Email','technician',1,1,'2026-12-01 14:25:04','active','2026-12-01 06:25:04','2026-12-01 06:29:57');
/*!40000 ALTER TABLE `users` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Dumping routines for database 'repairhub_db'
--
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-12-04 23:47:00
