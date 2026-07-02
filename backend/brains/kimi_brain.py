"""
Kimi Brain — project planner that outputs dynamic agent role definitions.
Adapted from Draco's kimi_brain.py: generate_plan → generate_agent_roles.
"""
import os
import json
import re
import httpx
from openai import OpenAI


PLANNER_SYSTEM_PROMPT = """你是一个顶级的多智能体系统架构师。你的唯一职责是：分析用户的项目需求，设计一组智能体角色并定义它们之间的接口合约。

你必须遵守以下规则：
1. 只输出JSON格式，不要输出任何其他文字、注释或解释。
2. 输出格式必须严格符合以下示例（特别注意 interface_contract，这是避免智能体之间冲突的关键）：
{
  "project_name": "项目英文slug",
  "project_summary": "项目一句话描述",
  "agents": [
    {
      "key": "agent_snake_case",
      "name": "智能体中文名称",
      "emoji": "🎨",
      "description": "一句话职责",
      "responsibilities": "详细职责说明",
      "output_files": ["相对路径/文件.py"],
      "tools_allowed": ["read_file", "write_file", "run_command"]
    }
  ],
  "interface_contract": {
    "routes": {
      "route_name": {"method": "GET", "path": "/url", "template": "模板文件名.html", "variable": "传给模板的变量名"}
    },
    "models": {
      "ModelName": {"table": "表名", "fields": {"字段名": "类型"}}
    },
    "file_references": {
      "文件.py": "该文件定义了哪些类/函数/变量供其他文件导入使用"
    },
    "shared_variables": {"变量名": "含义和类型"},
    "naming_rules": "全局命名规则（如路由使用snake_case、模板变量使用复数等）"
  },
  "directory_structure": {
    "root_files": ["README.md", "requirements.txt"],
    "directories": {"src/": "源代码", "templates/": "模板"}
  },
  "entry_point": "启动文件"
}
3. 智能体数量(N)应在2-8个之间（不含QA），根据项目复杂度动态决定。
   你必须始终包含一个 QA 智能体，作为最后一个角色。QA 智能体不负责生成新代码，
   只负责验证和修复其他智能体的产出。QA 的 output_files 应包含所有需要验证的 .py 文件。
4. 每个智能体必须有清晰的、不重叠的职责边界。
5. interface_contract 是最关键的部分！你必须精确定义：
   - routes: 所有URL路由的名称、HTTP方法、路径、使用的模板文件名、传给模板的变量名
   - models: 所有数据模型的类名、表名、字段名和类型
   - file_references: 每个输出文件暴露了哪些可供其他文件导入的符号
   - shared_variables: 全局共享的变量名约定
   - naming_rules: 统一的命名规则（驼峰/下划线、单数/复数等）
6. 其他智能体将严格遵照这份合约来生成代码，所以合约中的名字就是最终名字。
7. 如果用户输入过于简单或无法确定项目范围，输出 {"project_name": "", "agents": [], "error": "需要更具体的项目描述"}。
8. emoji需要是该角色对应的合适的emoji图标。
"""

FALLBACK_AGENTS = [
    {
        "key": "architect",
        "name": "系统架构师",
        "emoji": "🏗️",
        "description": "设计项目整体结构和配置文件",
        "responsibilities": "创建项目目录结构、README.md、requirements.txt、配置文件等基础设施",
        "output_files": ["README.md", "requirements.txt", "config.py"],
        "tools_allowed": ["read_file", "write_file", "list_directory", "run_command"]
    },
    {
        "key": "developer",
        "name": "核心开发者",
        "emoji": "💻",
        "description": "实现核心业务逻辑代码",
        "responsibilities": "编写项目入口文件、核心模块、主要功能实现",
        "output_files": ["main.py"],
        "tools_allowed": ["read_file", "write_file", "run_command"]
    },
    {
        "key": "tester",
        "name": "测试工程师",
        "emoji": "🧪",
        "description": "编写测试代码和验证项目可运行",
        "responsibilities": "创建测试文件、验证代码可以正常运行、确保依赖完整",
        "output_files": ["test_main.py"],
        "tools_allowed": ["read_file", "write_file", "run_command"]
    }
]


class KimiBrain:
    def __init__(self, api_key: str = None, base_url: str = None, model: str = None):
        self.api_key = api_key or os.getenv("KIMI_API_KEY", "")
        self.base_url = base_url or "https://api.moonshot.cn/v1"
        self.model = model or "kimi-k2.6"
        self._update_available()
        if self.available:
            self.client = OpenAI(api_key=self.api_key, base_url=self.base_url, timeout=httpx.Timeout(15.0, connect=5.0))
        else:
            self.client = None

    def _update_available(self):
        """Check if API key is a real key, not a placeholder."""
        self.available = bool(
            self.api_key and
            'your_' not in self.api_key.lower() and
            len(self.api_key) > 10
        )

    def update_config(self, api_key=None, base_url=None, model=None):
        """Hot-reload config from page settings."""
        if api_key is not None:
            self.api_key = api_key
        if base_url is not None:
            self.base_url = base_url.rstrip('/')
        if model is not None:
            self.model = model
        self._update_available()
        if self.available:
            self.client = OpenAI(api_key=self.api_key, base_url=self.base_url, timeout=httpx.Timeout(15.0, connect=5.0))
        else:
            self.client = None

    async def generate_agent_roles(self, goal: str, context: str = "",
                                   tools_info: list = None) -> dict:
        """Analyze user requirements and output a list of agent role definitions."""
        if not self.available or not self.client:
            return self._fallback_plan(goal, f"available={self.available}, client={self.client is not None}")

        tools_text = json.dumps(tools_info or [], ensure_ascii=False, indent=2)
        user_prompt = (
            f"用户项目需求：{goal}\n"
            f"上下文：{context}\n\n"
            f"可用工具列表（智能体的tools_allowed只能从这里选择）：\n{tools_text}\n\n"
            f"请分析需求并设计智能体角色（仅JSON）："
        )

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": PLANNER_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=1,
                timeout=600,
            )
            content = response.choices[0].message.content
            if not content:
                return self._fallback_plan(goal, "Kimi 返回空内容")
            result = self._extract_json(content)
            if result.get("error") or not result.get("agents"):
                return self._fallback_plan(goal, f"JSON解析失败: {str(result)[:200]}")
            result["_kimi_raw"] = content[:300]
            return result
        except Exception as e:
            return self._fallback_plan(goal, f"Kimi API异常: {str(e)[:300]}")

    def _fallback_plan(self, goal: str, reason: str = "") -> dict:
        """When Kimi is unavailable, use a default 3-agent split."""
        return {
            "project_name": "project",
            "project_summary": goal,
            "agents": FALLBACK_AGENTS,
            "directory_structure": {
                "root_files": ["README.md", "requirements.txt"],
                "directories": {"src/": "源代码"}
            },
            "entry_point": "main.py",
            "_fallback_reason": reason,
        }

    def _extract_json(self, text: str) -> dict:
        """Robust JSON extraction — 4 fallback methods."""
        if not text:
            raise ValueError("Empty text")

        # 1. Direct parse
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # 2. Markdown code block
        match = re.search(r'```(?:json)?\s*(.*?)\s*```', text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass

        # 3. Balanced brace extraction
        start = text.find('{')
        if start != -1:
            stack = []
            for i, ch in enumerate(text[start:], start=start):
                if ch == '{':
                    stack.append('{')
                elif ch == '}':
                    stack.pop()
                    if not stack:
                        try:
                            return json.loads(text[start:i + 1])
                        except json.JSONDecodeError:
                            break

        raise ValueError("无法从回复中提取有效的 JSON")
