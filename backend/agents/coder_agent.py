"""
主编码师 (Coder Agent) — 唯一的LLM代码生成节点。
接收所有已生成的确定性文件 + 项目config，一次LLM调用输出完整的app.py。
取代了原6个LLM_FILL Agent: app_assembler, view_controller, template_designer,
auth_expert, admin_builder, form_validator。
"""
import json
import re
from typing import Optional


CODER_SYSTEM_PROMPT = """你是Flask全栈开发专家。你需要生成一个完整的 app.py 文件。

你的输入包含项目中所有已确定的文件（models.py, config.py, base.html, 各页面模板, requirements.txt）。
你唯一的工作是编写 app.py，确保：

## 关键约束
- **只输出 app.py 一个文件**，不要生成 views.py、blueprints 或其他额外的 Python 文件
- **所有路由直接写在 create_app() 中**，使用 @app.route() 装饰器，不要使用 Blueprint
- **不要 import views 或任何不存在的模块**

## 必须遵守的规则
1. **路由方法/路径/模板**: 严格按接口合约定义，不允许修改
2. **模型字段引用**: 检查models.py中实际的字段名，app.py中的数据库操作必须使用这些真实字段名
3. **模板变量**: render_template() 传入的变量名必须与对应HTML模板中{{ }}引用的变量名一致
4. **导入**: 从models导入db和所有模型类，从config导入Config
5. **工厂函数**: 使用 create_app() 模式，不要直接在模块顶层创建app
6. **数据库操作**: POST从request.form获取数据 → 创建/查询记录 → db.session.add/commit → redirect
7. **flash消息**: 操作成功后添加适当的flash消息
8. **错误处理**: 查询不到记录时返回404或友好提示
9. **命名**: 所有Python标识符使用 snake_case

## 输出格式
只输出完整的 app.py，用 ```python 包裹。不要输出其他任何内容。"""


def build_coder_prompt(config: dict, workspace_files: dict) -> str:
    """构建主编码师的完整prompt，包含所有已生成文件和项目配置。"""
    cfg_json = json.dumps(config, ensure_ascii=False, indent=2)
    routes = config.get('routes', {})
    models = config.get('models', {})

    parts = []

    # 1. 项目概述
    parts.append(f"# 项目: {config.get('project_name', 'project')}")
    parts.append(f"描述: {config.get('project_summary', '')}")
    parts.append(f"特性: {', '.join(config.get('features', []))}")
    parts.append("")

    # 2. 接口合约 — 这是最关键的约束
    parts.append("## 接口合约 (必须严格遵守)")
    parts.append("| 路由名 | HTTP方法 | 路径 | 模板 | 变量 |")
    parts.append("|--------|----------|------|------|------|")
    for rname, rdef in routes.items():
        method = rdef.get('method', 'GET')
        path = rdef.get('path', '/')
        template = rdef.get('template', f'{rname}.html')
        variable = rdef.get('variable', 'data')
        parts.append(f"| {rname} | {method} | {path} | {template} | {variable} |")

    # 3. 数据模型
    if models:
        parts.append("\n## 数据模型定义")
        for mname, mdef in models.items():
            parts.append(f"### {mname} (表: {mdef.get('table', mname.lower())})")
            for fname, ftype in mdef.get('fields', {}).items():
                parts.append(f"  - {fname}: {ftype}")
    parts.append("")

    # 4. 已生成的文件 — 最关键：让coder看到实际代码
    parts.append("## 已生成的文件 (这些文件已定稿，不要修改)")
    for fpath, fcontent in workspace_files.items():
        if fpath.endswith('.py') or fpath.endswith('.html') or fpath.endswith('.txt'):
            lang = 'python' if fpath.endswith('.py') else 'html' if fpath.endswith('.html') else ''
            parts.append(f"### {fpath}")
            parts.append(f"```{lang}")
            parts.append(fcontent)
            parts.append("```")
            parts.append("")

    # 5. 任务说明
    parts.append("## 你的任务")
    parts.append("编写 app.py，包含以下内容：\n")

    # 列出所有需要填写的路由
    for rname, rdef in routes.items():
        method = rdef.get('method', 'GET').upper()
        methods = [m.strip() for m in method.split('|')]
        path = rdef.get('path', '/')
        template = rdef.get('template', f'{rname}.html')
        variable = rdef.get('variable', 'data')
        parts.append(f"- **{rname}**: {' + '.join(methods)} {path} → render_template('{template}', {variable}=...)")
        if 'POST' in methods and models:
            matched = _match_model_for_route(rname, models) or list(models.keys())[0]
            has_path_id = '<' in path
            action = '更新' if has_path_id else '创建'
            parts.append(f"  POST: 从request.form获取字段 → {action}{matched}记录 → db.session.add/db.session.commit → flash消息 → redirect")

    parts.append("\n## 输出要求")
    parts.append("输出完整 app.py，只输出这一个文件。")
    parts.append("所有路由直接写在 create_app() 中用 @app.route() 装饰器，不要创建 views.py 或 Blueprint。")
    parts.append("用 ```python 包裹。不要修改已生成的其他文件。")

    return '\n'.join(parts)


def _match_model_for_route(route_name: str, models: dict) -> str:
    """Match route name to a model name. Returns model name or None."""
    if not models:
        return None
    route_lower = route_name.lower()
    for mname in models:
        if route_lower.startswith(mname.lower() + '_') or route_lower == mname.lower():
            return mname
    return None


def get_coder_system_prompt() -> str:
    return CODER_SYSTEM_PROMPT


async def generate_app_py(llm, config: dict, workspace_files: dict, rag=None) -> tuple:
    """主编码师：一次LLM调用生成完整app.py。

    Returns:
        (app_py代码字符串, source字符串, error字符串或None)
    """
    if not llm or not llm.available:
        err = 'LLM 未配置或不可用，请在页面"配置LLM"中设置 DeepSeek API Key'
        if llm and getattr(llm, 'last_error', None):
            err = f'LLM 不可用: {llm.last_error}'
        return _fallback_app_py(config), 'builtin', err

    prompt = build_coder_prompt(config, workspace_files)
    system = get_coder_system_prompt()

    if rag:
        rag_ref = rag.get_reference_for_agent('app_assembler')
        if rag_ref:
            prompt += f"\n\n## 参考范例\n{rag_ref}"
        system = rag.enhance_system_prompt('app_assembler', system)

    try:
        saved = llm.max_tokens
        llm.max_tokens = min(saved, 8192)
        raw = await llm.async_generate(
            user_prompt=prompt,
            system_prompt=system,
            expect_json=False,
        )
        llm.max_tokens = saved

        if raw:
            code = _extract_python(raw)
            if code and len(code) > 100:
                return code, 'coder+llm', None
            return _fallback_app_py(config), 'builtin', f'LLM 返回代码过短 ({len(code) if code else 0} 字符)'
        return _fallback_app_py(config), 'builtin', f'LLM 调用失败: {getattr(llm, "last_error", "未知错误")}'
    except Exception as e:
        return _fallback_app_py(config), 'builtin', f'LLM 调用异常: {str(e)[:200]}'


def _fallback_app_py(config: dict) -> str:
    """当LLM不可用时，生成包含所有路由但只有pass占位的骨架app.py。"""
    from agents.templates import make_app_py
    return make_app_py(config)


def _extract_python(raw: str) -> Optional[str]:
    """从LLM响应中提取Python代码块。"""
    m = re.search(r'```(?:python)?\s*\n(.*?)\n\s*```', raw, re.DOTALL)
    return m.group(1) if m else None
