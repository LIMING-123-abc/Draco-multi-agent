import os
import subprocess
import sys

def open_windows_shortcut(path):
    """
    在Windows系统上打开快捷方式或文件
    """
    if not os.path.exists(path):
        return f"❌ 文件不存在: {path}"
    
    try:
        if sys.platform == 'win32':
            os.startfile(path)
        else:
            # 尝试多种方式
            subprocess.run(['xdg-open', path], check=False)
            subprocess.run(['start', '', path], shell=True, check=False)
        return f"✅ 已打开: {path}"
    except Exception as e:
        return f"❌ 打开失败: {e}"
