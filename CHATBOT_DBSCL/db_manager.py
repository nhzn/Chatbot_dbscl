"""
=============================================================================
HỆ THỐNG XÁC THỰC VÀ QUẢN LÝ NGƯỜI DÙNG MYSQL (BẢO MẬT THÔNG TIN CHATBOT)
=============================================================================
- Hệ quản trị CSDL: MySQL 8.0 / MariaDB
- Thư viện kết nối: PyMySQL (100% Parameterized Query, chống SQL Injection)
- Cơ chế mã hóa mật khẩu: Bcrypt với Salt ngẫu nhiên chuẩn OWASP
- Cơ chế phòng thủ:
    + Ghi vết nhật ký truy cập (Audit Logging) vào bảng login_logs
    + Ngăn chặn Brute Force (khóa tạm nếu sai quá 5 lần trong 15 phút)
    + Kiểm tra độ mạnh mật khẩu và hợp lệ hóa dữ liệu đầu vào
    + Quản lý phiên làm việc và lịch sử chat theo từng tài khoản
=============================================================================
"""

import os
import re
import json
import time
import hashlib
from datetime import datetime
from typing import Tuple, Optional, Dict, List, Any
import pymysql
from pymysql.cursors import DictCursor

try:
    import bcrypt
    HAS_BCRYPT = True
except ImportError:
    HAS_BCRYPT = False

