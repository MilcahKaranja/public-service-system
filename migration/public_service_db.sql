-- MariaDB dump 10.19  Distrib 10.4.32-MariaDB, for Win64 (AMD64)
--
-- Host: localhost    Database: public_service_db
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
-- Current Database: `public_service_db`
--

/*!40000 DROP DATABASE IF EXISTS `public_service_db`*/;

CREATE DATABASE /*!32312 IF NOT EXISTS*/ `public_service_db` /*!40100 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci */;

USE `public_service_db`;

--
-- Table structure for table `accounts_user`
--

DROP TABLE IF EXISTS `accounts_user`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `accounts_user` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `password` varchar(128) NOT NULL,
  `last_login` datetime(6) DEFAULT NULL,
  `is_superuser` tinyint(1) NOT NULL,
  `email` varchar(254) NOT NULL,
  `full_name` varchar(150) NOT NULL,
  `phone_number` varchar(20) NOT NULL,
  `role` varchar(20) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `is_staff` tinyint(1) NOT NULL,
  `date_joined` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `email` (`email`),
  KEY `accounts_user_role_57e97df0` (`role`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `accounts_user`
--

LOCK TABLES `accounts_user` WRITE;
/*!40000 ALTER TABLE `accounts_user` DISABLE KEYS */;
INSERT INTO `accounts_user` VALUES (1,'pbkdf2_sha256$1000000$XY6Uah0owdsefCHPl2Lrw3$zUqKDviOHqW7TbnOkmRA3kbzH5i3aILMpuarR6fNHyc=','2026-12-08 14:31:31.723000',1,'admin@demo.local','Grace Wanjiru','','ADMINISTRATOR',1,1,'2026-12-08 14:16:05.662000','2026-12-08 14:16:07.049000'),(2,'pbkdf2_sha256$1000000$TXHclMZ800AnMJ5jm1PILy$ZInapOmwjPsQmiL+oKFMfFM6kwPGcayLUa/aXlTfJYQ=',NULL,0,'amina@demo.local','Amina Otieno','+254 700 111 222','CITIZEN',1,0,'2026-12-08 14:16:07.066000','2026-12-08 14:16:09.009000'),(3,'pbkdf2_sha256$1000000$sB55breXBJ8LZHmyiX00ux$WS9+dC13xT/A4v9GQz6KxqSzapF6gCgTvtqKeDty9mg=',NULL,0,'brian@demo.local','Brian Kiptoo','+254 711 333 444','CITIZEN',1,0,'2026-12-08 14:16:09.011000','2026-12-08 14:16:10.366000'),(4,'pbkdf2_sha256$1000000$DGSXAWbwvgsteao9ZSiecK$I43QSa7c98OzhPwF9iLntfNp4Jc3fhXAkOKUraZ/fsE=',NULL,0,'carol@demo.local','Carol Njeri','','CITIZEN',1,0,'2026-12-08 14:16:10.368000','2026-12-08 14:16:11.647000');
/*!40000 ALTER TABLE `accounts_user` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `accounts_user_groups`
--

DROP TABLE IF EXISTS `accounts_user_groups`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `accounts_user_groups` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `user_id` bigint(20) NOT NULL,
  `group_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `accounts_user_groups_user_id_group_id_59c0b32f_uniq` (`user_id`,`group_id`),
  KEY `accounts_user_groups_group_id_bd11a704_fk_auth_group_id` (`group_id`),
  CONSTRAINT `accounts_user_groups_group_id_bd11a704_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`),
  CONSTRAINT `accounts_user_groups_user_id_52b62117_fk_accounts_user_id` FOREIGN KEY (`user_id`) REFERENCES `accounts_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `accounts_user_groups`
--

LOCK TABLES `accounts_user_groups` WRITE;
/*!40000 ALTER TABLE `accounts_user_groups` DISABLE KEYS */;
/*!40000 ALTER TABLE `accounts_user_groups` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `accounts_user_user_permissions`
--

DROP TABLE IF EXISTS `accounts_user_user_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `accounts_user_user_permissions` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `user_id` bigint(20) NOT NULL,
  `permission_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `accounts_user_user_permi_user_id_permission_id_2ab516c2_uniq` (`user_id`,`permission_id`),
  KEY `accounts_user_user_p_permission_id_113bb443_fk_auth_perm` (`permission_id`),
  CONSTRAINT `accounts_user_user_p_permission_id_113bb443_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `accounts_user_user_p_user_id_e4f0a161_fk_accounts_` FOREIGN KEY (`user_id`) REFERENCES `accounts_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `accounts_user_user_permissions`
--

LOCK TABLES `accounts_user_user_permissions` WRITE;
/*!40000 ALTER TABLE `accounts_user_user_permissions` DISABLE KEYS */;
/*!40000 ALTER TABLE `accounts_user_user_permissions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_group`
--

DROP TABLE IF EXISTS `auth_group`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `auth_group` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(150) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_group`
--

LOCK TABLES `auth_group` WRITE;
/*!40000 ALTER TABLE `auth_group` DISABLE KEYS */;
/*!40000 ALTER TABLE `auth_group` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_group_permissions`
--

DROP TABLE IF EXISTS `auth_group_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `auth_group_permissions` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `group_id` int(11) NOT NULL,
  `permission_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` (`group_id`,`permission_id`),
  KEY `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_group_permissions_group_id_b120cbf9_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_group_permissions`
--

LOCK TABLES `auth_group_permissions` WRITE;
/*!40000 ALTER TABLE `auth_group_permissions` DISABLE KEYS */;
/*!40000 ALTER TABLE `auth_group_permissions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_permission`
--

DROP TABLE IF EXISTS `auth_permission`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `auth_permission` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `content_type_id` int(11) NOT NULL,
  `codename` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_permission_content_type_id_codename_01ab375a_uniq` (`content_type_id`,`codename`),
  CONSTRAINT `auth_permission_content_type_id_2f476e4b_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=53 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_permission`
--

LOCK TABLES `auth_permission` WRITE;
/*!40000 ALTER TABLE `auth_permission` DISABLE KEYS */;
INSERT INTO `auth_permission` VALUES (1,'Can add log entry',1,'add_logentry'),(2,'Can change log entry',1,'change_logentry'),(3,'Can delete log entry',1,'delete_logentry'),(4,'Can view log entry',1,'view_logentry'),(5,'Can add permission',2,'add_permission'),(6,'Can change permission',2,'change_permission'),(7,'Can delete permission',2,'delete_permission'),(8,'Can view permission',2,'view_permission'),(9,'Can add group',3,'add_group'),(10,'Can change group',3,'change_group'),(11,'Can delete group',3,'delete_group'),(12,'Can view group',3,'view_group'),(13,'Can add content type',4,'add_contenttype'),(14,'Can change content type',4,'change_contenttype'),(15,'Can delete content type',4,'delete_contenttype'),(16,'Can view content type',4,'view_contenttype'),(17,'Can add session',5,'add_session'),(18,'Can change session',5,'change_session'),(19,'Can delete session',5,'delete_session'),(20,'Can view session',5,'view_session'),(21,'Can add notification',6,'add_notification'),(22,'Can change notification',6,'change_notification'),(23,'Can delete notification',6,'delete_notification'),(24,'Can view notification',6,'view_notification'),(25,'Can add user',7,'add_user'),(26,'Can change user',7,'change_user'),(27,'Can delete user',7,'delete_user'),(28,'Can view user',7,'view_user'),(29,'Can add administrator',8,'add_administrator'),(30,'Can change administrator',8,'change_administrator'),(31,'Can delete administrator',8,'delete_administrator'),(32,'Can view administrator',8,'view_administrator'),(33,'Can add citizen',9,'add_citizen'),(34,'Can change citizen',9,'change_citizen'),(35,'Can delete citizen',9,'delete_citizen'),(36,'Can view citizen',9,'view_citizen'),(37,'Can add department',10,'add_department'),(38,'Can change department',10,'change_department'),(39,'Can delete department',10,'delete_department'),(40,'Can view department',10,'view_department'),(41,'Can add category',11,'add_category'),(42,'Can change category',11,'change_category'),(43,'Can delete category',11,'delete_category'),(44,'Can view category',11,'view_category'),(45,'Can add complaint',12,'add_complaint'),(46,'Can change complaint',12,'change_complaint'),(47,'Can delete complaint',12,'delete_complaint'),(48,'Can view complaint',12,'view_complaint'),(49,'Can add complaint status history',13,'add_complaintstatushistory'),(50,'Can change complaint status history',13,'change_complaintstatushistory'),(51,'Can delete complaint status history',13,'delete_complaintstatushistory'),(52,'Can view complaint status history',13,'view_complaintstatushistory');
/*!40000 ALTER TABLE `auth_permission` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `complaints_category`
--

DROP TABLE IF EXISTS `complaints_category`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `complaints_category` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `name` varchar(80) NOT NULL,
  `code` varchar(30) NOT NULL,
  `description` varchar(255) NOT NULL,
  `icon` varchar(40) NOT NULL,
  `default_department_id` bigint(20) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`),
  UNIQUE KEY `code` (`code`),
  KEY `complaints_category_default_department_i_4dafac68_fk_departmen` (`default_department_id`),
  KEY `complaints_category_created_at_62eb7976` (`created_at`),
  KEY `complaints_category_is_active_2d147688` (`is_active`),
  CONSTRAINT `complaints_category_default_department_i_4dafac68_fk_departmen` FOREIGN KEY (`default_department_id`) REFERENCES `departments_department` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `complaints_category`
--

LOCK TABLES `complaints_category` WRITE;
/*!40000 ALTER TABLE `complaints_category` DISABLE KEYS */;
INSERT INTO `complaints_category` VALUES (1,'2026-12-08 14:16:05.653000','2026-12-08 14:16:05.653000',1,'Roads','roads','Potholes, damaged roads, blocked drainage, broken walkways.','cone-striped',1),(2,'2026-12-08 14:16:05.655000','2026-12-08 14:16:05.655000',1,'Sanitation','sanitation','Uncollected garbage, illegal dumping, dirty public areas.','trash3',2),(3,'2026-12-08 14:16:05.656000','2026-12-08 14:16:05.656000',1,'Water','water','Water supply interruptions, burst pipes, sewer leaks.','droplet-half',3),(4,'2026-12-08 14:16:05.657000','2026-12-08 14:16:05.657000',1,'Electricity','electricity','Broken streetlights, exposed wires, public power faults.','lightbulb',4),(5,'2026-12-08 14:16:05.658000','2026-12-08 14:16:05.658000',1,'Other Public Services','other','Delayed services, public facilities and anything else.','building',5);
/*!40000 ALTER TABLE `complaints_category` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `complaints_complaint`
--

DROP TABLE IF EXISTS `complaints_complaint`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `complaints_complaint` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `reference` varchar(20) NOT NULL,
  `title` varchar(150) NOT NULL,
  `description` longtext NOT NULL,
  `location` varchar(255) NOT NULL,
  `status` varchar(20) NOT NULL,
  `resolution_details` longtext NOT NULL,
  `resolved_at` datetime(6) DEFAULT NULL,
  `category_id` bigint(20) NOT NULL,
  `citizen_id` bigint(20) NOT NULL,
  `department_id` bigint(20) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `reference` (`reference`),
  KEY `complaints_complaint_category_id_9eb66f7d_fk_complaint` (`category_id`),
  KEY `complaints_complaint_citizen_id_7f99aca3_fk_accounts_user_id` (`citizen_id`),
  KEY `complaints_complaint_department_id_8d225aac_fk_departmen` (`department_id`),
  KEY `complaints_complaint_created_at_8aeca5bc` (`created_at`),
  KEY `complaints_complaint_status_ca5f4577` (`status`),
  CONSTRAINT `complaints_complaint_category_id_9eb66f7d_fk_complaint` FOREIGN KEY (`category_id`) REFERENCES `complaints_category` (`id`),
  CONSTRAINT `complaints_complaint_citizen_id_7f99aca3_fk_accounts_user_id` FOREIGN KEY (`citizen_id`) REFERENCES `accounts_user` (`id`),
  CONSTRAINT `complaints_complaint_department_id_8d225aac_fk_departmen` FOREIGN KEY (`department_id`) REFERENCES `departments_department` (`id`),
  CONSTRAINT `complaint_status_valid` CHECK (`status` in ('PENDING','IN_PROGRESS','RESOLVED')),
  CONSTRAINT `complaint_resolved_requires_details` CHECK (`status` <> 'RESOLVED' or `resolution_details` <> '')
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `complaints_complaint`
--

LOCK TABLES `complaints_complaint` WRITE;
/*!40000 ALTER TABLE `complaints_complaint` DISABLE KEYS */;
INSERT INTO `complaints_complaint` VALUES (1,'2026-09-24 11:16:11.648000','2026-12-08 14:16:11.683000','PSR-2026-00001','Garbage not collected for two weeks','The garbage bins at Block C have not been emptied for two weeks. The waste is overflowing onto the road and attracting stray dogs.','Kilimani Estate, Block C','RESOLVED','Garbage collected and bins replaced. Collection schedule restored to twice weekly.','2026-11-23 11:16:11.648000',2,2,2),(2,'2026-10-29 11:16:11.648000','2026-12-08 14:16:11.693000','PSR-2026-00002','Broken streetlight near the bus stop','The streetlight next to the bus stop has been off for over a month, making the area unsafe for pedestrians at night.','Ngong Road, opposite Prestige Plaza','IN_PROGRESS','',NULL,4,2,4),(3,'2026-12-05 11:16:11.648000','2026-12-08 14:16:11.698000','PSR-2026-00003','No water supply for three days','Our area has had no water supply since Monday. No notice was given and residents are buying water from vendors.','Umoja II, Phase 3','PENDING','',NULL,3,2,NULL),(4,'2026-08-10 11:16:11.648000','2026-12-08 14:16:11.708000','PSR-2026-00004','Large pothole causing accidents','A large pothole on the service lane has caused two motorbike accidents this week. It fills with water when it rains.','Thika Road service lane, near Roysambu','RESOLVED','Pothole filled and the road section resurfaced by the maintenance crew.','2026-11-14 11:16:11.648000',1,3,1),(5,'2026-11-18 11:16:11.648000','2026-12-08 14:16:11.716000','PSR-2026-00005','Blocked drainage flooding the road','The drainage channel is blocked with soil and plastic, causing the road to flood every time it rains.','Kasarani, Mwiki Road junction','IN_PROGRESS','',NULL,1,3,1),(6,'2026-11-30 11:16:11.648000','2026-12-08 14:16:11.720000','PSR-2026-00006','Public toilet at the market closed','The public toilet at Gate 2 has been locked for weeks without explanation. Traders and customers have nowhere to go.','Gikomba Market, Gate 2','PENDING','',NULL,5,3,NULL),(7,'2026-10-14 11:16:11.648000','2026-12-08 14:16:11.734000','PSR-2026-00007','Burst pipe wasting water','A main water pipe has burst and water has been flowing onto the road for two days. The road surface is getting damaged.','Langata Road, near Carnivore junction','RESOLVED','Burst pipe replaced and water supply restored. Road surface cleaned.','2026-11-27 11:16:11.648000',3,4,3),(8,'2026-12-07 11:16:11.648000','2026-12-08 14:16:11.738000','PSR-2026-00008','Illegal dumping site behind school','People are dumping waste on the empty plot behind the school. The smell is affecting pupils and there is a fire risk.','Kibera, Olympic Primary School','PENDING','',NULL,2,4,NULL),(9,'2026-11-26 11:16:11.648000','2026-12-08 14:16:11.748000','PSR-2026-00009','Exposed electrical wires on pole','There are exposed electrical wires hanging low from a pole near the shops. Children play in the area and it is dangerous.','Westlands, Mpaka Road','IN_PROGRESS','',NULL,4,4,4);
/*!40000 ALTER TABLE `complaints_complaint` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `complaints_complaintstatushistory`
--

DROP TABLE IF EXISTS `complaints_complaintstatushistory`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `complaints_complaintstatushistory` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `event` varchar(20) NOT NULL,
  `previous_status` varchar(20) NOT NULL,
  `new_status` varchar(20) NOT NULL,
  `remarks` longtext NOT NULL,
  `timestamp` datetime(6) NOT NULL,
  `complaint_id` bigint(20) NOT NULL,
  `updated_by_id` bigint(20) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `complaints_complaint_complaint_id_bfcc0138_fk_complaint` (`complaint_id`),
  KEY `complaints_complaint_updated_by_id_edb1f65f_fk_accounts_` (`updated_by_id`),
  KEY `complaints_complaintstatushistory_timestamp_446d2c8c` (`timestamp`),
  CONSTRAINT `complaints_complaint_complaint_id_bfcc0138_fk_complaint` FOREIGN KEY (`complaint_id`) REFERENCES `complaints_complaint` (`id`),
  CONSTRAINT `complaints_complaint_updated_by_id_edb1f65f_fk_accounts_` FOREIGN KEY (`updated_by_id`) REFERENCES `accounts_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=25 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `complaints_complaintstatushistory`
--

LOCK TABLES `complaints_complaintstatushistory` WRITE;
/*!40000 ALTER TABLE `complaints_complaintstatushistory` DISABLE KEYS */;
INSERT INTO `complaints_complaintstatushistory` VALUES (1,'SUBMITTED','','PENDING','Complaint submitted by citizen.','2026-09-24 11:16:11.648000',1,2),(2,'ASSIGNMENT','PENDING','PENDING','Assigned to Sanitation Department. Routed to the responsible department.','2026-10-09 11:16:11.648000',1,1),(3,'STATUS_CHANGE','PENDING','IN_PROGRESS','Inspection team dispatched to the site.','2026-10-24 11:16:11.648000',1,1),(4,'STATUS_CHANGE','IN_PROGRESS','RESOLVED','Work completed and verified.','2026-11-08 11:16:11.648000',1,1),(5,'SUBMITTED','','PENDING','Complaint submitted by citizen.','2026-10-29 11:16:11.648000',2,2),(6,'ASSIGNMENT','PENDING','PENDING','Assigned to Electricity and Public Lighting. Routed to the responsible department.','2026-11-08 11:16:11.648000',2,1),(7,'STATUS_CHANGE','PENDING','IN_PROGRESS','Inspection team dispatched to the site.','2026-11-18 11:16:11.648000',2,1),(8,'SUBMITTED','','PENDING','Complaint submitted by citizen.','2026-12-05 11:16:11.648000',3,2),(9,'SUBMITTED','','PENDING','Complaint submitted by citizen.','2026-08-10 11:16:11.648000',4,3),(10,'ASSIGNMENT','PENDING','PENDING','Assigned to Roads and Infrastructure. Routed to the responsible department.','2026-09-03 11:16:11.648000',4,1),(11,'STATUS_CHANGE','PENDING','IN_PROGRESS','Inspection team dispatched to the site.','2026-09-27 11:16:11.648000',4,1),(12,'STATUS_CHANGE','IN_PROGRESS','RESOLVED','Work completed and verified.','2026-10-21 11:16:11.648000',4,1),(13,'SUBMITTED','','PENDING','Complaint submitted by citizen.','2026-11-18 11:16:11.648000',5,3),(14,'ASSIGNMENT','PENDING','PENDING','Assigned to Roads and Infrastructure. Routed to the responsible department.','2026-11-23 11:16:11.648000',5,1),(15,'STATUS_CHANGE','PENDING','IN_PROGRESS','Inspection team dispatched to the site.','2026-11-28 11:16:11.648000',5,1),(16,'SUBMITTED','','PENDING','Complaint submitted by citizen.','2026-11-30 11:16:11.648000',6,3),(17,'SUBMITTED','','PENDING','Complaint submitted by citizen.','2026-10-14 11:16:11.648000',7,4),(18,'ASSIGNMENT','PENDING','PENDING','Assigned to Water Services. Routed to the responsible department.','2026-10-25 11:16:11.648000',7,1),(19,'STATUS_CHANGE','PENDING','IN_PROGRESS','Inspection team dispatched to the site.','2026-11-05 11:16:11.648000',7,1),(20,'STATUS_CHANGE','IN_PROGRESS','RESOLVED','Work completed and verified.','2026-11-16 11:16:11.648000',7,1),(21,'SUBMITTED','','PENDING','Complaint submitted by citizen.','2026-12-07 11:16:11.648000',8,4),(22,'SUBMITTED','','PENDING','Complaint submitted by citizen.','2026-11-26 11:16:11.648000',9,4),(23,'ASSIGNMENT','PENDING','PENDING','Assigned to Electricity and Public Lighting. Routed to the responsible department.','2026-11-29 11:16:11.648000',9,1),(24,'STATUS_CHANGE','PENDING','IN_PROGRESS','Inspection team dispatched to the site.','2026-12-02 11:16:11.648000',9,1);
/*!40000 ALTER TABLE `complaints_complaintstatushistory` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `core_notification`
--

DROP TABLE IF EXISTS `core_notification`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `core_notification` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `message` varchar(255) NOT NULL,
  `is_read` tinyint(1) NOT NULL,
  `complaint_id` bigint(20) DEFAULT NULL,
  `recipient_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `core_notification_complaint_id_7d780829_fk_complaint` (`complaint_id`),
  KEY `core_notification_recipient_id_24a3d95c_fk_accounts_user_id` (`recipient_id`),
  KEY `core_notification_created_at_1aa134a3` (`created_at`),
  KEY `core_notification_is_read_b72834ba` (`is_read`),
  CONSTRAINT `core_notification_complaint_id_7d780829_fk_complaint` FOREIGN KEY (`complaint_id`) REFERENCES `complaints_complaint` (`id`),
  CONSTRAINT `core_notification_recipient_id_24a3d95c_fk_accounts_user_id` FOREIGN KEY (`recipient_id`) REFERENCES `accounts_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `core_notification`
--

LOCK TABLES `core_notification` WRITE;
/*!40000 ALTER TABLE `core_notification` DISABLE KEYS */;
/*!40000 ALTER TABLE `core_notification` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `departments_department`
--

DROP TABLE IF EXISTS `departments_department`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `departments_department` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `name` varchar(120) NOT NULL,
  `description` longtext NOT NULL,
  `contact_email` varchar(254) NOT NULL,
  `contact_phone` varchar(30) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`),
  KEY `departments_department_created_at_11fda6e3` (`created_at`),
  KEY `departments_department_is_active_0134115b` (`is_active`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `departments_department`
--

LOCK TABLES `departments_department` WRITE;
/*!40000 ALTER TABLE `departments_department` DISABLE KEYS */;
INSERT INTO `departments_department` VALUES (1,'2026-12-08 14:16:05.645000','2026-12-08 14:16:05.645000',1,'Roads and Infrastructure','Maintains roads, bridges, drainage and pedestrian walkways.','roads@county.local',''),(2,'2026-12-08 14:16:05.648000','2026-12-08 14:16:05.648000',1,'Sanitation Department','Garbage collection, street cleaning and waste management.','sanitation@county.local',''),(3,'2026-12-08 14:16:05.649000','2026-12-08 14:16:05.650000',1,'Water Services','Water supply, pipe repairs and sewer services.','water@county.local',''),(4,'2026-12-08 14:16:05.651000','2026-12-08 14:16:05.651000',1,'Electricity and Public Lighting','Streetlights, public electrical installations and outages.','lighting@county.local',''),(5,'2026-12-08 14:16:05.652000','2026-12-08 14:16:05.652000',1,'General Public Services','Markets, parks, public facilities and other services.','services@county.local','');
/*!40000 ALTER TABLE `departments_department` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_admin_log`
--

DROP TABLE IF EXISTS `django_admin_log`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `django_admin_log` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `action_time` datetime(6) NOT NULL,
  `object_id` longtext DEFAULT NULL,
  `object_repr` varchar(200) NOT NULL,
  `action_flag` smallint(5) unsigned NOT NULL CHECK (`action_flag` >= 0),
  `change_message` longtext NOT NULL,
  `content_type_id` int(11) DEFAULT NULL,
  `user_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `django_admin_log_content_type_id_c4bce8eb_fk_django_co` (`content_type_id`),
  KEY `django_admin_log_user_id_c564eba6_fk_accounts_user_id` (`user_id`),
  CONSTRAINT `django_admin_log_content_type_id_c4bce8eb_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`),
  CONSTRAINT `django_admin_log_user_id_c564eba6_fk_accounts_user_id` FOREIGN KEY (`user_id`) REFERENCES `accounts_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_admin_log`
--

LOCK TABLES `django_admin_log` WRITE;
/*!40000 ALTER TABLE `django_admin_log` DISABLE KEYS */;
/*!40000 ALTER TABLE `django_admin_log` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_content_type`
--

DROP TABLE IF EXISTS `django_content_type`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `django_content_type` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `app_label` varchar(100) NOT NULL,
  `model` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `django_content_type_app_label_model_76bd3d3b_uniq` (`app_label`,`model`)
) ENGINE=InnoDB AUTO_INCREMENT=14 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_content_type`
--

LOCK TABLES `django_content_type` WRITE;
/*!40000 ALTER TABLE `django_content_type` DISABLE KEYS */;
INSERT INTO `django_content_type` VALUES (8,'accounts','administrator'),(9,'accounts','citizen'),(7,'accounts','user'),(1,'admin','logentry'),(3,'auth','group'),(2,'auth','permission'),(11,'complaints','category'),(12,'complaints','complaint'),(13,'complaints','complaintstatushistory'),(4,'contenttypes','contenttype'),(6,'core','notification'),(10,'departments','department'),(5,'sessions','session');
/*!40000 ALTER TABLE `django_content_type` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_migrations`
--

DROP TABLE IF EXISTS `django_migrations`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `django_migrations` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `app` varchar(255) NOT NULL,
  `name` varchar(255) NOT NULL,
  `applied` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=23 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_migrations`
--

LOCK TABLES `django_migrations` WRITE;
/*!40000 ALTER TABLE `django_migrations` DISABLE KEYS */;
INSERT INTO `django_migrations` VALUES (1,'contenttypes','0001_initial','2026-12-08 15:12:27.227751'),(2,'contenttypes','0002_remove_content_type_name','2026-12-08 15:12:27.298764'),(3,'auth','0001_initial','2026-12-08 15:12:27.574854'),(4,'auth','0002_alter_permission_name_max_length','2026-12-08 15:12:27.634184'),(5,'auth','0003_alter_user_email_max_length','2026-12-08 15:12:27.642849'),(6,'auth','0004_alter_user_username_opts','2026-12-08 15:12:27.650893'),(7,'auth','0005_alter_user_last_login_null','2026-12-08 15:12:27.658902'),(8,'auth','0006_require_contenttypes_0002','2026-12-08 15:12:27.661437'),(9,'auth','0007_alter_validators_add_error_messages','2026-12-08 15:12:27.668950'),(10,'auth','0008_alter_user_username_max_length','2026-12-08 15:12:27.676498'),(11,'auth','0009_alter_user_last_name_max_length','2026-12-08 15:12:27.683009'),(12,'auth','0010_alter_group_name_max_length','2026-12-08 15:12:27.697671'),(13,'auth','0011_update_proxy_permissions','2026-12-08 15:12:27.708419'),(14,'auth','0012_alter_user_first_name_max_length','2026-12-08 15:12:27.714712'),(15,'accounts','0001_initial','2026-12-08 15:12:28.051630'),(16,'admin','0001_initial','2026-12-08 15:12:28.188461'),(17,'admin','0002_logentry_remove_auto_add','2026-12-08 15:12:28.203571'),(18,'admin','0003_logentry_add_action_flag_choices','2026-12-08 15:12:28.218357'),(19,'departments','0001_initial','2026-12-08 15:12:28.277938'),(20,'complaints','0001_initial','2026-12-08 15:12:28.959027'),(21,'core','0001_initial','2026-12-08 15:12:29.110217'),(22,'sessions','0001_initial','2026-12-08 15:12:29.135624');
/*!40000 ALTER TABLE `django_migrations` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_session`
--

DROP TABLE IF EXISTS `django_session`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `django_session` (
  `session_key` varchar(40) NOT NULL,
  `session_data` longtext NOT NULL,
  `expire_date` datetime(6) NOT NULL,
  PRIMARY KEY (`session_key`),
  KEY `django_session_expire_date_a5c62663` (`expire_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_session`
--

LOCK TABLES `django_session` WRITE;
/*!40000 ALTER TABLE `django_session` DISABLE KEYS */;
/*!40000 ALTER TABLE `django_session` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Dumping routines for database 'public_service_db'
--
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-12-08 18:16:36
