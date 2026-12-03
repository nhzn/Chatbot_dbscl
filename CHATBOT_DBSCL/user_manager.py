# -*- coding: utf-8 -*-
"""
Hệ thống Quản lý Tài khoản & Xác thực Người dùng (Authentication) - Cơ sở dữ liệu MySQL
- Kết nối trực tiếp tới MySQL Server (XAMPP / MySQL Workbench / WAMP / Laragon) qua cấu hình mysql_config.json.
- Tự động khởi tạo Database `chatbot_dbscl`, bảng `users` và bảng `login_logs` để soát dữ liệu đăng nhập.
- Hỗ trợ đa trình điều khiển: mysql-connector-python, PyMySQL, hoặc giao thức MySQL Socket tích hợp sẵn (không lo thiếu thư viện).
- Tự động đồng bộ dữ liệu cũ từ users.db (nếu có) sang MySQL và xuất bản sao lưu database_mysql.sql.
- Mã hóa mật khẩu an toàn theo chuẩn PBKDF2-HMAC-SHA256 với Salt ngẫu nhiên.
"""

import os
import re
import json
import time
import socket
import struct
import sqlite3
import hashlib
import secrets
import datetime
from typing import Optional, Dict, Tuple, Any, List

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
MYSQL_CONFIG_PATH = os.path.join(CURRENT_DIR, "mysql_config.json")
SQL_DUMP_PATH = os.path.join(CURRENT_DIR, "database_mysql.sql")
SQLITE_FALLBACK_PATH = os.path.join(CURRENT_DIR, "users.db")
ENV_FILE_PATH = os.path.join(CURRENT_DIR, ".env")


def _load_dotenv():
    """Tự động đọc các biến cấu hình từ file .env nếu có (không cần thư viện ngoài)."""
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


_load_dotenv()


# ──────────────────────────────────────────────────────────────────────────────
# 1. CẤU HÌNH KẾT NỐI MYSQL AN TOÀN (BẢO VỆ CREDENTIALS, TRÁNH LỘ ROOT PASSWORD)
# ──────────────────────────────────────────────────────────────────────────────
def load_mysql_config() -> Dict[str, Any]:
    """
    Đọc cấu hình kết nối MySQL an toàn:
    - Ưu tiên 1: Biến môi trường hệ thống hoặc tệp .env (Bảo mật cao, không commit).
    - Ưu tiên 2: Cấu hình mặc định từ mysql_config.json (Chỉ dùng tài khoản dịch vụ riêng, không dùng root).
    """
    _load_dotenv()
    file_cfg = {}
    if os.path.exists(MYSQL_CONFIG_PATH):
        try:
            with open(MYSQL_CONFIG_PATH, "r", encoding="utf-8") as f:
                file_cfg = json.load(f)
        except Exception:
            pass

    # Ưu tiên biến môi trường / .env thay vì hardcode thông tin nhạy cảm
    host = os.environ.get("MYSQL_HOST") or file_cfg.get("host", "localhost")
    port = int(os.environ.get("MYSQL_PORT") or file_cfg.get("port", 3306))
    user = os.environ.get("MYSQL_USER") or file_cfg.get("user", "chatbot_user")
    password = os.environ.get("MYSQL_PASSWORD") if "MYSQL_PASSWORD" in os.environ else file_cfg.get("password", "")
    database = os.environ.get("MYSQL_DATABASE") or file_cfg.get("database", "chatbot_dbscl")

    return {
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "database": database,
    }