ENV_FILE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
if os.path.exists(ENV_FILE_PATH):
    try:
        with open(ENV_FILE_PATH, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    k, v = k.strip(), v.strip().strip("\"'")
                    if k and k not in os.environ:
                        os.environ[k] = v
    except Exception:
        pass

# CẤU HÌNH KẾT NỐI MYSQL (HỖ TRỢ BIẾN MÔI TRƯỜNG HOẶC MẶC ĐỊNH)
DB_CONFIG = {
    "host": os.environ.get("MYSQL_HOST", "127.0.0.1"),
    "port": int(os.environ.get("MYSQL_PORT", 3306)),
    "user": os.environ.get("MYSQL_USER", "root"),
    "password": os.environ.get("MYSQL_PASSWORD", "123456"),
    "database": os.environ.get("MYSQL_DATABASE", "chatbot_dbscl"),
    "charset": "utf8mb4",
    "connect_timeout": 5
}

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_WINDOW_MINUTES = 15


def get_raw_connection(use_database: bool = True):
    """Mở kết nối tới MySQL Server."""
    config = DB_CONFIG.copy()
    if not use_database:
        config.pop("database", None)
    return pymysql.connect(**config, cursorclass=DictCursor)


def hash_password(password: str) -> str:
    """Mã hóa mật khẩu an toàn bằng Bcrypt hoặc SHA-256 có Salt ngẫu nhiên."""
    if HAS_BCRYPT:
        salt = bcrypt.gensalt(rounds=12)
        hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
        return hashed.decode("utf-8")
    else:
        # Fallback an toàn nếu chưa cài đặt bcrypt
        salt = os.urandom(16).hex()
        hashed = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
        return f"sha256${salt}${hashed}"


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Xác thực mật khẩu người dùng đối chiếu với mã băm lưu trong MySQL."""
    if not stored_hash or not plain_password:
        return False
    try:
        if stored_hash.startswith("$2b$") or stored_hash.startswith("$2a$") or stored_hash.startswith("$2y$"):
            if HAS_BCRYPT:
                return bcrypt.checkpw(plain_password.encode("utf-8"), stored_hash.encode("utf-8"))
            return False
        elif stored_hash.startswith("sha256$"):
            parts = stored_hash.split("$")
            if len(parts) == 3:
                salt, expected_hash = parts[1], parts[2]
                computed = hashlib.sha256((salt + plain_password).encode("utf-8")).hexdigest()
                return computed == expected_hash
    except Exception:
        return False
    return False


def validate_username(username: str) -> Tuple[bool, str]:
    """Kiểm tra tính hợp lệ của tên đăng nhập."""
    if not username or len(username.strip()) < 3:
        return False, "Tên đăng nhập phải có ít nhất 3 ký tự!"
    if len(username) > 30:
        return False, "Tên đăng nhập không được vượt quá 30 ký tự!"
    if not re.match(r"^[a-zA-Z0-9_]+$", username):
        return False, "Tên đăng nhập chỉ được chứa chữ cái, chữ số và dấu gạch dưới (_), không chứa dấu hoặc khoảng trắng!"
    return True, ""


def validate_password_strength(password: str) -> Tuple[bool, str]:
    """Kiểm tra độ mạnh mật khẩu đảm bảo an toàn thông tin."""
    if not password or len(password) < 6:
        return False, "Mật khẩu phải có độ dài tối thiểu 6 ký tự!"
    if len(password) > 100:
        return False, "Mật khẩu không được dài quá 100 ký tự!"
    has_alpha = bool(re.search(r"[a-zA-Z]", password))
    has_digit = bool(re.search(r"\d", password))
    if not (has_alpha and has_digit):
        return False, "Mật khẩu nên chứa cả chữ cái và chữ số để đảm bảo an toàn!"
    return True, ""


def init_database() -> Tuple[bool, str]:
    """
    Tự động khởi tạo Database và các bảng cần thiết trong MySQL:
    1. users: Quản lý thông tin tài khoản, mật khẩu băm, quyền hạn
    2. login_logs: Ghi lại lịch sử đăng nhập phục vụ bảo mật & audit
    3. user_chat_history: Lưu trữ lịch sử hội thoại của từng người dùng
    """
    try:
        # Bước 1: Tạo Database nếu chưa tồn tại
        conn_root = get_raw_connection(use_database=False)
        with conn_root.cursor() as cur:
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_CONFIG['database']}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        conn_root.commit()
        conn_root.close()

        # Bước 2: Tạo các bảng trong Database
        conn = get_raw_connection(use_database=True)
        with conn.cursor() as cur:
            # Bảng tài khoản người dùng
            cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(50) NOT NULL UNIQUE,
                email VARCHAR(100) NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                full_name VARCHAR(100) NOT NULL,
                role VARCHAR(20) DEFAULT 'user',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP NULL,
                is_active BOOLEAN DEFAULT TRUE,
                INDEX idx_username (username),
                INDEX idx_email (email)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
            """)

            # Bảng nhật ký đăng nhập (Bảo mật thông tin & Kiểm tra an toàn)
            cur.execute("""
            CREATE TABLE IF NOT EXISTS login_logs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NULL,
                username VARCHAR(50) NOT NULL,
                ip_address VARCHAR(50) DEFAULT '127.0.0.1',
                login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status VARCHAR(20) NOT NULL,
                reason VARCHAR(255) NULL,
                INDEX idx_username_time (username, login_time)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
            """)

            # Bảng lưu trữ lịch sử hội thoại riêng biệt cho từng người dùng
            cur.execute("""
            CREATE TABLE IF NOT EXISTS user_chat_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                chat_id VARCHAR(100) NOT NULL,
                title VARCHAR(255) NOT NULL,
                messages_json LONGTEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                INDEX idx_user_chat (user_id, chat_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
            """)

            # Tạo tài khoản quản trị viên và tài khoản mẫu nếu chưa có
            cur.execute("SELECT COUNT(*) AS cnt FROM users;")
            row = cur.fetchone()
            if row and row["cnt"] == 0:
                # Tài khoản Admin mặc định
                admin_hash = hash_password("Admin@123")
                cur.execute(
                    "INSERT INTO users (username, email, password_hash, full_name, role) VALUES (%s, %s, %s, %s, %s)",
                    ("admin", "admin@dbscl.vn", admin_hash, "Quản Trị Viên Hệ Thống", "admin")
                )
                # Tài khoản Giảng viên / Người dùng thử nghiệm
                teacher_hash = hash_password("123456")
                cur.execute(
                    "INSERT INTO users (username, email, password_hash, full_name, role) VALUES (%s, %s, %s, %s, %s)",
                    ("thaygiao", "thaygiao@dbscl.edu.vn", teacher_hash, "Thầy Giáo Phụ Trách", "teacher")
                )
                user_hash = hash_password("123456")
                cur.execute(
                    "INSERT INTO users (username, email, password_hash, full_name, role) VALUES (%s, %s, %s, %s, %s)",
                    ("sinhvien", "sinhvien@dbscl.edu.vn", user_hash, "Sinh Viên Kiểm Thử", "user")
                )
                conn.commit()

        conn.commit()
        conn.close()
        return True, "Cơ sở dữ liệu MySQL đã sẵn sàng!"
    except Exception as e:
        return False, f"Lỗi khởi tạo MySQL: {str(e)}"


