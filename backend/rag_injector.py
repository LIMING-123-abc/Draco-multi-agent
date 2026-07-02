"""
RAG Injector — 从 self_model.json 检索参考模板，注入到 Agent prompt 中。
让 LLM 在生成代码时有"已验证的正确范例"作为参照。
"""
import json
import os


class RagInjector:
    def __init__(self, filepath=None):
        if filepath is None:
            filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'self_model.json')
        self.filepath = filepath
        self.data = self._load()

    def _load(self):
        if not os.path.exists(self.filepath):
            return {}
        try:
            with open(self.filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {}

    def reload(self):
        self.data = self._load()

    # ═══════════════════════════════════════════
    #  Primary API
    # ═══════════════════════════════════════════

    def get_reference_for_agent(self, agent_key: str) -> str:
        """
        Return a formatted reference block for a specific agent.
        Includes relevant file patterns and best practices.
        """
        parts = []

        # 1. Best practices
        practices = self._get_practices_for_agent(agent_key)
        if practices:
            parts.append("## 已验证的关键规则 (务必遵守)\n")
            for i, p in enumerate(practices, 1):
                parts.append(f"{i}. {p}")
            parts.append("")

        # 2. Reference file examples
        file_examples = self._get_file_examples_for_agent(agent_key)
        if file_examples:
            parts.append("## 参考实现 (来自已验证可运行的Flask项目)\n"
                         "请严格遵循以下文件结构和代码模式，根据项目配置调整具体内容：\n")
            for fname, content in file_examples.items():
                parts.append(f"### {fname} 参考模式\n```python\n{content}\n```\n")

        return "\n".join(parts)

    def get_flow_reference(self) -> str:
        """Return agent execution flow reference for the Planner."""
        flow = self.data.get('agent_execution_flow', {})
        if not flow:
            return ""

        lines = ["## 标准Agent执行流程\n",
                 "智能体按以下依赖顺序执行（先执行无依赖的，再执行有依赖的）：\n"]

        for step in flow.get('order', []):
            agent = step['agent']
            deps = step.get('depends_on', [])
            produces = step.get('produces', [])
            dep_str = f" (依赖: {', '.join(deps)})" if deps else " (无依赖)"
            prod_str = f" → 产出: {', '.join(produces)}" if produces else ""
            lines.append(f"- **{agent}**{dep_str}{prod_str}")

        contract = flow.get('interface_contract_example', {})
        if contract:
            lines.append("\n## 接口合约示例\n")
            lines.append("### 路由约定")
            for path, desc in contract.get('routes', {}).items():
                lines.append(f"- `{path}` → {desc}")
            lines.append("\n### 数据模型约定")
            for model, desc in contract.get('models', {}).items():
                lines.append(f"- **{model}**: {desc}")

        return "\n".join(lines)

    def get_plan_config_template(self) -> dict:
        """Return a sample plan_config for the Planner to reference."""
        return self.data.get('plan_config_template', {})

    def enhance_system_prompt(self, agent_key: str, base_prompt: str) -> str:
        """Enhance a system prompt with pattern guidance from self_model."""
        patterns = self._get_key_patterns_for_agent(agent_key)
        if not patterns:
            return base_prompt

        pattern_lines = ["\n## 必须遵守的代码规范"]
        for fname, rules in patterns.items():
            pattern_lines.append(f"\n### {fname}")
            for r in rules:
                pattern_lines.append(f"- {r}")

        return base_prompt + "\n".join(pattern_lines)

    # ═══════════════════════════════════════════
    #  Helpers
    # ═══════════════════════════════════════════

    _AGENT_FILE_MAP = {
        'config_manager': ['config.py'],
        'model_builder': ['models.py'],
        'app_assembler': ['app.py'],
        'view_controller': ['views.py', 'app.py'],
        'template_designer': [],
        'static_designer': [],
        'dependency_manager': [],
        'test_writer': [],
        'error_handler': [],
        'seo_optimizer': [],
        'security_guard': [],
        'readme_generator': [],
        'auth_expert': ['models.py'],
        'form_validator': [],
        'api_designer': ['views.py'],
        'file_handler': [],
        'admin_builder': ['views.py'],
        'search_integrator': ['views.py'],
        'pagination_expert': ['views.py'],
        'email_specialist': [],
    }

    _AGENT_PRACTICE_MAP = {
        'config_manager': [
            "SECRET_KEY 必须随机生成",
            "SQLALCHEMY_DATABASE_URI 使用 SQLite，基于项目根目录",
            "所有配置从环境变量读取，提供合理默认值",
            "SQLALCHEMY_TRACK_MODIFICATIONS = False"
        ],
        'model_builder': [
            "导入 from flask_sqlalchemy import SQLAlchemy",
            "db = SQLAlchemy() 在模块顶层",
            "每个模型类继承 db.Model",
            "__tablename__ 使用复数小写",
            "必须定义 __repr__ 方法",
            "id 字段: db.Column(db.Integer, primary_key=True)"
        ],
        'app_assembler': [
            "使用 create_app() 工厂函数",
            "app.config.from_object(Config)",
            "db.init_app(app)",
            "with app.app_context(): db.create_all()",
            "注册所有 Blueprint"
        ],
        'view_controller': [
            "使用 Blueprint 组织路由",
            "POST 从 request.form 获取数据",
            "写操作后调用 db.session.commit()",
            "创建/修改后用 redirect(url_for()) 重定向",
            "使用 flash() 反馈操作结果"
        ],
        'template_designer': [
            "base.html 定义导航栏 + content block",
            "每个页面 extends base.html",
            "表单: label + input + 提交按钮",
            "列表: card 布局展示数据",
            "空状态时有友好提示"
        ],
    }

    def _get_file_examples_for_agent(self, agent_key: str) -> dict:
        file_keys = self._AGENT_FILE_MAP.get(agent_key, [])
        if not file_keys:
            return {}
        templates = self.data.get('project_templates', [])
        if not templates:
            return {}
        ref = templates[0].get('reference_files', {})
        return {k: ref[k] for k in file_keys if k in ref}

    def _get_practices_for_agent(self, agent_key: str) -> list:
        practices = self._AGENT_PRACTICE_MAP.get(agent_key, [])
        # Also add global best practices
        global_bp = self.data.get('best_practices', [])
        return practices + global_bp[:3]  # Top 3 global practices

    def _get_key_patterns_for_agent(self, agent_key: str) -> dict:
        file_keys = self._AGENT_FILE_MAP.get(agent_key, [])
        if not file_keys:
            return {}
        templates = self.data.get('project_templates', [])
        if not templates:
            return {}
        all_patterns = templates[0].get('key_patterns', {})
        return {k: all_patterns[k] for k in file_keys if k in all_patterns}