# ──────────────────────────────────────────────────────────────────────────────
# 2. TRÌNH KẾT NỐI MYSQL GIAO THỨC NATIVE SOCKET (KHÔNG CẦN PIP INSTALL)
#    Đảm bảo kết nối được MySQL (XAMPP/WAMP/MySQL Server) ngay cả khi chưa cài
#    pymysql hay mysql-connector-python.
# ──────────────────────────────────────────────────────────────────────────────
class _PureMySQLConnection:
    """Kết nối trực tiếp tới MySQL Server qua TCP Socket chuẩn MySQL Protocol 4.1."""

    CLIENT_LONG_PASSWORD = 0x00000001
    CLIENT_LONG_FLAG = 0x00000004
    CLIENT_CONNECT_WITH_DB = 0x00000008
    CLIENT_PROTOCOL_41 = 0x00000200
    CLIENT_TRANSACTIONS = 0x00002000
    CLIENT_SECURE_CONNECTION = 0x00008000
    CLIENT_PLUGIN_AUTH = 0x00080000

    def __init__(self, host: str, port: int, user: str, password: str, database: Optional[str] = None, timeout: float = 0.5):
        self.host = host
        self.port = int(port)
        self.user = user
        self.password = password or ""
        self.database = database
        self.sock = socket.create_connection((self.host, self.port), timeout=timeout)
        self.lastrowid = 0
        self._handshake()

    def _recv_exact(self, n: int) -> bytes:
        buf = bytearray()
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("MySQL connection closed unexpectedly.")
            buf.extend(chunk)
        return bytes(buf)

    def _read_packet(self) -> Tuple[int, bytes]:
        header = self._recv_exact(4)
        length = header[0] | (header[1] << 8) | (header[2] << 16)
        seq_id = header[3]
        payload = self._recv_exact(length) if length > 0 else b""
        return seq_id, payload

    def _write_packet(self, seq_id: int, payload: bytes):
        length = len(payload)
        header = bytes([length & 0xFF, (length >> 8) & 0xFF, (length >> 16) & 0xFF, seq_id & 0xFF])
        self.sock.sendall(header + payload)

    @staticmethod
    def _scramble_native(password: str, scramble: bytes) -> bytes:
        if not password:
            return b""
        pwd_bytes = password.encode("utf-8")
        stage1 = hashlib.sha1(pwd_bytes).digest()
        stage2 = hashlib.sha1(stage1).digest()
        stage3 = hashlib.sha1(scramble[:20] + stage2).digest()
        return bytes(a ^ b for a, b in zip(stage1, stage3))

    @staticmethod
    def _scramble_caching_sha2(password: str, scramble: bytes) -> bytes:
        if not password:
            return b""
        pwd_bytes = password.encode("utf-8")
        dig1 = hashlib.sha256(pwd_bytes).digest()
        dig2 = hashlib.sha256(dig1).digest()
        dig3 = hashlib.sha256(dig2 + scramble[:20]).digest()
        return bytes(a ^ b for a, b in zip(dig1, dig3))

    def _handshake(self):
        seq_id, payload = self._read_packet()
        if payload and payload[0] == 0xFF:
            raise ConnectionError(payload[3:].decode("utf-8", errors="ignore"))

        pos = 1  # protocol version
        end_ver = payload.find(b"\x00", pos)
        pos = end_ver + 1 + 4  # skip server_version + connection_id
        scramble_part1 = payload[pos:pos + 8]
        pos += 8 + 1  # filler
        cap_low = struct.unpack("<H", payload[pos:pos + 2])[0]
        pos += 2 + 1 + 2  # charset + status
        cap_high = struct.unpack("<H", payload[pos:pos + 2])[0]
        pos += 2
        auth_len = payload[pos]
        pos += 1 + 10  # reserved
        rest_len = max(13, auth_len - 8) if auth_len else 13
        scramble_part2 = payload[pos:pos + 12]
        pos += rest_len
        plugin_end = payload.find(b"\x00", pos)
        plugin_name = payload[pos:plugin_end if plugin_end != -1 else len(payload)].decode("ascii", errors="ignore") or "mysql_native_password"
        scramble = scramble_part1 + scramble_part2

        flags = (
            self.CLIENT_LONG_PASSWORD
            | self.CLIENT_LONG_FLAG
            | self.CLIENT_PROTOCOL_41
            | self.CLIENT_TRANSACTIONS
            | self.CLIENT_SECURE_CONNECTION
            | self.CLIENT_PLUGIN_AUTH
        )
        if self.database:
            flags |= self.CLIENT_CONNECT_WITH_DB

        if "caching_sha2" in plugin_name:
            auth_resp = self._scramble_caching_sha2(self.password, scramble)
            client_plugin = b"caching_sha2_password\x00"
        else:
            auth_resp = self._scramble_native(self.password, scramble)
            client_plugin = b"mysql_native_password\x00"

        resp = bytearray()
        resp.extend(struct.pack("<IIB", flags, 0x01000000, 45))  # utf8mb4 = 45
        resp.extend(b"\x00" * 23)
        resp.extend(self.user.encode("utf-8") + b"\x00")
        resp.append(len(auth_resp))
        resp.extend(auth_resp)
        if self.database:
            resp.extend(self.database.encode("utf-8") + b"\x00")
        resp.extend(client_plugin)

        self._write_packet(seq_id + 1, bytes(resp))
        seq_id, reply = self._read_packet()

        if reply[0] == 0xFE:  # AuthSwitchRequest
            idx = reply.find(b"\x00", 1)
            switch_plugin = reply[1:idx].decode("ascii", errors="ignore")
            new_scramble = reply[idx + 1:].rstrip(b"\x00")
            if "caching_sha2" in switch_plugin:
                sw_resp = self._scramble_caching_sha2(self.password, new_scramble)
            else:
                sw_resp = self._scramble_native(self.password, new_scramble)
            self._write_packet(seq_id + 1, sw_resp)
            seq_id, reply = self._read_packet()

        if reply[0] == 0x01:  # AuthMoreData (caching_sha2_password)
            if len(reply) > 1 and reply[1] == 0x03:
                seq_id, reply = self._read_packet()
            elif len(reply) > 1 and reply[1] == 0x04:
                self._write_packet(seq_id + 1, self.password.encode("utf-8") + b"\x00")
                seq_id, reply = self._read_packet()

        if reply[0] == 0xFF:
            err_msg = reply[9:].decode("utf-8", errors="ignore") if len(reply) > 9 else "MySQL Auth Error"
            raise ConnectionError(err_msg)

    @staticmethod
    def _read_lenenc_int(data: bytes, pos: int) -> Tuple[Optional[int], int]:
        first = data[pos]
        pos += 1
        if first < 0xFB:
            return first, pos
        if first == 0xFB:
            return None, pos
        if first == 0xFC:
            return struct.unpack("<H", data[pos:pos + 2])[0], pos + 2
        if first == 0xFD:
            val = data[pos] | (data[pos + 1] << 8) | (data[pos + 2] << 16)
            return val, pos + 3
        return struct.unpack("<Q", data[pos:pos + 8])[0], pos + 8

    @classmethod
    def _read_lenenc_str(cls, data: bytes, pos: int) -> Tuple[Optional[str], int]:
        length, pos = cls._read_lenenc_int(data, pos)
        if length is None:
            return None, pos
        raw = data[pos:pos + length]
        return raw.decode("utf-8", errors="replace"), pos + length

    @staticmethod
    def _escape_val(v: Any) -> str:
        if v is None:
            return "NULL"
        if isinstance(v, (int, float)):
            return str(v)
        s = str(v)
        s = s.replace("\\", "\\\\").replace("'", "\\'").replace('"', '\\"').replace("\x00", "\\0").replace("\n", "\\n").replace("\r", "\\r")
        return f"'{s}'"

    def query(self, sql: str, params: Tuple = ()) -> List[Dict[str, Any]]:
        if params:
            parts = sql.split("%s")
            if len(parts) - 1 == len(params):
                rebuilt = []
                for i, p in enumerate(params):
                    rebuilt.append(parts[i])
                    rebuilt.append(self._escape_val(p))
                rebuilt.append(parts[-1])
                sql = "".join(rebuilt)

        self._write_packet(0, b"\x03" + sql.encode("utf-8"))
        _, first_pkt = self._read_packet()

        if first_pkt[0] == 0xFF:
            err_msg = first_pkt[9:].decode("utf-8", errors="ignore") if len(first_pkt) > 9 else "MySQL Query Error"
            raise RuntimeError(err_msg)

        if first_pkt[0] == 0x00:
            pos = 1
            _, pos = self._read_lenenc_int(first_pkt, pos)  # affected_rows
            last_id, _ = self._read_lenenc_int(first_pkt, pos)
            self.lastrowid = last_id or 0
            return []

        col_count, _ = self._read_lenenc_int(first_pkt, 0)
        col_names = []
        for _ in range(col_count or 0):
            _, col_pkt = self._read_packet()
            p = 0
            for _skip in range(4):  # catalog, schema, table, org_table
                _, p = self._read_lenenc_str(col_pkt, p)
            name, _ = self._read_lenenc_str(col_pkt, p)
            col_names.append(name or "")

        # Đọc EOF sau danh sách cột
        _, eof_pkt = self._read_packet()
        rows: List[Dict[str, Any]] = []
        if not (eof_pkt[0] == 0xFE and len(eof_pkt) < 9):
            row_pkt = eof_pkt
            while True:
                if (row_pkt[0] == 0xFE and len(row_pkt) < 9) or row_pkt[0] == 0xFF:
                    break
                p = 0
                row_dict = {}
                for cname in col_names:
                    val, p = self._read_lenenc_str(row_pkt, p)
                    if cname in ("id", "is_active") and val is not None and str(val).lstrip("-").isdigit():
                        row_dict[cname] = int(val)
                    else:
                        row_dict[cname] = val
                rows.append(row_dict)
                _, row_pkt = self._read_packet()
        else:
            while True:
                _, row_pkt = self._read_packet()
                if (row_pkt[0] == 0xFE and len(row_pkt) < 9) or row_pkt[0] == 0xFF:
                    break
                p = 0
                row_dict = {}
                for cname in col_names:
                    val, p = self._read_lenenc_str(row_pkt, p)
                    if cname in ("id", "is_active") and val is not None and str(val).lstrip("-").isdigit():
                        row_dict[cname] = int(val)
                    else:
                        row_dict[cname] = val
                rows.append(row_dict)
        return rows

    def close(self):
        try:
            self._write_packet(0, b"\x01")
        except Exception:
            pass
        try:
            self.sock.close()
        except Exception:
            pass


