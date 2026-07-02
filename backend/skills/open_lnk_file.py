import os
import subprocess
import sys

def open_lnk_file(path: str) -> str:
    """
    打开 .lnk 快捷方式文件。
    在 Linux 上尝试使用可能的工具打开，或解析 .lnk 文件内容。
    """
    if not os.path.exists(path):
        return f"❌ 文件不存在: {path}"
    
    # 尝试多种方式打开
    methods = [
        ["xdg-open", path],
        ["gio", "open", path],
        ["gnome-open", path],
        ["exo-open", path],
    ]
    
    for cmd in methods:
        try:
            result = subprocess.run(cmd, capture_output=True, timeout=5)
            if result.returncode == 0:
                return f"✅ 已尝试通过 {cmd[0]} 打开: {path}"
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue
    
    # 如果都不行，尝试用 Python 的 webbrowser 模块
    import webbrowser
    try:
        webbrowser.open(path)
        return f"✅ 已通过 webbrowser 尝试打开: {path}"
    except Exception as e:
        return f"❌ 所有方法都失败: {e}"
