"""
Draco 多智能体平台 — MySQL database layer
Users (username + account + salted password), per-user LLM config, projects.
"""
import json
import uuid
import hashlib
import secrets
import threading
import pymysql
from pymysql.cursors import DictCursor


def _uid(prefix='id'):
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def _hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)
    h = hashlib.sha256((password + salt).encode()).hexdigest()
    return h, salt


class Database:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, db_path=None):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self, db_path=None):
        if self._initialized:
            return
        from config import Config
        self.host = Config.DB_HOST
        self.port = Config.DB_PORT
        self.user = Config.DB_USER
        self.password = Config.DB_PASSWORD
        self.db_name = Config.DB_NAME
        self._local = threading.local()
        self._init_db()
        self._initialized = True

    def _get_conn(self):
        conn = pymysql.connect(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            database=self.db_name,
            charset='utf8mb4',
            cursorclass=DictCursor,
            autocommit=True,
        )
        return conn

    def _init_db(self):
        conn = self._get_conn()
        try:
            with conn.cursor() as c:
                c.execute('''
                    CREATE TABLE IF NOT EXISTS users (
                        id VARCHAR(64) PRIMARY KEY,
                        username VARCHAR(100) NOT NULL,
                        account VARCHAR(100) NOT NULL UNIQUE,
                        password_hash VARCHAR(128) NOT NULL,
                        salt VARCHAR(64) NOT NULL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                ''')
                c.execute('''
                    CREATE TABLE IF NOT EXISTS user_llm_config (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        user_id VARCHAR(64) NOT NULL,
                        config_key VARCHAR(100) NOT NULL,
                        config_value TEXT NOT NULL,
                        FOREIGN KEY (user_id) REFERENCES users(id),
                        UNIQUE KEY uk_user_config (user_id, config_key)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                ''')
                c.execute('''
                    CREATE TABLE IF NOT EXISTS projects (
                        id VARCHAR(64) PRIMARY KEY,
                        user_id VARCHAR(64) NOT NULL,
                        goal TEXT NOT NULL,
                        agent_roles TEXT,
                        workspace_path TEXT,
                        status VARCHAR(50) DEFAULT 'pending',
                        manifest LONGTEXT,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (user_id) REFERENCES users(id)
                    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                ''')
        finally:
            conn.close()

    # ── User operations ──

    def register_user(self, username, account, password):
        conn = self._get_conn()
        try:
            with conn.cursor() as c:
                c.execute("SELECT id FROM users WHERE account = %s", (account,))
                if c.fetchone():
                    return None, '账号已存在'
                pwd_hash, salt = _hash_password(password)
                uid = _uid('user')
                c.execute(
                    "INSERT INTO users (id, username, account, password_hash, salt) VALUES (%s, %s, %s, %s, %s)",
                    (uid, username, account, pwd_hash, salt)
                )
                c.execute("SELECT * FROM users WHERE id = %s", (uid,))
                return c.fetchone(), None
        finally:
            conn.close()

    def login_user(self, account, password):
        conn = self._get_conn()
        try:
            with conn.cursor() as c:
                c.execute("SELECT * FROM users WHERE account = %s", (account,))
                user = c.fetchone()
                if not user:
                    return None, '账号不存在'
                h, _ = _hash_password(password, user['salt'])
                if h != user['password_hash']:
                    return None, '密码错误'
                return user, None
        finally:
            conn.close()

    # ── Per-user LLM config ──

    def get_user_llm_config(self, user_id):
        conn = self._get_conn()
        try:
            with conn.cursor() as c:
                c.execute(
                    "SELECT config_key, config_value FROM user_llm_config WHERE user_id = %s",
                    (user_id,)
                )
                rows = c.fetchall()
                return {r['config_key']: r['config_value'] for r in rows}
        finally:
            conn.close()

    def save_user_llm_config(self, user_id, config_dict):
        conn = self._get_conn()
        try:
            with conn.cursor() as c:
                for key, value in config_dict.items():
                    c.execute(
                        "INSERT INTO user_llm_config (user_id, config_key, config_value) VALUES (%s, %s, %s) "
                        "ON DUPLICATE KEY UPDATE config_value = %s",
                        (user_id, key, str(value), str(value))
                    )
        finally:
            conn.close()

    # ── Project operations ──

    def save_project(self, user_id, goal, agent_roles, workspace_path, status='completed', manifest=None):
        conn = self._get_conn()
        try:
            pid = _uid('proj')
            with conn.cursor() as c:
                c.execute(
                    "INSERT INTO projects (id, user_id, goal, agent_roles, workspace_path, status, manifest) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    (pid, user_id, goal, json.dumps(agent_roles, ensure_ascii=False),
                     workspace_path, status, json.dumps(manifest, ensure_ascii=False) if manifest else None)
                )
            return pid
        finally:
            conn.close()

    def get_project(self, project_id):
        conn = self._get_conn()
        try:
            with conn.cursor() as c:
                c.execute("SELECT * FROM projects WHERE id = %s", (project_id,))
                row = c.fetchone()
                if not row:
                    return None
                for key in ['agent_roles', 'manifest']:
                    if row.get(key):
                        try:
                            row[key] = json.loads(row[key])
                        except json.JSONDecodeError:
                            pass
                return row
        finally:
            conn.close()

    def get_projects_by_user(self, user_id):
        conn = self._get_conn()
        try:
            with conn.cursor() as c:
                c.execute(
                    "SELECT * FROM projects WHERE user_id = %s ORDER BY created_at DESC",
                    (user_id,)
                )
                rows = c.fetchall()
                return rows
        finally:
            conn.close()

    def close(self):
        pass