def check_brute_force(username: str) -> Tuple[bool, int]:
    """Kiểm tra số lần đăng nhập thất bại liên tiếp trong 15 phút gần nhất."""
    try:
        conn = get_raw_connection(use_database=True)
        with conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*) AS fails FROM login_logs
                WHERE username = %s 
                  AND status = 'FAILED'
                  AND login_time >= NOW() - INTERVAL %s MINUTE
            """, (username, LOCKOUT_WINDOW_MINUTES))
            res = cur.fetchone()
            conn.close()
            fails = res["fails"] if res else 0
            if fails >= MAX_FAILED_ATTEMPTS:
                return True, fails
            return False, fails
    except Exception:
        return False, 0


def log_login_event(username: str, user_id: Optional[int], status: str, reason: str = "", ip: str = "127.0.0.1"):
    """Ghi vết nhật ký đăng nhập vào bảng login_logs."""
    try:
        conn = get_raw_connection(use_database=True)
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO login_logs (user_id, username, ip_address, status, reason)
                VALUES (%s, %s, %s, %s, %s)
            """, (user_id, username, ip, status, reason))
            conn.commit()
            conn.close()
    except Exception:
        pass


def register_user(username: str, password: str, full_name: str, email: Optional[str] = None) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """
    Đăng ký người dùng mới vào hệ thống MySQL.
    Sử dụng Parameterized Query 100% để chống SQL Injection.
    """
    username = username.strip()
    full_name = full_name.strip()
    email = email.strip() if email else None

    # 1. Kiểm tra username
    valid_u, msg_u = validate_username(username)
    if not valid_u:
        return False, msg_u, None

    # 2. Kiểm tra password
    valid_p, msg_p = validate_password_strength(password)
    if not valid_p:
        return False, msg_p, None

    # 3. Kiểm tra họ và tên
    if not full_name or len(full_name) < 2:
        return False, "Vui lòng nhập họ và tên hợp lệ (tối thiểu 2 ký tự)!", None

    # 4. Kiểm tra email nếu có
    if email:
        if not re.match(r"^[\w\.-]+@[\w\.-]+\.\w+$", email):
            return False, "Định dạng Email không hợp lệ!", None

    try:
        conn = get_raw_connection(use_database=True)
        with conn.cursor() as cur:
            # Kiểm tra trùng username
            cur.execute("SELECT id FROM users WHERE username = %s LIMIT 1", (username,))
            if cur.fetchone():
                conn.close()
                return False, f"Tên đăng nhập '{username}' đã được sử dụng! Vui lòng chọn tên khác.", None

            # Kiểm tra trùng email nếu có
            if email:
                cur.execute("SELECT id FROM users WHERE email = %s LIMIT 1", (email,))
                if cur.fetchone():
                    conn.close()
                    return False, f"Email '{email}' đã được đăng ký tài khoản khác!", None

            # Băm mật khẩu bằng Bcrypt
            pwd_hash = hash_password(password)

            # Thêm người dùng mới
            cur.execute("""
                INSERT INTO users (username, email, password_hash, full_name, role)
                VALUES (%s, %s, %s, %s, 'user')
            """, (username, email, pwd_hash, full_name))
            new_id = cur.lastrowid
            conn.commit()

            # Lấy thông tin tài khoản vừa tạo
            cur.execute("SELECT id, username, email, full_name, role, created_at FROM users WHERE id = %s", (new_id,))
            user_data = cur.fetchone()
            conn.close()

            # Ghi log đăng ký thành công
            log_login_event(username, new_id, "REGISTER_SUCCESS", "Đăng ký tài khoản mới thành công")

            return True, "Đăng ký tài khoản thành công! Bạn có thể đăng nhập ngay.", user_data

    except Exception as e:
        return False, f"Lỗi cơ sở dữ liệu: {str(e)}", None


