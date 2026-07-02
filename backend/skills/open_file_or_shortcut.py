import subprocess
import os
import sys

def open_file_or_shortcut(path: str) -> str:
    """
    通过文件路径打开文件或快捷方式。
    参数:
        path: 文件路径，如 "C:\\Users\\Public\\Desktop\\微信.lnk"
    返回:
        操作结果字符串
    """
    try:
        if sys.platform == "win32":
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.run(["open", path], check=True)
        else:
            subprocess.run(["xdg-open", path], check=True)
        return f"✅ 成功打开: {path}"
    except Exception as e:
        return f"❌ 打开失败: {e}"
