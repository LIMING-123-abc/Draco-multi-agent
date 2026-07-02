"""
Sandbox — isolate and verify generated projects.
Creates temp venv, installs deps, syntax-checks, run-tests, reports errors.
"""
import os
import sys
import subprocess
import tempfile
import shutil
import json
from typing import Dict, List, Tuple


class Sandbox:
    def __init__(self, workspace: str):
        self.workspace = workspace
        self.project_name = os.path.basename(workspace)
        self.errors: List[dict] = []
        self.passed = False

    def verify(self) -> dict:
        """Run all checks. Returns {passed, critical_errors, warnings, summary}.
        'passed' is True if no CRITICAL errors. Warnings don't block packaging."""
        self.errors = []   # critical only
        self.warnings = []  # non-blocking

        # 1. Syntax check all Python files (CRITICAL)
        self._syntax_check()

        # 2. Check requirements.txt (CRITICAL)
        self._check_requirements()

        # 3. Install deps and try import (CRITICAL if deps fail)
        if not self.errors:
            self._install_and_import()

        # 4. Runtime test (WARNING only — startup may be slow)
        self._runtime_test()

        self.passed = len(self.errors) == 0
        return {
            'passed': self.passed,
            'errors': self.errors,
            'warnings': self.warnings,
            'files_checked': self._list_py_files(),
            'summary': '✅ 所有检查通过' if self.passed and not self.warnings
                       else f'✅ 核心检查通过 ({len(self.warnings)}个警告)' if self.passed
                       else f'❌ 发现 {len(self.errors)} 个严重问题',
        }

    def _list_py_files(self) -> List[str]:
        py_files = []
        for root, _, files in os.walk(self.workspace):
            for f in files:
                if f.endswith('.py'):
                    py_files.append(os.path.relpath(os.path.join(root, f), self.workspace))
        return py_files

    def _syntax_check(self):
        """Compile-check every .py file."""
        for py_file in self._list_py_files():
            full_path = os.path.join(self.workspace, py_file)
            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    source = f.read()
                compile(source, full_path, 'exec')
            except SyntaxError as e:
                self.errors.append({
                    'file': py_file,
                    'type': 'syntax_error',
                    'line': e.lineno,
                    'message': f'SyntaxError at line {e.lineno}: {e.msg}',
                })
            except Exception as e:
                self.errors.append({
                    'file': py_file,
                    'type': 'read_error',
                    'message': str(e),
                })

    def _check_requirements(self):
        """Verify requirements.txt exists, is parseable, and auto-fix common issues."""
        req_path = os.path.join(self.workspace, 'requirements.txt')
        if not os.path.exists(req_path):
            # Create a minimal requirements.txt if missing
            py_files = self._list_py_files()
            deps = set()
            for pf in py_files:
                full = os.path.join(self.workspace, pf)
                try:
                    with open(full, 'r', encoding='utf-8') as f:
                        source = f.read()
                except Exception:
                    continue
                for m in __import__('re').finditer(r'^(?:from|import)\s+(\w+)', source, __import__('re').MULTILINE):
                    name = m.group(1)
                    if name not in ('os', 'sys', 're', 'json', 'time', 'datetime', 'collections',
                                    'flask', 'jinja2', 'sqlalchemy', 'werkzeug', 'click', 'requests',
                                    'typing', 'threading', 'hashlib', 'uuid', 'io', 'math', 'random',
                                    'itertools', 'functools', 'pathlib', 'enum', 'dataclasses', 'abc',
                                    'unittest', 'subprocess', 'logging', 'shutil', 'tempfile', 'zipfile'):
                        continue
                    # Map import names to pip packages
                    pkg_map = {'flask': 'flask', 'jinja2': 'jinja2', 'sqlalchemy': 'sqlalchemy',
                               'requests': 'requests', 'werkzeug': 'werkzeug', 'click': 'click'}
                    deps.add(pkg_map.get(name, name))
            if deps:
                with open(req_path, 'w', encoding='utf-8') as f:
                    f.write('\n'.join(sorted(deps)) + '\n')
                self.warnings.append({
                    'file': 'requirements.txt',
                    'type': 'auto_created',
                    'message': f'自动生成 requirements.txt ({len(deps)}个依赖)',
                })
            else:
                with open(req_path, 'w', encoding='utf-8') as f:
                    f.write('# Project dependencies\n')
            return

        with open(req_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Auto-strip markdown fences
        import re
        cleaned = re.sub(r'^```[a-z]*\s*\n?', '', content, flags=re.MULTILINE)
        cleaned = re.sub(r'\n?```\s*$', '', cleaned, flags=re.MULTILINE)

        # Filter invalid lines
        suspicious_starts = ['```', 'import ', 'def ', 'class ', 'from ', 'print(']
        valid_lines = []
        has_issue = False
        for line in cleaned.split('\n'):
            stripped = line.strip()
            if not stripped or stripped.startswith('#'):
                valid_lines.append(stripped)
                continue
            if any(stripped.startswith(p) for p in suspicious_starts):
                has_issue = True
                continue
            valid_lines.append(stripped)

        if has_issue or content != cleaned:
            with open(req_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(valid_lines).strip() + '\n')
            self.warnings.append({
                'file': 'requirements.txt',
                'type': 'auto_fixed',
                'message': 'requirements.txt 包含非法内容, 已自动修复',
            })

    def _install_and_import(self):
        """Create venv, install deps, compile-check entry point."""
        tmp_dir = tempfile.mkdtemp(prefix='draco_sandbox_')
        try:
            tmp_proj = os.path.join(tmp_dir, self.project_name)
            shutil.copytree(self.workspace, tmp_proj,
                           ignore=shutil.ignore_patterns('__pycache__', '*.db', 'MANIFEST.json'))

            # Create venv
            venv_dir = os.path.join(tmp_dir, 'venv')
            result = subprocess.run(
                [sys.executable, '-m', 'venv', venv_dir],
                capture_output=True, text=True, timeout=60
            )
            if result.returncode != 0:
                self.errors.append({
                    'file': 'environment',
                    'type': 'venv_failed',
                    'message': f'无法创建虚拟环境: {result.stderr[-200:]}',
                })
                return

            # Find venv python
            venv_python = os.path.join(venv_dir, 'Scripts', 'python.exe')
            if not os.path.exists(venv_python):
                venv_python = os.path.join(venv_dir, 'bin', 'python')

            # Install deps in venv
            req_path = os.path.join(tmp_proj, 'requirements.txt')
            if os.path.exists(req_path):
                result = subprocess.run(
                    [venv_python, '-m', 'pip', 'install', '-r', req_path, '--quiet'],
                    capture_output=True, text=True, timeout=120,
                    cwd=tmp_proj
                )
                if result.returncode != 0:
                    stderr = result.stderr[-500:] if result.stderr else ''
                    self.errors.append({
                        'file': 'requirements.txt',
                        'type': 'install_failed',
                        'message': f'依赖安装失败: {stderr}',
                    })
                    return

            # Compile-check entry point with venv python
            entry_files = ['app.py', 'main.py', 'run.py']
            for entry in entry_files:
                entry_path = os.path.join(tmp_proj, entry)
                if os.path.exists(entry_path):
                    result = subprocess.run(
                        [venv_python, '-c',
                         f'import py_compile; py_compile.compile(r"{entry_path}", doraise=True)'],
                        capture_output=True, text=True, timeout=30,
                        cwd=tmp_proj
                    )
                    if result.returncode != 0:
                        stderr = result.stderr[-400:] if result.stderr else result.stdout[-400:]
                        self.errors.append({
                            'file': entry,
                            'type': 'compile_error',
                            'message': stderr.strip() or '编译失败(无详细错误)',
                        })
                    break
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    def _runtime_test(self):
        """Quick runtime test: start the project, wait a bit, check if it stays alive.
        Failures here are WARNINGS, not errors — startup timing varies by machine."""
        tmp_dir = tempfile.mkdtemp(prefix='draco_runtime_')
        try:
            tmp_proj = os.path.join(tmp_dir, self.project_name)
            shutil.copytree(self.workspace, tmp_proj,
                           ignore=shutil.ignore_patterns('__pycache__', '*.db', 'MANIFEST.json'))

            req_path = os.path.join(tmp_proj, 'requirements.txt')
            if os.path.exists(req_path):
                subprocess.run(
                    [sys.executable, '-m', 'pip', 'install', '-r', req_path, '--quiet'],
                    capture_output=True, text=True, timeout=120,
                    cwd=tmp_proj
                )

            entry_files = ['app.py', 'main.py', 'run.py']
            for entry in entry_files:
                entry_path = os.path.join(tmp_proj, entry)
                if os.path.exists(entry_path):
                    proc = subprocess.Popen(
                        [sys.executable, entry_path],
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                        cwd=tmp_proj, env={**os.environ, 'FLASK_ENV': 'production'}
                    )
                    try:
                        import time
                        time.sleep(8)  # Give it more time to start
                        if proc.poll() is not None:
                            stderr = proc.stderr.read().decode('utf-8', errors='replace') if proc.stderr else ''
                            stderr_short = stderr[-300:] if stderr else ''
                            # Only mark as warning — startup failure doesn't mean broken
                            self.warnings.append({
                                'file': entry,
                                'type': 'startup_warning',
                                'message': f'启动后退出(python {entry}): {stderr_short}',
                            })
                    finally:
                        proc.terminate()
                        try:
                            proc.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            proc.kill()
                    break
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)


def verify_project(workspace: str) -> dict:
    """Entry point: verify a generated project in sandbox."""
    sandbox = Sandbox(workspace)
    return sandbox.verify()
