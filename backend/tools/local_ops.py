import os
import asyncio
import subprocess


async def read_file(path: str) -> str:
    if not os.path.exists(path):
        return f"错误：文件 {path} 不存在"
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        return f"读取失败: {str(e)}"


async def write_file(path: str, content: str) -> str:
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"成功写入文件: {path}"
    except Exception as e:
        return f"写入失败: {str(e)}"


async def list_directory(path: str = ".") -> str:
    if not os.path.exists(path):
        return f"错误：目录 {path} 不存在"
    try:
        items = os.listdir(path)
        result = "\n".join(items)
        return f"目录 {path} 下的内容：\n{result}" if result else "目录为空"
    except Exception as e:
        return f"列出目录失败: {str(e)}"


async def delete_file(path: str) -> str:
    try:
        if os.path.isfile(path):
            os.remove(path)
            return f"已删除文件: {path}"
        elif os.path.isdir(path):
            os.rmdir(path)
            return f"已删除空目录: {path}"
        else:
            return f"路径不存在: {path}"
    except Exception as e:
        return f"删除失败: {str(e)}"


async def run_command(command: str) -> str:
    try:
        proc = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=os.getcwd()
        )
        stdout, stderr = await proc.communicate()
        if proc.returncode == 0:
            return stdout.decode('utf-8', errors='replace')
        else:
            return f"命令失败 (exit {proc.returncode}):\n{stderr.decode('utf-8', errors='replace')}"
    except Exception as e:
        return f"执行异常: {str(e)}"


async def open_in_ide(project_path: str, ide: str = "code") -> str:
    ide_map = {
        "vscode": "code",
        "pycharm": "pycharm64.exe",
        "idea": "idea64.exe"
    }
    cmd = ide_map.get(ide.lower(), "code")
    full_cmd = f"{cmd} \"{project_path}\""
    return await run_command(full_cmd)
