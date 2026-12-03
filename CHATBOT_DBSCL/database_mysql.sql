-- ============================================================================
-- CƠ SỞ DỮ LIỆU MYSQL QUẢN LÝ ĐĂNG NHẬP CHATBOT DU LỊCH ĐBSCL
-- Cập nhật tự động lúc: 2026-12-02 02:48:35
-- ============================================================================

CREATE DATABASE IF NOT EXISTS `chatbot_dbscl` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `chatbot_dbscl`;

-- Tạo tài khoản dịch vụ chuyên dụng cho ứng dụng (Least Privilege, không dùng root)
CREATE USER IF NOT EXISTS 'chatbot_user'@'localhost' IDENTIFIED BY 'MekongAI@2026';
GRANT SELECT, INSERT, UPDATE, DELETE ON `chatbot_dbscl`.* TO 'chatbot_user'@'localhost';
FLUSH PRIVILEGES;

CREATE TABLE IF NOT EXISTS `users` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `email` VARCHAR(255) NOT NULL UNIQUE COMMENT 'Địa chỉ Gmail đăng nhập',
    `password_hash` VARCHAR(255) NOT NULL COMMENT 'Mật khẩu băm PBKDF2-HMAC-SHA256',
    `salt` VARCHAR(64) NOT NULL COMMENT 'Chuỗi Salt ngẫu nhiên',
    `full_name` VARCHAR(255) NOT NULL COMMENT 'Họ và tên hiển thị',
    `role` VARCHAR(32) NOT NULL DEFAULT 'user' COMMENT 'Vai trò: user / admin',
    `auth_provider` VARCHAR(32) NOT NULL DEFAULT 'local' COMMENT 'Phương thức: local / google',
    `is_active` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '1: Hoạt động, 0: Khóa',
    `created_at` DATETIME NOT NULL COMMENT 'Thời điểm tạo tài khoản',
    `last_login` DATETIME NULL COMMENT 'Lần đăng nhập gần nhất',
    INDEX `idx_users_email` (`email`),
    INDEX `idx_users_provider` (`auth_provider`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `login_logs` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `email` VARCHAR(255) NOT NULL COMMENT 'Email thực hiện đăng nhập',
    `status` VARCHAR(255) NOT NULL COMMENT 'Kết quả đăng nhập',
    `ip_address` VARCHAR(64) DEFAULT '127.0.0.1' COMMENT 'Địa chỉ IP',
    `created_at` DATETIME NOT NULL COMMENT 'Thời gian ghi nhận',
    INDEX `idx_login_logs_email` (`email`),
    INDEX `idx_login_logs_created_at` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Dữ liệu bảng `users`
INSERT INTO `chatbot_dbscl`.`users` (`id`, `email`, `password_hash`, `salt`, `full_name`, `role`, `auth_provider`, `is_active`, `created_at`, `last_login`) VALUES (1, 'admin@gmail.com', 'b34ac3f667505b0d02f476f203d740796f0bf0f32f2fe6fd139863479e9f16a2', 'cb5e0518d23340acf0de4b5a38601b7c', 'Quản Trị Viên Hệ Thống', 'admin', 'local', 1, '2026-10-22 09:40:00', '2026-12-02 02:48:33') ON DUPLICATE KEY UPDATE `password_hash` = VALUES(`password_hash`), `last_login` = VALUES(`last_login`), `full_name` = VALUES(`full_name`), `is_active` = VALUES(`is_active`);
INSERT INTO `chatbot_dbscl`.`users` (`id`, `email`, `password_hash`, `salt`, `full_name`, `role`, `auth_provider`, `is_active`, `created_at`, `last_login`) VALUES (2, 'nguoidung@gmail.com', 'd035d4f5deb5e8403e76745d707eb09d50e872b00b05f7ba4a7bcdd29ed012b1', 'e9da247dc1bc6eb94d248b5592db22b6', 'Người Dùng Thử Nghiệm', 'user', 'local', 1, '2026-10-22 09:45:00', '2026-12-02 02:03:26') ON DUPLICATE KEY UPDATE `password_hash` = VALUES(`password_hash`), `last_login` = VALUES(`last_login`), `full_name` = VALUES(`full_name`), `is_active` = VALUES(`is_active`);
INSERT INTO `chatbot_dbscl`.`users` (`id`, `email`, `password_hash`, `salt`, `full_name`, `role`, `auth_provider`, `is_active`, `created_at`, `last_login`) VALUES (3, 'nhannguyen101205@gmail.com', 'bff71038c4c236fd7d0688c310e513f1c59c5a73fe5e10c75d4493d1a8c65f1e', 'ac6f7dd1e40a8ae1592dd486da02f065', 'nhân', 'user', 'google', 1, '2026-10-22 10:01:59', '2026-11-12 08:58:47') ON DUPLICATE KEY UPDATE `password_hash` = VALUES(`password_hash`), `last_login` = VALUES(`last_login`), `full_name` = VALUES(`full_name`), `is_active` = VALUES(`is_active`);
INSERT INTO `chatbot_dbscl`.`users` (`id`, `email`, `password_hash`, `salt`, `full_name`, `role`, `auth_provider`, `is_active`, `created_at`, `last_login`) VALUES (4, 'buithanhhang1506@gmail.com', '2b3e6def2edaffbc0758c40eb1aff5f5502cf274a03563049fb677616df9bf2f', '0912dacfb46b67cd7d8d4d8954116753', 'Hang', 'user', 'google', 1, '2026-10-22 10:18:03', '2026-11-17 14:24:47') ON DUPLICATE KEY UPDATE `password_hash` = VALUES(`password_hash`), `last_login` = VALUES(`last_login`), `full_name` = VALUES(`full_name`), `is_active` = VALUES(`is_active`);
INSERT INTO `chatbot_dbscl`.`users` (`id`, `email`, `password_hash`, `salt`, `full_name`, `role`, `auth_provider`, `is_active`, `created_at`, `last_login`) VALUES (5, 'nguyenthivui219788@gmail.com', 'f65aff7f3ced59c19f30bf5a5aa0b385a88bf4ffb3b5b51eb40bc82e588479a7', '8c58b8f61945edbda0ec0b69f3bdb02c', 'thanh tam', 'user', 'local', 1, '2026-10-29 08:34:24', '2026-11-17 14:53:58') ON DUPLICATE KEY UPDATE `password_hash` = VALUES(`password_hash`), `last_login` = VALUES(`last_login`), `full_name` = VALUES(`full_name`), `is_active` = VALUES(`is_active`);
INSERT INTO `chatbot_dbscl`.`users` (`id`, `email`, `password_hash`, `salt`, `full_name`, `role`, `auth_provider`, `is_active`, `created_at`, `last_login`) VALUES (14, 'demo_test_2026@gmail.com', '75716408379d4af2c11693bcdc52d211bc9fd379b1447e21ba8a431d5243c78e', '15507bfe1a362381c4268a4e525b03ad', 'Demo Test', 'user', 'local', 1, '2026-11-30 22:24:45', '2026-11-30 22:44:50') ON DUPLICATE KEY UPDATE `password_hash` = VALUES(`password_hash`), `last_login` = VALUES(`last_login`), `full_name` = VALUES(`full_name`), `is_active` = VALUES(`is_active`);
INSERT INTO `chatbot_dbscl`.`users` (`id`, `email`, `password_hash`, `salt`, `full_name`, `role`, `auth_provider`, `is_active`, `created_at`, `last_login`) VALUES (17, 'duyem.82470@gmail.com', 'c7787ed095644e809c8cfc84d73f51b30a4fcb839fbd51715dbaf74697c62149', '78d97a9a6ee6a038b66d80b3023cb92a', 'lkduyem', 'user', 'local', 1, '2026-12-02 02:14:44', '2026-12-02 02:14:51') ON DUPLICATE KEY UPDATE `password_hash` = VALUES(`password_hash`), `last_login` = VALUES(`last_login`), `full_name` = VALUES(`full_name`), `is_active` = VALUES(`is_active`);

-- Dữ liệu bảng `login_logs`
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (1, 'admin@gmail.com', 'Thành công', '127.0.0.1', '2026-10-22 09:47:05');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (2, 'nguoidung@gmail.com', 'Thành công', '127.0.0.1', '2026-10-22 09:47:45');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (3, 'nhannguyen101205@gmail.com', 'Thất bại: Chưa có tài khoản', '127.0.0.1', '2026-10-22 09:55:46');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (4, 'nhannguyen101205@gmail.com', 'Thành công (Google)', '127.0.0.1', '2026-10-22 10:01:59');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (5, 'nhannguyen101205@gmail.com', 'Thành công (Google)', '127.0.0.1', '2026-10-22 10:05:37');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (6, 'nhannguyen101205@gmail.com', 'Thành công (Google)', '127.0.0.1', '2026-10-22 10:11:44');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (7, 'buithanhhang1506@gmail.com', 'Thành công (Google)', '127.0.0.1', '2026-10-22 10:18:03');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (8, 'nhannguyen101205@gmial.com', 'Thất bại: Chưa có tài khoản', '127.0.0.1', '2026-10-27 11:38:50');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (9, 'nhannguyen101205@gmail.com', 'Thành công (Google)', '127.0.0.1', '2026-10-27 11:39:15');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (10, 'nhannguyen101205@gmail.com', 'Thành công (Google - MySQL)', '127.0.0.1', '2026-10-27 12:05:28');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (11, 'nhannguyen101205@gmail.com', 'Thành công (Google - MySQL)', '127.0.0.1', '2026-10-27 12:10:11');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (12, 'nguyenthivui219788@gmail.com', 'Thất bại: Chưa có tài khoản', '127.0.0.1', '2026-10-29 08:34:04');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (13, 'nguyenthivui219788@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-10-29 08:34:33');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (14, 'nguyenthivui219788@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-10-29 10:11:02');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (15, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-11-12 08:58:39');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (16, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-11-12 08:58:46');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (17, 'nguoidung@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-11-12 08:58:46');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (18, 'nguyenthivui219788@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-11-12 08:58:47');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (19, 'nhannguyen101205@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-11-12 08:58:47');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (20, 'admin@gmail.com', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-12 08:58:48');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (21, 'testuser999@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-11-12 08:59:05');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (22, 'admin@gmail.com', 'Đổi mật khẩu thành công (Đã xác minh OTP)', '127.0.0.1', '2026-11-17 13:56:50');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (23, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-11-17 14:24:47');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (24, 'nguoidung@gmail.com', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 14:53:56');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (25, 'nguoidung@gmail.com', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 14:53:56');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (26, 'nguoidung@gmail.com', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 14:53:57');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (27, 'nguoidung@gmail.com', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 14:53:57');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (28, 'nguoidung@gmail.com', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 14:53:58');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (29, 'nguoidung@gmail.com', 'Thất bại: Bị chặn do Brute-force', '127.0.0.1', '2026-11-17 14:53:58');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (30, 'nguoidung@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-11-17 14:53:58');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (31, 'audit_bot_2026@chatbot.dbscl.vn', 'Thành công (MySQL)', '127.0.0.1', '2026-11-17 22:22:18');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (32, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:22:19');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (33, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:22:19');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (34, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:22:20');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (35, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:22:20');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (36, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:22:21');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (37, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Bị chặn do Brute-force', '127.0.0.1', '2026-11-17 22:22:21');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (38, 'audit_bot_2026@chatbot.dbscl.vn', 'Đổi mật khẩu thành công (Đã xác minh OTP)', '127.0.0.1', '2026-11-17 22:22:22');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (39, 'audit_bot_2026@chatbot.dbscl.vn', 'Thành công (MySQL)', '127.0.0.1', '2026-11-17 22:22:22');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (40, 'audit_bot_2026@chatbot.dbscl.vn', 'Thành công (MySQL)', '127.0.0.1', '2026-11-17 22:24:40');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (41, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:24:41');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (42, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:24:41');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (43, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:24:42');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (44, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:24:42');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (45, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:24:43');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (46, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Bị chặn do Brute-force', '127.0.0.1', '2026-11-17 22:24:43');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (47, 'audit_bot_2026@chatbot.dbscl.vn', 'Đổi mật khẩu thành công (Đã xác minh OTP)', '127.0.0.1', '2026-11-17 22:24:44');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (48, 'audit_bot_2026@chatbot.dbscl.vn', 'Thành công (MySQL)', '127.0.0.1', '2026-11-17 22:24:44');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (49, 'audit_bot_2026@chatbot.dbscl.vn', 'Thành công (MySQL)', '127.0.0.1', '2026-11-17 22:25:07');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (50, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:25:07');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (51, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:25:08');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (52, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:25:08');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (53, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:25:09');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (54, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:25:09');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (55, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Bị chặn do Brute-force', '127.0.0.1', '2026-11-17 22:25:10');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (56, 'audit_bot_2026@chatbot.dbscl.vn', 'Đổi mật khẩu thành công (Đã xác minh OTP)', '127.0.0.1', '2026-11-17 22:25:10');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (57, 'audit_bot_2026@chatbot.dbscl.vn', 'Thành công (MySQL)', '127.0.0.1', '2026-11-17 22:25:11');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (58, 'audit_bot_2026@chatbot.dbscl.vn', 'Thành công (MySQL)', '127.0.0.1', '2026-11-17 22:25:38');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (59, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:25:39');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (60, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:25:39');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (61, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:25:40');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (62, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:25:40');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (63, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:25:41');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (64, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Bị chặn do Brute-force', '127.0.0.1', '2026-11-17 22:25:41');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (65, 'audit_bot_2026@chatbot.dbscl.vn', 'Đổi mật khẩu thành công (Đã xác minh OTP)', '127.0.0.1', '2026-11-17 22:25:42');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (66, 'audit_bot_2026@chatbot.dbscl.vn', 'Thành công (MySQL)', '127.0.0.1', '2026-11-17 22:25:42');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (67, 'audit_bot_2026@chatbot.dbscl.vn', 'Thành công (MySQL)', '127.0.0.1', '2026-11-17 22:26:11');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (68, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:26:11');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (69, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:26:12');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (70, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:26:12');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (71, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:26:13');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (72, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:26:13');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (73, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Bị chặn do Brute-force', '127.0.0.1', '2026-11-17 22:26:14');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (74, 'audit_bot_2026@chatbot.dbscl.vn', 'Đổi mật khẩu thành công (Đã xác minh OTP)', '127.0.0.1', '2026-11-17 22:26:15');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (75, 'audit_bot_2026@chatbot.dbscl.vn', 'Thành công (MySQL)', '127.0.0.1', '2026-11-17 22:26:15');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (76, 'audit_bot_2026@chatbot.dbscl.vn', 'Thành công (MySQL)', '127.0.0.1', '2026-11-17 22:26:44');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (77, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:26:45');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (78, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:26:45');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (79, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:26:46');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (80, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:26:46');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (81, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-11-17 22:26:47');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (82, 'audit_bot_2026@chatbot.dbscl.vn', 'Thất bại: Bị chặn do Brute-force', '127.0.0.1', '2026-11-17 22:26:47');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (83, 'audit_bot_2026@chatbot.dbscl.vn', 'Đổi mật khẩu thành công (Đã xác minh OTP)', '127.0.0.1', '2026-11-17 22:26:48');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (84, 'audit_bot_2026@chatbot.dbscl.vn', 'Thành công (MySQL)', '127.0.0.1', '2026-11-17 22:26:49');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (85, 'demo_test_2026@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-11-30 22:25:29');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (86, 'demo_test_2026@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-11-30 22:36:19');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (87, 'demo_test_2026@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-11-30 22:44:50');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (88, 'admin@gmail.com', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-12-01 00:15:03');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (89, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 00:15:46');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (90, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 00:30:33');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (91, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 00:38:50');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (92, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 00:45:43');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (93, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 00:49:59');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (94, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 00:53:15');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (95, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 00:56:56');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (96, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 00:59:37');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (97, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 17:09:59');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (98, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 17:19:47');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (99, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 17:23:58');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (100, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 17:25:05');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (101, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 17:28:06');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (102, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 17:32:50');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (103, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 17:44:01');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (104, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 17:46:33');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (105, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 17:51:12');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (106, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 18:02:30');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (107, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 18:10:43');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (108, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 18:26:03');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (109, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 18:37:50');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (110, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 18:46:15');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (111, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 18:51:03');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (112, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 18:54:03');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (113, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 20:15:15');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (114, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 20:31:31');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (115, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 20:37:14');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (116, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 20:45:51');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (117, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 20:50:03');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (118, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 20:58:32');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (119, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 21:02:08');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (120, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 21:09:09');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (121, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 21:21:43');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (122, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 21:38:22');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (123, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 22:54:40');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (124, 'duyem.82470@gmail.com', 'Thất bại: Chưa có tài khoản', '127.0.0.1', '2026-12-01 23:24:45');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (125, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 23:31:32');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (126, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 23:36:31');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (127, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 23:52:18');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (128, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-01 23:58:54');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (129, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 00:08:55');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (130, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 00:22:03');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (131, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 00:36:54');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (132, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 00:54:50');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (133, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 00:59:42');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (134, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 01:09:59');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (135, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 01:19:17');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (136, 'admin@gmail.com', 'Đăng xuất', '127.0.0.1', '2026-12-02 01:27:17');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (137, 'admin@gmail.com', 'Thất bại: Sai mật khẩu', '127.0.0.1', '2026-12-02 01:28:19');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (138, 'nonexistent_audit@example.com', 'Thất bại: Chưa có tài khoản', '127.0.0.1', '2026-12-02 01:28:57');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (139, 'nguoidung@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 01:29:31');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (140, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 01:44:10');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (141, 'admin@gmail.com', 'Đăng xuất', '127.0.0.1', '2026-12-02 01:46:57');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (142, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 01:49:45');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (143, 'admin@gmail.com', 'Đăng xuất', '127.0.0.1', '2026-12-02 01:52:32');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (144, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 01:57:47');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (145, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 02:01:44');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (146, 'nguoidung@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 02:01:56');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (147, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 02:03:26');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (148, 'nguoidung@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 02:03:26');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (149, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 02:05:10');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (150, 'duyem.82470@gmail.com', 'Thất bại: Chưa có tài khoản', '127.0.0.1', '2026-12-02 02:14:22');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (151, 'duyem.82470@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 02:14:51');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (152, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 02:24:41');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (153, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 02:26:03');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (154, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 02:30:30');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (155, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 02:34:55');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (156, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 02:41:14');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (157, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 02:46:24');
INSERT IGNORE INTO `chatbot_dbscl`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) VALUES (158, 'admin@gmail.com', 'Thành công (MySQL)', '127.0.0.1', '2026-12-02 02:48:33');

-- ============================================================================
-- TRUY VẤN SOÁT DỮ LIỆU ĐĂNG NHẬP:
-- ============================================================================
SELECT id, email, password_hash, full_name, auth_provider, is_active, created_at, last_login FROM `chatbot_dbscl`.`users` ORDER BY id DESC;
SELECT id, email, status, ip_address, created_at FROM `chatbot_dbscl`.`login_logs` ORDER BY id DESC;