# ──────────────────────────────────────────────────────────────────────────────
# 3. LỚP TRỪU TƯỢNG HÓA TRUY VẤN MYSQL (ƯU TIÊN PYMYSQL / MYSQL-CONNECTOR / SOCKET)
# ──────────────────────────────────────────────────────────────────────────────
class _MySQLAdapter:
    """Adapter thống nhất truy vấn MySQL và đồng bộ dự phòng."""

    @staticmethod
    def _open_mysql(with_db: bool = True):
        cfg = load_mysql_config()
        host = cfg["host"]
        port = int(cfg["port"])
        user = cfg["user"]
        password = cfg["password"]
        db = cfg["database"] if with_db else None

        # 1. Thử PyMySQL
        try:
            import pymysql
            import pymysql.cursors
            conn = pymysql.connect(
                host=host,
                port=port,
                user=user,
                password=password,
                database=db,
                charset="utf8mb4",
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=True,
                connect_timeout=1,
            )
            return ("pymysql", conn)
        except ImportError:
            pass

        # 2. Thử mysql-connector-python
        try:
            import mysql.connector
            kwargs = dict(
                host=host,
                port=port,
                user=user,
                password=password,
                charset="utf8mb4",
                autocommit=True,
                connection_timeout=1,
            )
            if db:
                kwargs["database"] = db
            conn = mysql.connector.connect(**kwargs)
            return ("mysql_connector", conn)
        except ImportError:
            pass

        # 3. Dùng trình điều khiển Pure Python MySQL Socket tích hợp sẵn
        conn = _PureMySQLConnection(host=host, port=port, user=user, password=password, database=db)
        return ("pure_socket", conn)

    _mysql_skip_until: float = 0.0

    @classmethod
    def execute(cls, sql_mysql: str, params: Tuple = (), fetch: str = "none") -> Tuple[bool, Any]:
        """
        Thực thi câu lệnh SQL trực tiếp trên MySQL Server.
        Trả về (True, result) nếu MySQL hoạt động, hoặc (False, error) nếu MySQL Server đang tắt.
        Dùng circuit-breaker 30s để tránh lặp lại độ trễ TCP timeout 2s x 6 lần khi chạy thuần SQLite offline.
        """
        if time.time() < cls._mysql_skip_until:
            return False, "MySQL offline (cached local fallback)"
        try:
            driver, conn = cls._open_mysql(with_db=True)
            try:
                if driver == "pymysql":
                    with conn.cursor() as cur:
                        cur.execute(sql_mysql, params)
                        if fetch == "one":
                            res = cur.fetchone()
                        elif fetch == "all":
                            res = list(cur.fetchall())
                        else:
                            res = cur.lastrowid
                    conn.commit()
                    return True, res

                if driver == "mysql_connector":
                    cur = conn.cursor(dictionary=True)
                    cur.execute(sql_mysql, params)
                    if fetch == "one":
                        res = cur.fetchone()
                    elif fetch == "all":
                        res = list(cur.fetchall())
                    else:
                        res = cur.lastrowid
                    cur.close()
                    conn.commit()
                    return True, res

                # pure_socket
                rows = conn.query(sql_mysql, params)
                if fetch == "one":
                    return True, (rows[0] if rows else None)
                if fetch == "all":
                    return True, rows
                return True, conn.lastrowid
            finally:
                conn.close()
        except Exception as e:
            cls._mysql_skip_until = time.time() + 30.0
            return False, str(e)


# ──────────────────────────────────────────────────────────────────────────────
# 4. MÃ HÓA MẬT KHẨU & KIỂM TRA ĐỊNH DẠNG EMAIL
# ──────────────────────────────────────────────────────────────────────────────
def hash_password(password: str, salt: Optional[str] = None) -> Tuple[str, str]:
    """Băm mật khẩu sử dụng thuật toán PBKDF2-HMAC-SHA256 với Salt ngẫu nhiên."""
    if not salt:
        salt = secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100000,
    )
    return key.hex(), salt


def verify_password(stored_hash: str, salt: str, password_to_check: str) -> bool:
    """Kiểm tra mật khẩu nhập vào."""
    new_hash, _ = hash_password(password_to_check, salt)
    return secrets.compare_digest(str(stored_hash), str(new_hash))


def is_valid_email(email: str) -> bool:
    """Kiểm tra định dạng email hợp lệ."""
    email_regex = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
    return bool(re.match(email_regex, email.strip()))