def authenticate_user(username_or_email: str, password: str, ip: str = "127.0.0.1") -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """
    Xác thực đăng nhập người dùng từ MySQL:
    - Chống Brute Force
    - Chống SQL Injection (100% Parameterized)
    - So sánh hash mật khẩu an toàn
    - Ghi log audit chi tiết
    """
    username_or_email = username_or_email.strip()
    if not username_or_email or not password:
        return False, "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu!", None

    # Kiểm tra Brute Force
    is_locked, failed_count = check_brute_force(username_or_email)
    if is_locked:
        log_login_event(username_or_email, None, "BLOCKED", f"Bị chặn do nhập sai {failed_count} lần liên tiếp", ip)
        return False, f"Tài khoản đang bị tạm khóa an toàn do nhập sai mật khẩu quá {MAX_FAILED_ATTEMPTS} lần! Vui lòng thử lại sau 15 phút.", None

    try:
        conn = get_raw_connection(use_database=True)
        with conn.cursor() as cur:
            # Tìm người dùng theo username hoặc email
            cur.execute("""
                SELECT id, username, email, password_hash, full_name, role, is_active, last_login, created_at
                FROM users
                WHERE username = %s OR email = %s
                LIMIT 1
            """, (username_or_email, username_or_email))
            user = cur.fetchone()

            if not user:
                conn.close()
                log_login_event(username_or_email, None, "FAILED", "Tên đăng nhập hoặc email không tồn tại", ip)
                return False, "Tài khoản không tồn tại trên hệ thống!", None

            if not user.get("is_active", True):
                conn.close()
                log_login_event(username_or_email, user["id"], "FAILED", "Tài khoản đã bị vô hiệu hóa", ip)
                return False, "Tài khoản của bạn đã bị khóa hoặc chưa kích hoạt!", None

            # Kiểm tra mật khẩu
            if not verify_password(password, user["password_hash"]):
                conn.close()
                log_login_event(username_or_email, user["id"], "FAILED", "Sai mật khẩu", ip)
                return False, "Mật khẩu không chính xác! Vui lòng kiểm tra lại.", None

            # Đăng nhập thành công -> Cập nhật last_login
            cur.execute("UPDATE users SET last_login = NOW() WHERE id = %s", (user["id"],))
            conn.commit()
            conn.close()

            # Ghi log đăng nhập thành công
            log_login_event(user["username"], user["id"], "SUCCESS", "Đăng nhập thành công", ip)

            user_clean = {
                "id": user["id"],
                "username": user["username"],
                "email": user["email"],
                "full_name": user["full_name"],
                "role": user["role"],
                "last_login": user["last_login"]
            }
            return True, f"Chào mừng {user['full_name']} đã đăng nhập thành công!", user_clean

    except Exception as e:
        return False, f"Lỗi kết nối MySQL: {str(e)}", None


def save_user_chat_history(user_id: int, chat_id: str, title: str, messages: list) -> bool:
    """Lưu trữ / Cập nhật lịch sử cuộc trò chuyện của người dùng vào MySQL."""
    if not user_id or not chat_id:
        return False
    try:
        messages_json = json.dumps(messages, ensure_ascii=False)
        conn = get_raw_connection(use_database=True)
        with conn.cursor() as cur:
            # Kiểm tra đã có chat_id này chưa
            cur.execute("""
                SELECT id FROM user_chat_history
                WHERE user_id = %s AND chat_id = %s
                LIMIT 1
            """, (user_id, chat_id))
            row = cur.fetchone()

            if row:
                cur.execute("""
                    UPDATE user_chat_history
                    SET title = %s, messages_json = %s, updated_at = NOW()
                    WHERE id = %s
                """, (title, messages_json, row["id"]))
            else:
                cur.execute("""
                    INSERT INTO user_chat_history (user_id, chat_id, title, messages_json)
                    VALUES (%s, %s, %s, %s)
                """, (user_id, chat_id, title, messages_json))

            conn.commit()
            conn.close()
            return True
    except Exception:
        return False


