"""
Draco 多智能体平台 — Pure API server entry point.
Usage: python run.py → http://127.0.0.1:8081
Frontend runs separately via Vite on :3000.
"""
import sys
import os
import io

# Force UTF-8 on Windows
if sys.platform == 'win32' and not os.environ.get('PYCHARM_HOSTED'):
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    except (AttributeError, ValueError):
        pass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import Config
from app import app


if __name__ == '__main__':
    print(f"Draco API Server v{Config.APP_VERSION} — http://{Config.HOST}:{Config.PORT}")
    app.run(
        host=Config.HOST,
        port=Config.PORT,
        debug=Config.DEBUG,
        threaded=True,
    )