# ──────────────────────────────────────────────────────────────────────────────
# 5. KHỞI TẠO DATABASE MYSQL, ĐỒNG BỘ DỮ LIỆU & XUẤT FILE .SQL
# ──────────────────────────────────────────────────────────────────────────────
def _get_local_cache_conn():
    """Bộ nhớ đệm cục bộ giúp tự động đồng bộ sang MySQL ngay khi MySQL Server bật."""
    conn = sqlite3.connect(SQLITE_FALLBACK_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def _export_mysql_sql_dump(users_list: List[Dict[str, Any]], logs_list: List[Dict[str, Any]]):
    """Tự động cập nhật file database_mysql.sql với toàn bộ dữ liệu hiện tại để soát dữ liệu."""
    cfg = load_mysql_config()
    db_name = cfg["database"]

    def _sql_str(val: Any) -> str:
        if val is None:
            return "NULL"
        if isinstance(val, int):
            return str(val)
        escaped = str(val).replace("\\", "\\\\").replace("'", "\\'")
        return f"'{escaped}'"

    lines = [
        "-- ============================================================================",
        "-- CƠ SỞ DỮ LIỆU MYSQL QUẢN LÝ ĐĂNG NHẬP CHATBOT DU LỊCH ĐBSCL",
        f"-- Cập nhật tự động lúc: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "-- ============================================================================",
        "",
        f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;",
        f"USE `{db_name}`;",
        "",
        "-- Tạo tài khoản dịch vụ chuyên dụng cho ứng dụng (Least Privilege, không dùng root)",
        "CREATE USER IF NOT EXISTS 'chatbot_user'@'localhost' IDENTIFIED BY 'MekongAI@2026';",
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON `{db_name}`.* TO 'chatbot_user'@'localhost';",
        "FLUSH PRIVILEGES;",
        "",
        "CREATE TABLE IF NOT EXISTS `users` (",
        "    `id` INT AUTO_INCREMENT PRIMARY KEY,",
        "    `email` VARCHAR(255) NOT NULL UNIQUE COMMENT 'Địa chỉ Gmail đăng nhập',",
        "    `password_hash` VARCHAR(255) NOT NULL COMMENT 'Mật khẩu băm PBKDF2-HMAC-SHA256',",
        "    `salt` VARCHAR(64) NOT NULL COMMENT 'Chuỗi Salt ngẫu nhiên',",
        "    `full_name` VARCHAR(255) NOT NULL COMMENT 'Họ và tên hiển thị',",
        "    `role` VARCHAR(32) NOT NULL DEFAULT 'user' COMMENT 'Vai trò: user / admin',",
        "    `auth_provider` VARCHAR(32) NOT NULL DEFAULT 'local' COMMENT 'Phương thức: local / google',",
        "    `is_active` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '1: Hoạt động, 0: Khóa',",
        "    `created_at` DATETIME NOT NULL COMMENT 'Thời điểm tạo tài khoản',",
        "    `last_login` DATETIME NULL COMMENT 'Lần đăng nhập gần nhất',",
        "    INDEX `idx_users_email` (`email`),",
        "    INDEX `idx_users_provider` (`auth_provider`)",
        ") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;",
        "",
        "CREATE TABLE IF NOT EXISTS `login_logs` (",
        "    `id` INT AUTO_INCREMENT PRIMARY KEY,",
        "    `email` VARCHAR(255) NOT NULL COMMENT 'Email thực hiện đăng nhập',",
        "    `status` VARCHAR(255) NOT NULL COMMENT 'Kết quả đăng nhập',",
        "    `ip_address` VARCHAR(64) DEFAULT '127.0.0.1' COMMENT 'Địa chỉ IP',",
        "    `created_at` DATETIME NOT NULL COMMENT 'Thời gian ghi nhận',",
        "    INDEX `idx_login_logs_email` (`email`),",
        "    INDEX `idx_login_logs_created_at` (`created_at`)",
        ") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;",
        "",
    ]

    if users_list:
        lines.append("-- Dữ liệu bảng `users`")
        for u in users_list:
            role_val = u.get("role") or "user"
            prov_val = u.get("auth_provider") or "local"
            act_val = int(u.get("is_active", 1))
            lines.append(
                f"INSERT INTO `{db_name}`.`users` (`id`, `email`, `password_hash`, `salt`, `full_name`, `role`, `auth_provider`, `is_active`, `created_at`, `last_login`) "
                f"VALUES ({int(u['id'])}, {_sql_str(u['email'])}, {_sql_str(u['password_hash'])}, {_sql_str(u['salt'])}, "
                f"{_sql_str(u['full_name'])}, {_sql_str(role_val)}, {_sql_str(prov_val)}, {act_val}, "
                f"{_sql_str(u['created_at'])}, {_sql_str(u.get('last_login'))}) "
                f"ON DUPLICATE KEY UPDATE `password_hash` = VALUES(`password_hash`), `last_login` = VALUES(`last_login`), `full_name` = VALUES(`full_name`), `is_active` = VALUES(`is_active`);"
            )
        lines.append("")

    if logs_list:
        lines.append("-- Dữ liệu bảng `login_logs`")
        for lg in logs_list:
            em = lg.get("email") or lg.get("username") or ""
            st_val = lg.get("status") or ""
            ip_val = lg.get("ip_address") or "127.0.0.1"
            dt_val = lg.get("created_at") or lg.get("login_time") or ""
            lines.append(
                f"INSERT IGNORE INTO `{db_name}`.`login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`) "
                f"VALUES ({int(lg['id'])}, {_sql_str(em)}, {_sql_str(st_val)}, "
                f"{_sql_str(ip_val)}, {_sql_str(dt_val)});"
            )
        lines.append("")

    lines.extend([
        "-- ============================================================================",
        "-- TRUY VẤN SOÁT DỮ LIỆU ĐĂNG NHẬP:",
        "-- ============================================================================",
        f"SELECT id, email, password_hash, full_name, auth_provider, is_active, created_at, last_login FROM `{db_name}`.`users` ORDER BY id DESC;",
        f"SELECT id, email, status, ip_address, created_at FROM `{db_name}`.`login_logs` ORDER BY id DESC;",
    ])

    try:
        with open(SQL_DUMP_PATH, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    except Exception:
        pass


def init_user_db():
    """Khởi tạo Database & Bảng trên MySQL Server và đồng bộ toàn bộ dữ liệu hiện có."""
    # 1. Đảm bảo bảng cache cục bộ sẵn sàng
    sconn = _get_local_cache_conn()
    scur = sconn.cursor()
    scur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',
            auth_provider TEXT NOT NULL DEFAULT 'local',
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            last_login TEXT
        );
    """)
    scur.execute("""
        CREATE TABLE IF NOT EXISTS login_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            status TEXT NOT NULL,
            ip_address TEXT,
            created_at TEXT NOT NULL
        );
    """)
    try:
        scur.execute("PRAGMA table_info(users)")
        cols = {row[1] for row in scur.fetchall()}
# password_plain đã bị loại bỏ hoàn toàn để bảo vệ an toàn thông tin
        pass
        if "auth_provider" not in cols:
            scur.execute("ALTER TABLE users ADD COLUMN auth_provider TEXT NOT NULL DEFAULT 'local'")
        if "role" not in cols:
            scur.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'user'")
    except Exception:
        pass
    sconn.commit()

    scur.execute("SELECT * FROM users ORDER BY id ASC")
    local_users = [dict(r) for r in scur.fetchall()]
    scur.execute("SELECT * FROM login_logs ORDER BY id ASC")
    local_logs = [dict(r) for r in scur.fetchall()]
    sconn.close()

    # 2. Kết nối MySQL Server để tạo Database và Bảng
    cfg = load_mysql_config()
    db_name = cfg["database"]
    try:
        driver, conn = _MySQLAdapter._open_mysql(with_db=False)
        create_db_sql = f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        if driver == "pymysql":
            with conn.cursor() as cur:
                cur.execute(create_db_sql)
        elif driver == "mysql_connector":
            cur = conn.cursor()
            cur.execute(create_db_sql)
            cur.close()
        else:
            conn.query(create_db_sql)
        conn.close()

        # Tạo bảng users và login_logs trên MySQL
        _MySQLAdapter.execute("""
            CREATE TABLE IF NOT EXISTS `users` (
                `id` INT AUTO_INCREMENT PRIMARY KEY,
                `email` VARCHAR(255) NOT NULL UNIQUE,
                `password_hash` VARCHAR(255) NOT NULL,
                `salt` VARCHAR(64) NOT NULL,
                `full_name` VARCHAR(255) NOT NULL,
                `role` VARCHAR(32) NOT NULL DEFAULT 'user',
                `auth_provider` VARCHAR(32) NOT NULL DEFAULT 'local',
                `is_active` TINYINT(1) NOT NULL DEFAULT 1,
                `created_at` DATETIME NOT NULL,
                `last_login` DATETIME NULL,
                INDEX `idx_users_email` (`email`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)

# Không thêm cột password_plain thô vào MySQL
        pass

        _MySQLAdapter.execute("""
            CREATE TABLE IF NOT EXISTS `login_logs` (
                `id` INT AUTO_INCREMENT PRIMARY KEY,
                `email` VARCHAR(255) NOT NULL,
                `status` VARCHAR(255) NOT NULL,
                `ip_address` VARCHAR(64) DEFAULT '127.0.0.1',
                `created_at` DATETIME NOT NULL,
                INDEX `idx_login_logs_email` (`email`),
                INDEX `idx_login_logs_created_at` (`created_at`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)

        # Di trú các tài khoản hiện có sang MySQL
        for u in local_users:
            _MySQLAdapter.execute(
                """
                INSERT IGNORE INTO `users`
                (`id`, `email`, `password_hash`, `salt`, `full_name`, `role`, `auth_provider`, `is_active`, `created_at`, `last_login`)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    u["id"],
                    u["email"],
                    u["password_hash"],
                    u["salt"],
                    u["full_name"],
                    u.get("role") or "user",
                    u.get("auth_provider") or "local",
                    int(u.get("is_active", 1)),
                    u["created_at"],
                    u.get("last_login"),
                ),
            )

        for lg in local_logs:
            _MySQLAdapter.execute(
                """
                INSERT IGNORE INTO `login_logs` (`id`, `email`, `status`, `ip_address`, `created_at`)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (lg["id"], lg["email"], lg["status"], lg.get("ip_address") or "127.0.0.1", lg["created_at"]),
            )
    except Exception:
        pass

    # 3. Xuất file database_mysql.sql mới nhất
    _sync_sql_dump()


def _sync_sql_dump():
    """Đồng bộ dữ liệu từ MySQL / cache ra file database_mysql.sql."""
    ok_u, mysql_users = _MySQLAdapter.execute("SELECT * FROM `users` ORDER BY `id` ASC", fetch="all")
    ok_l, mysql_logs = _MySQLAdapter.execute("SELECT * FROM `login_logs` ORDER BY `id` ASC", fetch="all")
    if ok_u and ok_l and isinstance(mysql_users, list) and isinstance(mysql_logs, list):
        _export_mysql_sql_dump(mysql_users, mysql_logs)
        return

    sconn = _get_local_cache_conn()
    scur = sconn.cursor()
    scur.execute("SELECT * FROM users ORDER BY id ASC")
    users = [dict(r) for r in scur.fetchall()]
    scur.execute("SELECT * FROM login_logs ORDER BY id ASC")
    logs = [dict(r) for r in scur.fetchall()]
    sconn.close()
    _export_mysql_sql_dump(users, logs)


def _record_login_log(email: str, status: str, client_ip: str, now_str: str):
    """Ghi nhật ký đăng nhập vào MySQL (và đồng bộ cache + file .sql)."""
    _MySQLAdapter.execute(
        "INSERT INTO `login_logs` (`email`, `status`, `ip_address`, `created_at`) VALUES (%s, %s, %s, %s)",
        (email, status, client_ip, now_str),
    )
    try:
        sconn = _get_local_cache_conn()
        sconn.execute(
            "INSERT INTO login_logs (email, status, ip_address, created_at) VALUES (?, ?, ?, ?)",
            (email, status, client_ip, now_str),
        )
        sconn.commit()
        sconn.close()
    except Exception:
        pass
    _sync_sql_dump()


# Tự động khởi tạo MySQL DB khi import
init_user_db()


# ---------------------------------------------------------------------------
# QUẢN LÝ MÃ OTP XÁC MINH QUYỀN SỞ HỮU EMAIL (CHỐNG LỖ HỔNG RESET PASSWORD)
# ---------------------------------------------------------------------------
_RESET_OTP_STORE: Dict[str, Dict[str, Any]] = {}
OTP_EXPIRY_SECONDS = 300       # Mã OTP hiệu lực trong 5 phút
REQUEST_COOLDOWN_SECONDS = 30  # Chờ 30s giữa các lần gửi lại OTP
MAX_OTP_ATTEMPTS = 3          # Tối đa 3 lần thử sai trước khi hủy mã


def _send_email_otp(to_email: str, otp_code: str) -> Tuple[bool, str]:
    """
    Gửi email chứa mã xác thực OTP 6 chữ số đến địa chỉ email người dùng.
    Hỗ trợ SMTP cấu hình qua biến môi trường (SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS).
    Nếu không có SMTP, hiển thị mã kiểm thử an toàn phục vụ việc demo/bảo vệ đồ án.
    """
    import smtplib
    from email.mime.text import MIMEText
    from email.header import Header

    smtp_host = os.environ.get("SMTP_HOST", "")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ.get("SMTP_USER", "")
    smtp_pass = os.environ.get("SMTP_PASS", "")

    if smtp_host and smtp_user and smtp_pass:
        try:
            subject = "[Mekong AI] Mã xác minh đặt lại mật khẩu"
            body = (
                f"Xin chào,\n\n"
                f"Bạn (hoặc ai đó) vừa yêu cầu đặt lại mật khẩu cho tài khoản {to_email}.\n"
                f"Mã xác thực OTP của bạn là: {otp_code}\n\n"
                f"Mã này có hiệu lực trong vòng 5 phút (300 giây). Vui lòng không chia sẻ mã này cho bất kỳ ai.\n"
                f"Nếu không phải bạn yêu cầu, vui lòng bỏ qua email này.\n\n"
                f"Trân trọng,\nĐội ngũ Mekong AI"
            )
            msg = MIMEText(body, "plain", "utf-8")
            msg["Subject"] = Header(subject, "utf-8")
            msg["From"] = smtp_user
            msg["To"] = to_email

            with smtplib.SMTP(smtp_host, smtp_port, timeout=5) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.sendmail(smtp_user, [to_email], msg.as_string())
            return True, "Đã gửi mã xác minh OTP đến hòm thư email của bạn."
        except Exception as e:
            return True, f"Hệ thống đã tạo mã OTP (Lỗi gửi SMTP: {str(e)}). [Mã kiểm thử: {otp_code}]"

    return True, f"Mã xác minh OTP đã được tạo cho {to_email}. [Mã kiểm thử: {otp_code}]"


# ---------------------------------------------------------------------------
# CƠ CHẾ PHÒNG THỦ BRUTE-FORCE (GIỚI HẠN 5 LẦN ĐĂNG NHẬP SAI LIÊN TIẾP)
# ---------------------------------------------------------------------------
MAX_FAILED_ATTEMPTS = 5         # Tối đa 5 lần đăng nhập sai liên tiếp
LOCKOUT_WINDOW_MINUTES = 15     # Khóa tạm thời 15 phút (900 giây)
_FAILED_LOGIN_TRACKER: Dict[str, Dict[str, Any]] = {}


# ──────────────────────────────────────────────────────────────────────────────
# 6. LỚP NGHIỆP VỤ XÁC THỰC & QUẢN LÝ TÀI KHOẢN TRÊN MYSQL
# ──────────────────────────────────────────────────────────────────────────────
class UserManager:
    """Lớp xử lý nghiệp vụ xác thực và quản trị người dùng trên MySQL."""

    @staticmethod
    def _find_user_by_email(clean_email: str) -> Optional[Dict[str, Any]]:
        ok, row = _MySQLAdapter.execute(
            "SELECT * FROM `users` WHERE LOWER(`email`) = %s LIMIT 1",
            (clean_email,),
            fetch="one",
        )
        if ok and row:
            return dict(row)

        sconn = _get_local_cache_conn()
        scur = sconn.cursor()
        scur.execute("SELECT * FROM users WHERE LOWER(email) = ?", (clean_email,))
        srow = scur.fetchone()
        sconn.close()
        return dict(srow) if srow else None

    @classmethod
    def check_brute_force(cls, clean_email: str) -> Tuple[bool, Optional[str]]:
        """
        Kiểm tra tài khoản có đang bị khóa tạm thời do nhập sai quá 5 lần hay không.
        Kiểm tra bộ nhớ cache và đối chiếu lịch sử trong login_logs.
        """
        now = datetime.datetime.now()

        # 1. Kiểm tra trong bộ nhớ in-memory
        if clean_email in _FAILED_LOGIN_TRACKER:
            info = _FAILED_LOGIN_TRACKER[clean_email]
            locked_until = info.get("locked_until")
            if locked_until and now < locked_until:
                remaining_sec = int((locked_until - now).total_seconds())
                rem_min = (remaining_sec // 60) + 1
                return True, (
                    f"Tài khoản '{clean_email}' đang bị tạm khóa an toàn do nhập sai mật khẩu quá {MAX_FAILED_ATTEMPTS} lần liên tiếp! "
                    f"Vui lòng thử lại sau khoảng {rem_min} phút (hoặc dùng 'Quên mật khẩu' để xác minh lại qua OTP)."
                )
            elif locked_until and now >= locked_until:
                del _FAILED_LOGIN_TRACKER[clean_email]

        # 2. Đối chiếu trong bảng login_logs đề phòng trường hợp restart ứng dụng
        try:
            recent_logs = []
            ok_logs, rows = _MySQLAdapter.execute(
                "SELECT status, created_at FROM `login_logs` WHERE LOWER(`email`) = %s ORDER BY `id` DESC LIMIT 5",
                (clean_email,),
                fetch="all",
            )
            if ok_logs and isinstance(rows, list):
                recent_logs = rows
            else:
                sconn = _get_local_cache_conn()
                scur = sconn.cursor()
                scur.execute(
                    "SELECT status, created_at FROM login_logs WHERE LOWER(email) = ? ORDER BY id DESC LIMIT 5",
                    (clean_email,),
                )
                recent_logs = [dict(r) for r in scur.fetchall()]
                sconn.close()

            if len(recent_logs) >= MAX_FAILED_ATTEMPTS:
                all_failed = all(
                    ("Thất bại" in r.get("status", "") or "FAILED" in r.get("status", ""))
                    for r in recent_logs
                )
                if all_failed:
                    latest_str = str(recent_logs[0].get("created_at", ""))
                    try:
                        latest_time = datetime.datetime.strptime(latest_str[:19], "%Y-%m-%d %H:%M:%S")
                        elapsed_min = (now - latest_time).total_seconds() / 60.0
                        if elapsed_min < LOCKOUT_WINDOW_MINUTES:
                            remaining_min = int(LOCKOUT_WINDOW_MINUTES - elapsed_min) + 1
                            _FAILED_LOGIN_TRACKER[clean_email] = {
                                "failed_count": MAX_FAILED_ATTEMPTS,
                                "locked_until": now + datetime.timedelta(minutes=remaining_min),
                            }
                            return True, (
                                f"Tài khoản '{clean_email}' đang bị tạm khóa an toàn do nhập sai mật khẩu quá {MAX_FAILED_ATTEMPTS} lần liên tiếp! "
                                f"Vui lòng thử lại sau khoảng {remaining_min} phút (hoặc dùng 'Quên mật khẩu' để đặt lại qua OTP)."
                            )
                    except Exception:
                        pass
        except Exception:
            pass

        return False, None

    @classmethod
    def _handle_failed_attempt(cls, clean_email: str) -> str:
        """
        Ghi nhận lần đăng nhập sai, tính toán số lần còn lại hoặc kích hoạt khóa tạm thời 15 phút.
        """
        now = datetime.datetime.now()
        info = _FAILED_LOGIN_TRACKER.get(clean_email, {"failed_count": 0, "locked_until": None})
        new_count = info["failed_count"] + 1

        if new_count >= MAX_FAILED_ATTEMPTS:
            locked_until = now + datetime.timedelta(minutes=LOCKOUT_WINDOW_MINUTES)
            _FAILED_LOGIN_TRACKER[clean_email] = {
                "failed_count": new_count,
                "locked_until": locked_until,
            }
            return (
                f"Bạn đã nhập sai mật khẩu {MAX_FAILED_ATTEMPTS} lần liên tiếp! "
                f"Tài khoản '{clean_email}' đã bị tạm khóa an toàn trong 15 phút. "
                f"Vui lòng chờ hoặc dùng chức năng 'Quên mật khẩu' để xác minh lại quyền sở hữu qua OTP."
            )
        else:
            _FAILED_LOGIN_TRACKER[clean_email] = {
                "failed_count": new_count,
                "locked_until": None,
            }
            left = MAX_FAILED_ATTEMPTS - new_count
            return f"Mật khẩu không chính xác. Bạn còn {left} lần thử trước khi tài khoản bị tạm khóa 15 phút!"

    @classmethod
    def unlock_brute_force(cls, clean_email: str) -> bool:
        """Mở khóa cưỡng bức nếu tài khoản đang bị khóa tạm thời do brute-force."""
        clean_email = clean_email.strip().lower()
        if clean_email in _FAILED_LOGIN_TRACKER:
            del _FAILED_LOGIN_TRACKER[clean_email]
            return True
        return False

    @staticmethod
    def authenticate(email: str, password: str, client_ip: str = "127.0.0.1") -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Xác thực đăng nhập tài khoản Gmail trên MySQL."""
        clean_email = email.strip().lower()
        if not clean_email or not password:
            return False, "Vui lòng nhập đầy đủ địa chỉ Gmail và mật khẩu.", None

        if not is_valid_email(clean_email):
            return False, "Địa chỉ email không đúng định dạng. Vui lòng nhập đúng địa chỉ Gmail của bạn.", None

        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # 1. Kiểm tra Brute-Force (Tạm khóa nếu sai liên tiếp quá 5 lần)
        is_locked, lock_msg = UserManager.check_brute_force(clean_email)
        if is_locked:
            _record_login_log(clean_email, "Thất bại: Bị chặn do Brute-force", client_ip, now_str)
            return False, lock_msg, None

        user_row = UserManager._find_user_by_email(clean_email)

        if not user_row:
            _record_login_log(clean_email, "Thất bại: Chưa có tài khoản", client_ip, now_str)
            return (
                False,
                f"Tài khoản Gmail '{clean_email}' chưa được đăng ký. Vui lòng chọn 'Đăng ký ngay' bên dưới hoặc Đăng nhập với Google.",
                None,
            )

        if int(user_row.get("is_active", 1)) != 1:
            _record_login_log(clean_email, "Thất bại: Tài khoản bị khóa quản trị", client_ip, now_str)
            return False, "Tài khoản hiện đang tạm khóa. Vui lòng liên hệ hỗ trợ.", None

        # 2. Xác thực mật khẩu
        if not verify_password(user_row["password_hash"], user_row["salt"], password):
            fail_msg = UserManager._handle_failed_attempt(clean_email)
            _record_login_log(clean_email, "Thất bại: Sai mật khẩu", client_ip, now_str)
            return False, fail_msg, None

        # 3. Đăng nhập thành công -> Xóa bộ đếm brute-force
        UserManager.unlock_brute_force(clean_email)

        # Cập nhật thời điểm đăng nhập cuối trên MySQL
        _MySQLAdapter.execute(
            "UPDATE `users` SET `last_login` = %s WHERE `id` = %s",
            (now_str, user_row["id"]),
        )
        try:
            sconn = _get_local_cache_conn()
            sconn.execute("UPDATE users SET last_login = ? WHERE id = ?", (now_str, user_row["id"]))
            sconn.commit()
            sconn.close()
        except Exception:
            pass

        _record_login_log(clean_email, "Thành công (MySQL)", client_ip, now_str)

        user_data = {
            "id": user_row["id"],
            "email": user_row["email"],
            "full_name": user_row["full_name"],
            "role": user_row.get("role", "user"),
            "auth_provider": user_row.get("auth_provider", "local"),
            "created_at": str(user_row.get("created_at", now_str)),
            "last_login": now_str,
        }
        return True, "Đăng nhập thành công!", user_data

    @staticmethod
    def register(email: str, password: str, full_name: str = "", role: str = "user") -> Tuple[bool, str]:
        """Đăng ký tài khoản người dùng mới vào MySQL."""
        clean_email = email.strip().lower()

        if not is_valid_email(clean_email):
            return False, "Địa chỉ email không hợp lệ. Vui lòng nhập địa chỉ Gmail thực tế (VD: tenban@gmail.com)."

        if len(password) < 6:
            return False, "Mật khẩu phải có độ dài từ 6 ký tự trở lên."

        clean_name = full_name.strip() or clean_email.split("@")[0].replace(".", " ").title()

        if UserManager._find_user_by_email(clean_email):
            return False, f"Tài khoản Gmail '{clean_email}' đã được đăng ký trước đó. Bạn có thể đăng nhập ngay."

        pwd_hash, salt = hash_password(password)
        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Lưu vào MySQL (chỉ lưu mật khẩu đã băm PBKDF2-HMAC-SHA256, không lưu mật khẩu thô)
        _MySQLAdapter.execute(
            """
            INSERT INTO `users`
            (`email`, `password_hash`, `salt`, `full_name`, `role`, `auth_provider`, `is_active`, `created_at`, `last_login`)
            VALUES (%s, %s, %s, %s, %s, 'local', 1, %s, %s)
            """,
            (clean_email, pwd_hash, salt, clean_name, role, now_str, now_str),
        )

        # Đồng bộ cache cục bộ
        try:
            sconn = _get_local_cache_conn()
            sconn.execute(
                """
                INSERT OR IGNORE INTO users
                (email, password_hash, salt, full_name, role, auth_provider, is_active, created_at, last_login)
                VALUES (?, ?, ?, ?, ?, 'local', 1, ?, ?)
                """,
                (clean_email, pwd_hash, salt, clean_name, role, now_str, now_str),
            )
            sconn.commit()
            sconn.close()
        except Exception:
            pass

        _sync_sql_dump()
        return True, f"Đăng ký thành công tài khoản Gmail: {clean_email}!"

    @staticmethod
    def google_quick_login(google_email: str, google_name: str = "") -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Đăng nhập trực tiếp bằng Google với tài khoản Gmail thật và lưu vào MySQL."""
        clean_email = google_email.strip().lower()
        if not is_valid_email(clean_email):
            return False, "Địa chỉ Gmail Google không đúng định dạng.", None

        if not clean_email.endswith("@gmail.com"):
            return False, "Vui lòng nhập địa chỉ hộp thư kết thúc bằng @gmail.com.", None

        display_name = google_name.strip() or clean_email.split("@")[0].replace(".", " ").title()
        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        user_row = UserManager._find_user_by_email(clean_email)

        if not user_row:
            random_secret = secrets.token_hex(32)
            pwd_hash, salt = hash_password(random_secret)

            ok_ins, new_id = _MySQLAdapter.execute(
                """
                INSERT INTO `users`
                (`email`, `password_hash`, `salt`, `full_name`, `role`, `auth_provider`, `is_active`, `created_at`, `last_login`)
                VALUES (%s, %s, %s, %s, 'user', 'google', 1, %s, %s)
                """,
                (clean_email, pwd_hash, salt, display_name, now_str, now_str),
            )
            user_id = int(new_id) if (ok_ins and new_id) else 1

            try:
                sconn = _get_local_cache_conn()
                scur = sconn.cursor()
                scur.execute(
                    """
                    INSERT OR IGNORE INTO users
                    (email, password_hash, salt, full_name, role, auth_provider, is_active, created_at, last_login)
                    VALUES (?, ?, ?, ?, 'user', 'google', 1, ?, ?)
                    """,
                    (clean_email, pwd_hash, salt, display_name, now_str, now_str),
                )
                sconn.commit()
                if not (ok_ins and new_id):
                    user_id = scur.lastrowid or 1
                sconn.close()
            except Exception:
                pass
        else:
            user_id = int(user_row["id"])
            display_name = user_row["full_name"]
            _MySQLAdapter.execute("UPDATE `users` SET `last_login` = %s WHERE `id` = %s", (now_str, user_id))
            try:
                sconn = _get_local_cache_conn()
                sconn.execute("UPDATE users SET last_login = ? WHERE id = ?", (now_str, user_id))
                sconn.commit()
                sconn.close()
            except Exception:
                pass

        _record_login_log(clean_email, "Thành công (Google - MySQL)", "127.0.0.1", now_str)

        user_data = {
            "id": user_id,
            "email": clean_email,
            "full_name": display_name,
            "role": user_row.get("role", "user") if user_row else "user",
            "auth_provider": "google",
            "last_login": now_str,
        }
        return True, f"Chào mừng bạn {display_name} đăng nhập bằng Google!", user_data

    # ──────────────────────────────────────────────────────────────────────────
    # CÁC PHƯƠNG THỨC TRA CỨU & SOÁT DỮ LIỆU ĐĂNG NHẬP TRÊN MYSQL
    # ──────────────────────────────────────────────────────────────────────────
    @staticmethod
    def get_all_users(search_keyword: str = "", filter_role: str = "all", filter_status: str = "all") -> List[Dict[str, Any]]:
        """Lấy danh sách tài khoản người dùng từ MySQL."""
        ok, rows = _MySQLAdapter.execute("SELECT * FROM `users` ORDER BY `id` DESC", fetch="all")
        if not (ok and isinstance(rows, list)):
            sconn = _get_local_cache_conn()
            scur = sconn.cursor()
            scur.execute("SELECT * FROM users ORDER BY id DESC")
            rows = [dict(r) for r in scur.fetchall()]
            sconn.close()

        result = []
        kw = (search_keyword or "").strip().lower()
        for r in rows:
            u = dict(r)
            u.setdefault("role", "user")
            u.setdefault("auth_provider", "local")
            u["created_at"] = str(u.get("created_at") or "")
            u["last_login"] = str(u.get("last_login") or "") if u.get("last_login") else None
            if kw and kw not in u["email"].lower() and kw not in u["full_name"].lower():
                continue
            if filter_role != "all" and u["role"] != filter_role:
                continue
            if filter_status == "active" and int(u.get("is_active", 1)) != 1:
                continue
            if filter_status == "blocked" and int(u.get("is_active", 1)) == 1:
                continue
            result.append(u)
        return result

    @staticmethod
    def get_login_logs(limit: int = 50) -> List[Dict[str, Any]]:
        """Lấy lịch sử đăng nhập từ MySQL để soát dữ liệu."""
        ok, rows = _MySQLAdapter.execute(
            f"SELECT * FROM `login_logs` ORDER BY `id` DESC LIMIT {int(limit)}",
            fetch="all",
        )
        if ok and isinstance(rows, list):
            return [dict(r) for r in rows]

        sconn = _get_local_cache_conn()
        scur = sconn.cursor()
        scur.execute("SELECT * FROM login_logs ORDER BY id DESC LIMIT ?", (int(limit),))
        rows = [dict(r) for r in scur.fetchall()]
        sconn.close()
        return rows

    @staticmethod
    def get_system_stats() -> Dict[str, int]:
        """Thống kê số lượng tài khoản trên MySQL."""
        users = UserManager.get_all_users()
        total = len(users)
        admins = sum(1 for u in users if u.get("role") == "admin")
        active = sum(1 for u in users if int(u.get("is_active", 1)) == 1)
        return {
            "total_users": total,
            "admin_count": admins,
            "user_count": total - admins,
            "active_count": active,
            "blocked_count": total - active,
        }

    @staticmethod
    def toggle_user_status(user_id: int) -> Tuple[bool, str]:
        """Khóa hoặc mở khóa tài khoản trên MySQL."""
        users = UserManager.get_all_users()
        target = next((u for u in users if int(u["id"]) == int(user_id)), None)
        if not target:
            return False, "Không tìm thấy tài khoản."
        new_status = 0 if int(target.get("is_active", 1)) == 1 else 1
        if new_status == 1:
            UserManager.unlock_brute_force(target["email"])
        _MySQLAdapter.execute("UPDATE `users` SET `is_active` = %s WHERE `id` = %s", (new_status, int(user_id)))
        try:
            sconn = _get_local_cache_conn()
            sconn.execute(
                "UPDATE users SET is_active = ? WHERE id = ? OR LOWER(email) = ?",
                (new_status, int(user_id), target["email"].lower())
            )
            sconn.commit()
            sconn.close()
        except Exception:
            pass
        _sync_sql_dump()
        return True, ("Đã mở khóa tài khoản." if new_status == 1 else "Đã khóa tài khoản.")

    @staticmethod
    def update_user_role(user_id: int, new_role: str) -> Tuple[bool, str]:
        """Cập nhật vai trò tài khoản trên MySQL."""
        users = UserManager.get_all_users()
        target = next((u for u in users if int(u["id"]) == int(user_id)), None)
        user_email = target.get("email") if target else None

        _MySQLAdapter.execute("UPDATE `users` SET `role` = %s WHERE `id` = %s", (new_role, int(user_id)))
        try:
            sconn = _get_local_cache_conn()
            if user_email:
                sconn.execute("UPDATE users SET role = ? WHERE id = ? OR LOWER(email) = ?", (new_role, int(user_id), user_email.lower()))
            else:
                sconn.execute("UPDATE users SET role = ? WHERE id = ?", (new_role, int(user_id)))
            sconn.commit()
            sconn.close()
        except Exception:
            pass
        _sync_sql_dump()
        return True, f"Đã cập nhật quyền thành '{new_role}'."

    @staticmethod
    def reset_password(user_id: int, new_password: str) -> Tuple[bool, str]:
        """Đặt lại mật khẩu mới cho tài khoản (dành cho Quản trị viên trong admin_view)."""
        if len(new_password) < 6:
            return False, "Mật khẩu phải từ 6 ký tự trở lên."
        users = UserManager.get_all_users()
        target = next((u for u in users if int(u["id"]) == int(user_id)), None)
        user_email = target.get("email") if target else None

        pwd_hash, salt = hash_password(new_password)
        _MySQLAdapter.execute(
            "UPDATE `users` SET `password_hash` = %s, `salt` = %s WHERE `id` = %s",
            (pwd_hash, salt, int(user_id)),
        )
        try:
            sconn = _get_local_cache_conn()
            if user_email:
                sconn.execute(
                    "UPDATE users SET password_hash = ?, salt = ? WHERE id = ? OR LOWER(email) = ?",
                    (pwd_hash, salt, int(user_id), user_email.lower())
                )
            else:
                sconn.execute("UPDATE users SET password_hash = ?, salt = ? WHERE id = ?", (pwd_hash, salt, int(user_id)))
            sconn.commit()
            sconn.close()
        except Exception:
            pass
        _sync_sql_dump()
        return True, "Đã cập nhật mật khẩu mới thành công."

    @classmethod
    def request_password_reset_otp(cls, email: str) -> Tuple[bool, str, Optional[str]]:
        """
        Khởi tạo yêu cầu đặt lại mật khẩu và gửi OTP xác minh quyền sở hữu email.
        - Kiểm tra định dạng email và kiểm tra tài khoản có tồn tại.
        - Chống spam: Giới hạn tần suất gửi lại (cooldown 30s).
        - Sinh mã OTP 6 chữ số ngẫu nhiên an toàn bằng thư viện secrets.
        - Lưu hash của OTP kèm thời gian hết hạn (5 phút).
        """
        clean_email = email.strip().lower()
        if not clean_email or not is_valid_email(clean_email):
            return False, "Địa chỉ email không hợp lệ. Vui lòng nhập đúng địa chỉ Gmail của bạn.", None

        user = cls._find_user_by_email(clean_email)
        if not user:
            return False, f"Không tìm thấy tài khoản nào gắn với email '{clean_email}'.", None

        now = datetime.datetime.now()
        # Chống spam yêu cầu OTP
        if clean_email in _RESET_OTP_STORE:
            prev = _RESET_OTP_STORE[clean_email]
            elapsed = (now - prev["created_at"]).total_seconds()
            if elapsed < REQUEST_COOLDOWN_SECONDS:
                remaining = int(REQUEST_COOLDOWN_SECONDS - elapsed)
                return False, f"Vui lòng chờ {remaining} giây trước khi yêu cầu gửi lại mã OTP mới.", None

        # Sinh mã OTP 6 chữ số ngẫu nhiên
        otp_code = "".join(secrets.choice("0123456789") for _ in range(6))
        salt = secrets.token_hex(8)
        otp_hash = hashlib.sha256((salt + otp_code).encode("utf-8")).hexdigest()

        _RESET_OTP_STORE[clean_email] = {
            "otp_hash": otp_hash,
            "salt": salt,
            "created_at": now,
            "expires_at": now + datetime.timedelta(seconds=OTP_EXPIRY_SECONDS),
            "attempts": 0,
            "verified": False,
        }

        # Gửi email qua SMTP hoặc tạo thông báo kiểm thử
        ok_mail, mail_msg = _send_email_otp(clean_email, otp_code)
        display_msg = f"Đã gửi mã xác minh OTP (hiệu lực 5 phút) đến hòm thư {clean_email}."
        if "[Mã kiểm thử:" in mail_msg:
            display_msg += f" {mail_msg[mail_msg.find('['):]}"
        return True, display_msg, otp_code

    @classmethod
    def verify_password_reset_otp(cls, email: str, otp_code: str) -> Tuple[bool, str]:
        """
        Xác minh mã OTP để chứng minh quyền sở hữu email:
        - Kiểm tra xem OTP có tồn tại không và đã hết hạn chưa.
        - Giới hạn số lần thử (tối đa 3 lần).
        """
        clean_email = email.strip().lower()
        clean_otp = otp_code.strip()

        if clean_email not in _RESET_OTP_STORE:
            return False, "Chưa có mã OTP nào được yêu cầu cho email này, hoặc mã đã hết hạn. Vui lòng bấm 'Gửi mã OTP'."

        record = _RESET_OTP_STORE[clean_email]
        now = datetime.datetime.now()

        if now > record["expires_at"]:
            del _RESET_OTP_STORE[clean_email]
            return False, "Mã OTP đã hết hiệu lực (quá 5 phút). Vui lòng yêu cầu mã OTP mới."

        if record["attempts"] >= MAX_OTP_ATTEMPTS:
            del _RESET_OTP_STORE[clean_email]
            return False, "Bạn đã nhập sai mã OTP quá 3 lần. Mã OTP đã bị hủy để đảm bảo an toàn. Vui lòng bấm 'Gửi mã OTP' lại."

        computed = hashlib.sha256((record["salt"] + clean_otp).encode("utf-8")).hexdigest()
        if computed != record["otp_hash"]:
            record["attempts"] += 1
            left = MAX_OTP_ATTEMPTS - record["attempts"]
            return False, f"Mã OTP không chính xác! Bạn còn {left} lần thử."

        record["verified"] = True
        return True, "Xác minh quyền sở hữu email thành công!"

    @classmethod
    def reset_password_by_email(cls, email: str, new_password: str, otp_code: Optional[str] = None) -> Tuple[bool, str]:
        """
        Đặt lại mật khẩu dựa trên địa chỉ email - BẮT BUỘC có bước xác minh quyền sở hữu email.
        Khắc phục hoàn toàn lỗ hổng bảo mật: Không cho phép đổi mật khẩu nếu không có mã OTP hợp lệ.
        """
        clean_email = email.strip().lower()
        if not clean_email or not is_valid_email(clean_email):
            return False, "Địa chỉ email không hợp lệ."

        user = cls._find_user_by_email(clean_email)
        if not user:
            return False, f"Không tìm thấy tài khoản gắn với email '{clean_email}'."

        # BẮT BUỘC: Kiểm tra quyền sở hữu email qua OTP
        if not otp_code or not otp_code.strip():
            return False, "Từ chối thực thi: Bắt buộc phải nhập mã xác thực OTP được gửi về email để chứng minh quyền sở hữu!"

        # Xác thực OTP
        record = _RESET_OTP_STORE.get(clean_email)
        if not record or not record.get("verified"):
            ok_otp, msg_otp = cls.verify_password_reset_otp(clean_email, otp_code)
            if not ok_otp:
                return False, f"Xác minh quyền sở hữu email thất bại: {msg_otp}"

        # Kiểm tra độ dài mật khẩu mới
        if len(new_password) < 6:
            return False, "Mật khẩu mới phải từ 6 ký tự trở lên."

        # Băm mật khẩu an toàn
        pwd_hash, salt = hash_password(new_password)

        # Cập nhật MySQL
        _MySQLAdapter.execute(
            "UPDATE `users` SET `password_hash` = %s, `salt` = %s WHERE `id` = %s",
            (pwd_hash, salt, int(user["id"])),
        )

        # Cập nhật SQLite cache
        try:
            sconn = _get_local_cache_conn()
            sconn.execute(
                "UPDATE users SET password_hash = ?, salt = ? WHERE id = ?",
                (pwd_hash, salt, int(user["id"]))
            )
            sconn.commit()
            sconn.close()
        except Exception:
            pass

        # Hủy OTP ngay sau khi đổi thành công để chống Replay Attack
        if clean_email in _RESET_OTP_STORE:
            del _RESET_OTP_STORE[clean_email]
        UserManager.unlock_brute_force(clean_email)

        # Ghi log sự kiện
        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        _record_login_log(clean_email, "Đổi mật khẩu thành công (Đã xác minh OTP)", "127.0.0.1", now_str)

        _sync_sql_dump()
        return True, "Đã xác minh quyền sở hữu email và đặt lại mật khẩu mới thành công! Bạn có thể đăng nhập ngay."

    @staticmethod
    def delete_user(user_id: int) -> Tuple[bool, str]:
        """Xóa tài khoản khỏi MySQL và SQLite cache đồng bộ."""
        users = UserManager.get_all_users()
        target = next((u for u in users if int(u["id"]) == int(user_id)), None)
        user_email = target.get("email") if target else None

        _MySQLAdapter.execute("DELETE FROM `users` WHERE `id` = %s", (int(user_id),))
        if user_email:
            _MySQLAdapter.execute("DELETE FROM `users` WHERE LOWER(`email`) = %s", (user_email.lower(),))
        try:
            sconn = _get_local_cache_conn()
            if user_email:
                sconn.execute("DELETE FROM users WHERE id = ? OR LOWER(email) = ?", (int(user_id), user_email.lower()))
            else:
                sconn.execute("DELETE FROM users WHERE id = ?", (int(user_id),))
            sconn.commit()
            sconn.close()
        except Exception:
            pass
        _sync_sql_dump()
        return True, "Đã xóa tài khoản."
