-- ============================================================================
-- Smart QR-Based Live Feedback & Session Evaluation System
-- Database Dump & Schema for MySQL (XAMPP / Linux / Production)
-- ============================================================================

CREATE DATABASE IF NOT EXISTS `feedback_system` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `feedback_system`;

-- 1. Admins Table
DROP TABLE IF EXISTS `audit_logs`;
DROP TABLE IF EXISTS `feedback_answers`;
DROP TABLE IF EXISTS `feedback`;
DROP TABLE IF EXISTS `participants`;
DROP TABLE IF EXISTS `question_options`;
DROP TABLE IF EXISTS `questions`;
DROP TABLE IF EXISTS `sessions`;
DROP TABLE IF EXISTS `settings`;
DROP TABLE IF EXISTS `admins`;

CREATE TABLE `admins` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `username` VARCHAR(80) NOT NULL UNIQUE,
  `email` VARCHAR(120) NOT NULL UNIQUE,
  `password_hash` VARCHAR(255) NOT NULL,
  `full_name` VARCHAR(120) NOT NULL,
  `role` VARCHAR(50) DEFAULT 'Administrator',
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 2. Sessions Table
CREATE TABLE `sessions` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `session_code` VARCHAR(50) NOT NULL UNIQUE,
  `token` VARCHAR(64) NOT NULL UNIQUE,
  `title` VARCHAR(200) NOT NULL,
  `event_name` VARCHAR(200) NOT NULL,
  `faculty_name` VARCHAR(120) NOT NULL,
  `subject` VARCHAR(120) NOT NULL,
  `department` VARCHAR(120) NOT NULL,
  `semester` VARCHAR(50) NOT NULL,
  `venue` VARCHAR(120) NOT NULL,
  `session_date` DATE NOT NULL,
  `start_time` VARCHAR(20) NOT NULL,
  `end_time` VARCHAR(20) NOT NULL,
  `description` TEXT,
  `status` VARCHAR(20) DEFAULT 'Active',
  `qr_image_path` VARCHAR(255),
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX (`token`),
  INDEX (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 3. Questions Table
CREATE TABLE `questions` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `session_id` INT NOT NULL,
  `question_text` TEXT NOT NULL,
  `question_type` VARCHAR(50) NOT NULL,
  `is_required` TINYINT(1) DEFAULT 1,
  `sort_order` INT DEFAULT 1,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (`session_id`) REFERENCES `sessions`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 4. Question Options Table
CREATE TABLE `question_options` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `question_id` INT NOT NULL,
  `option_text` VARCHAR(200) NOT NULL,
  `option_value` VARCHAR(100),
  `sort_order` INT DEFAULT 1,
  FOREIGN KEY (`question_id`) REFERENCES `questions`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 5. Participants Table
CREATE TABLE `participants` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `session_id` INT NOT NULL,
  `full_name` VARCHAR(120) NOT NULL,
  `enrollment_no` VARCHAR(80),
  `email` VARCHAR(120),
  `mobile_no` VARCHAR(30),
  `browser_token` VARCHAR(128),
  `ip_address` VARCHAR(60),
  `submission_time` DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (`session_id`) REFERENCES `sessions`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 6. Feedback Table
CREATE TABLE `feedback` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `session_id` INT NOT NULL,
  `participant_id` INT NOT NULL,
  `overall_score` FLOAT DEFAULT 0.0,
  `performance_label` VARCHAR(50) DEFAULT 'Average',
  `submitted_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (`session_id`) REFERENCES `sessions`(`id`) ON DELETE CASCADE,
  FOREIGN KEY (`participant_id`) REFERENCES `participants`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 7. Feedback Answers Table
CREATE TABLE `feedback_answers` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `feedback_id` INT NOT NULL,
  `question_id` INT NOT NULL,
  `answer_text` TEXT,
  `rating_value` FLOAT,
  `rating_percentage` FLOAT,
  FOREIGN KEY (`feedback_id`) REFERENCES `feedback`(`id`) ON DELETE CASCADE,
  FOREIGN KEY (`question_id`) REFERENCES `questions`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 8. Settings Table
CREATE TABLE `settings` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `setting_key` VARCHAR(100) NOT NULL UNIQUE,
  `setting_value` TEXT,
  `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 9. Audit Logs Table
CREATE TABLE `audit_logs` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `admin_id` INT,
  `action` VARCHAR(100) NOT NULL,
  `details` TEXT,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (`admin_id`) REFERENCES `admins`(`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================================================
-- Initial Seed Data
-- Default Admin Account: admin / admin123 (Password hashed with Werkzeug pbkdf2:sha256)
-- ============================================================================

INSERT INTO `admins` (`id`, `username`, `email`, `password_hash`, `full_name`, `role`) VALUES
(1, 'admin', 'admin@institute.edu', 'scrypt:32768:8:1$yX8kX6FqT740K67c$3bf229532fe177bc954c25f4fa6e0ef5d8ed8d87a25eefedca3c0f49c049079a4bf579bfe4eaadceb096f9bf119e782e4f0ed863a35d796fa3ec836c0a0c2bd1', 'System Administrator', 'Administrator');

INSERT INTO `settings` (`setting_key`, `setting_value`) VALUES
('college_name', 'Government Engineering & Technology Institute'),
('smtp_host', 'smtp.gmail.com'),
('smtp_port', '587'),
('smtp_user', 'feedback@institute.edu');
