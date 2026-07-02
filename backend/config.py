"""
Draco 多智能体平台 — Configuration management
.env defaults + per-user database config (v2: no more user_config.json).
"""
import os
import sys
import json


def _load_dotenv():
    """Load .env file into os.environ. Does NOT override existing env vars."""
    search_dirs = []
    if getattr(sys, 'frozen', False):
        search_dirs.append(os.path.dirname(sys.executable))
    # backend/ is the app dir (config.py lives here)
    search_dirs.append(os.path.dirname(os.path.abspath(__file__)))

    for d in search_dirs:
        env_path = os.path.join(d, '.env')
        if not os.path.isfile(env_path):
            continue
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#') or '=' not in line:
                    continue
                key, _, value = line.partition('=')
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = value


_load_dotenv()


def _get_app_dir():
    """backend/ directory (where config.py lives)."""
    if getattr(sys, 'frozen', False):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


def _get_data_dir():
    app_dir = _get_app_dir()
    data_dir = os.path.join(app_dir, 'data')
    os.makedirs(data_dir, exist_ok=True)
    return data_dir


# Legacy: kept for backward compatibility with modules that import these
def load_user_config():
    """v2: user config is now stored in DB per-user. Returns empty dict for backward compat."""
    return {}


def save_user_config(config_dict):
    """v2: user config is now stored in DB per-user. No-op for backward compat."""
    pass


class Config:
    # Server
    HOST = os.getenv('HOST', '127.0.0.1')
    PORT = int(os.getenv('PORT', '8081'))
    DEBUG = os.getenv('DEBUG', 'false').lower() == 'true'

    # Paths
    APP_DIR = _get_app_dir()
    DATA_DIR = _get_data_dir()
    WORKSPACE_DIR = os.path.join(APP_DIR, 'workspaces')

    # MySQL Database
    DB_HOST = os.getenv('DB_HOST', '127.0.0.1')
    DB_PORT = int(os.getenv('DB_PORT', '3306'))
    DB_USER = os.getenv('DB_USER', 'user')
    DB_PASSWORD = os.getenv('DB_PASSWORD', '')
    DB_NAME = os.getenv('DB_NAME', 'draco-app')

    # LLM defaults (from .env, overridable by per-user DB config)
    LLM_API_KEY = os.getenv('LLM_API_KEY', '')
    LLM_BASE_URL = os.getenv('LLM_BASE_URL', 'https://api.deepseek.com/v1')
    LLM_MODEL = os.getenv('LLM_MODEL', 'deepseek-v4-flash')
    LLM_MAX_TOKENS = int(os.getenv('LLM_MAX_TOKENS', '4096'))
    LLM_TEMPERATURE = float(os.getenv('LLM_TEMPERATURE', '0.3'))
    LLM_TIMEOUT = int(os.getenv('LLM_TIMEOUT', '120'))

    # Planner (Kimi)
    KIMI_API_KEY = os.getenv('KIMI_API_KEY', '')
    KIMI_BASE_URL = os.getenv('KIMI_BASE_URL', 'https://api.moonshot.cn/v1')
    KIMI_MODEL = os.getenv('KIMI_MODEL', 'kimi-k2.6')

    # Application
    APP_NAME = 'Draco 多智能体平台'
    APP_VERSION = '2.0.0'
    MAX_AGENTS = int(os.getenv('MAX_AGENTS', '10'))

    @classmethod
    def llm_available(cls, user_id=None):
        cfg = Config.get_llm_effective_config(user_id)
        key = cfg.get('api_key', '')
        return bool(key and 'your_' not in key.lower())

    @classmethod
    def kimi_available(cls, user_id=None):
        cfg = Config.get_kimi_effective_config(user_id)
        key = cfg.get('api_key', '')
        return bool(key and 'your_' not in key.lower())

    @classmethod
    def get_kimi_effective_config(cls, user_id=None):
        """Kimi config: per-user DB > .env defaults."""
        cfg = {
            'api_key': cls.KIMI_API_KEY,
            'base_url': cls.KIMI_BASE_URL,
            'model': cls.KIMI_MODEL,
        }
        if user_id:
            try:
                from database import Database
                db_cfg = Database().get_user_llm_config(user_id)
                for k in cfg:
                    if db_cfg.get(f'kimi_{k}'):
                        cfg[k] = db_cfg[f'kimi_{k}']
            except Exception:
                pass
        return cfg

    @classmethod
    def get_llm_effective_config(cls, user_id=None):
        """Executor LLM config: per-user DB > .env defaults."""
        cfg = {
            'api_key': cls.LLM_API_KEY,
            'base_url': cls.LLM_BASE_URL,
            'model': cls.LLM_MODEL,
            'max_tokens': cls.LLM_MAX_TOKENS,
            'temperature': cls.LLM_TEMPERATURE,
            'timeout': cls.LLM_TIMEOUT,
        }
        if user_id:
            try:
                from database import Database
                db_cfg = Database().get_user_llm_config(user_id)
                for k in cfg:
                    if db_cfg.get(k):
                        val = db_cfg[k]
                        if k in ('max_tokens', 'timeout'):
                            cfg[k] = int(val)
                        elif k == 'temperature':
                            cfg[k] = float(val)
                        else:
                            cfg[k] = val
            except Exception:
                pass
        return cfg

    @classmethod
    def to_dict(cls):
        return {
            'appName': cls.APP_NAME,
            'version': cls.APP_VERSION,
            'llmAvailable': cls.llm_available(),
            'llmModel': Config.get_llm_effective_config()['model'],
            'kimiAvailable': cls.kimi_available(),
        }