def load_user_chat_history(user_id: int) -> List[Dict[str, Any]]:
    """Tải danh sách các cuộc trò chuyện của người dùng từ MySQL."""
    if not user_id:
        return []
    try:
        conn = get_raw_connection(use_database=True)
        with conn.cursor() as cur:
            cur.execute("""
                SELECT chat_id, title, messages_json, updated_at
                FROM user_chat_history
                WHERE user_id = %s
                ORDER BY updated_at DESC
                LIMIT 30
            """, (user_id,))
            rows = cur.fetchall()
            conn.close()

            history = []
            for r in rows:
                try:
                    msgs = json.loads(r["messages_json"])
                except Exception:
                    msgs = []
                history.append({
                    "id": r["chat_id"],
                    "title": r["title"],
                    "messages": msgs,
                    "updated_at": str(r["updated_at"])
                })
            # Sắp xếp từ cũ tới mới để giao diện Streamlit hiển thị đúng thứ tự
            return list(reversed(history))
    except Exception:
        return []


def delete_user_chat(user_id: int, chat_id: str) -> bool:
    """Xóa một cuộc trò chuyện khỏi MySQL."""
    if not user_id or not chat_id:
        return False
    try:
        conn = get_raw_connection(use_database=True)
        with conn.cursor() as cur:
            cur.execute("DELETE FROM user_chat_history WHERE user_id = %s AND chat_id = %s", (user_id, chat_id))
            conn.commit()
            conn.close()
            return True
    except Exception:
        return False


def get_login_audit_stats(user_id: Optional[int] = None) -> Dict[str, Any]:
    """Lấy thống kê số lượt đăng nhập phục vụ báo cáo an toàn thông tin."""
    try:
        conn = get_raw_connection(use_database=True)
        with conn.cursor() as cur:
            if user_id:
                cur.execute("""
                    SELECT 
                        COUNT(*) AS total_logins,
                        SUM(CASE WHEN status = 'SUCCESS' THEN 1 ELSE 0 END) AS success_logins,
                        SUM(CASE WHEN status = 'FAILED' THEN 1 ELSE 0 END) AS failed_logins,
                        MAX(login_time) AS latest_attempt
                    FROM login_logs
                    WHERE user_id = %s
                """, (user_id,))
            else:
                cur.execute("""
                    SELECT 
                        COUNT(*) AS total_logins,
                        SUM(CASE WHEN status = 'SUCCESS' THEN 1 ELSE 0 END) AS success_logins,
                        SUM(CASE WHEN status = 'FAILED' THEN 1 ELSE 0 END) AS failed_logins,
                        MAX(login_time) AS latest_attempt
                    FROM login_logs
                """)
            res = cur.fetchone()
            conn.close()
            return res or {}
    except Exception:
        return {}


# Khởi tạo kiểm tra tự động khi nạp module
if __name__ == "__main__":
    print("Đang khởi tạo cơ sở dữ liệu MySQL cho Chatbot ĐBSCL...")
    ok, msg = init_database()
    print("Kết quả:", ok, "-", msg)
    if ok:
        print("\nKiểm tra xác thực tài khoản mẫu:")
        auth_ok, auth_msg, u = authenticate_user("admin", "Admin@123")
        print("Admin login:", auth_ok, auth_msg)
        auth_ok, auth_msg, u = authenticate_user("thaygiao", "123456")
        print("Thầy giáo login:", auth_ok, auth_msg)
        auth_ok, auth_msg, u = authenticate_user("thaygiao", "sai_mat_khau")
        print("Sai mật khẩu test:", auth_ok, auth_msg)
