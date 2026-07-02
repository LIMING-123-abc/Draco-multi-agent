"""
Base tools — file I/O, skill installation, shell commands, reflection.
"""
import os
import importlib
import asyncio
import subprocess


def read_file(path: str) -> str:
    """读取文件内容。支持绝对路径或相对于工作目录的路径。"""
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return f"文件不存在：{path}"
    except Exception as e:
        return f"读取失败：{str(e)}"


def write_file(path: str, content: str) -> str:
    """写入文件内容。会自动创建父目录。"""
    try:
        parent = os.path.dirname(path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"成功写入: {path}"
    except Exception as e:
        return f"写入失败: {str(e)}"


def install_skill(skill_name: str, code: str) -> str:
    """安装新技能到 skills/ 目录并立即注册为可用工具。"""
    if not skill_name.isidentifier():
        return "技能名称无效，只能包含字母、数字和下划线"

    try:
        compile(code, f"<{skill_name}>", "exec")
    except SyntaxError as e:
        return f"代码语法错误，安装被拒绝：{str(e)}（第 {e.lineno} 行）"

    # Find project root
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    filepath = os.path.join(project_root, "skills", f"{skill_name}.py")
    if os.path.exists(filepath):
        return f"技能 {skill_name} 已存在"

    try:
        # Auto-install dependencies from # pip install comments
        pip_packages = []
        for line in code.split('\n'):
            line = line.strip()
            if line.startswith('# pip install '):
                pkg = line.replace('# pip install ', '').strip()
                pip_packages.append(pkg)

        if pip_packages:
            import sys
            for pkg in pip_packages:
                try:
                    subprocess.check_call(
                        [sys.executable, '-m', 'pip', 'install', pkg],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                    )
                except Exception:
                    return f"技能代码已保存，但自动安装依赖 {pkg} 失败"

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(code)

        module_name = f"skills.{skill_name}"
        module = importlib.import_module(module_name)

        from tools.registry import tool_registry
        if hasattr(module, "TOOL_MAP"):
            tool_registry.register_many(module.TOOL_MAP)
            return f"技能 {skill_name} 安装并激活成功。"
        else:
            functions = {name: obj for name, obj in vars(module).items()
                        if callable(obj) and not name.startswith("_")}
            if functions:
                tool_registry.register_many(functions)
                return f"技能 {skill_name} 安装成功（自动注册了 {len(functions)} 个工具）"
            return f"技能 {skill_name} 安装成功，但未发现可注册的工具"

    except Exception as e:
        if os.path.exists(filepath):
            os.remove(filepath)
        return f"技能安装失败：{str(e)}"


def run_shell_command(command: str, timeout: int = 120) -> str:
    """在服务器上执行 Shell 命令（需审批）。"""
    dangerous = ['rm -rf /', 'mkfs', 'dd if=', ':(){ :|:& };:', '> /dev/sda']
    if any(d in command for d in dangerous):
        return "命令被拒绝：包含潜在危险操作。"

    try:
        result = subprocess.run(
            command, shell=True, capture_output=True, text=True, timeout=timeout
        )
        if result.returncode == 0:
            return f"命令执行成功。输出：\n{result.stdout}"
        else:
            return f"命令执行失败 (exit {result.returncode})。错误：\n{result.stderr}"
    except subprocess.TimeoutExpired:
        return f"命令超时（>{timeout}秒）"
    except Exception as e:
        return f"执行异常：{str(e)}"


BASE_TOOLS = {
    "read_file": read_file,
    "write_file": write_file,
    "install_skill": install_skill,
    "run_shell_command": run_shell_command,
}
