"""
代码模板引擎 — 每个Agent的产出由Python函数生成, LLM只填空。
所有模板经过验证, 保证语法正确、import完整、可运行。
"""
import json
import re
import os

# ═══════════════════════════════════════════════════════
#  共享CSS
# ═══════════════════════════════════════════════════════

STYLE_CSS = """/* Draco Modern UI */
:root{--primary:#6366f1;--primary-dark:#4f46e5;--accent:#06b6d4;--bg:#f8fafc;--card-bg:#fff;--text:#1e293b;--text-light:#64748b;--border:#e2e8f0;--success:#10b981;--error:#ef4444;--radius:12px;--shadow:0 1px 3px rgba(0,0,0,.08);--shadow-lg:0 10px 25px rgba(0,0,0,.1)}
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Segoe UI',system-ui,sans-serif;background:var(--bg);color:var(--text);line-height:1.6;min-height:100vh}
nav{background:linear-gradient(135deg,var(--primary),var(--primary-dark));padding:0 24px;display:flex;align-items:center;height:60px;box-shadow:var(--shadow-lg)}
nav a{color:#fff;text-decoration:none;padding:8px 16px;border-radius:8px;margin:0 4px;font-size:14px;transition:background .2s}
nav a:hover{background:rgba(255,255,255,.15)}
nav .brand{font-size:18px;font-weight:700;margin-right:auto}
.container{max-width:1100px;margin:0 auto;padding:32px 24px}
.card{background:var(--card-bg);border-radius:var(--radius);box-shadow:var(--shadow);padding:24px;margin-bottom:20px;border:1px solid var(--border)}
h1{font-size:28px;font-weight:700;margin-bottom:8px;background:linear-gradient(135deg,var(--primary),var(--accent));-webkit-background-clip:text;-webkit-text-fill-color:transparent}
h2{font-size:20px;font-weight:600;margin-bottom:12px}
.btn{display:inline-block;padding:10px 20px;border-radius:8px;border:none;cursor:pointer;font-size:14px;font-weight:500;text-decoration:none;transition:.2s}
.btn-primary{background:var(--primary);color:#fff}.btn-primary:hover{background:var(--primary-dark);transform:translateY(-1px)}
.btn-success{background:var(--success);color:#fff}.btn-danger{background:var(--error);color:#fff}
.btn-sm{padding:6px 14px;font-size:13px}
input,textarea,select{width:100%;padding:10px 14px;border:1px solid var(--border);border-radius:8px;font-size:14px}
input:focus,textarea:focus{outline:none;border-color:var(--primary);box-shadow:0 0 0 3px rgba(99,102,241,.15)}
label{display:block;font-size:13px;font-weight:500;color:var(--text-light);margin-bottom:4px;margin-top:12px}
table{width:100%;border-collapse:collapse}th,td{padding:12px;text-align:left;border-bottom:1px solid var(--border)}
.alert{padding:14px 18px;border-radius:8px;margin-bottom:16px;font-size:14px}
.alert-success{background:#ecfdf5;color:#065f46;border:1px solid #a7f3d0}
.alert-error{background:#fef2f2;color:#991b1b;border:1px solid #fecaca}
.badge{display:inline-block;padding:2px 10px;border-radius:20px;font-size:12px;font-weight:500}
.badge-primary{background:#eef2ff;color:var(--primary)}
footer{text-align:center;padding:24px;color:var(--text-light);font-size:13px;border-top:1px solid var(--border);margin-top:40px}
.grid{display:grid;gap:20px}.grid-2{grid-template-columns:repeat(2,1fr)}.grid-3{grid-template-columns:repeat(3,1fr)}
@media(max-width:768px){.grid-2,.grid-3{grid-template-columns:1fr}nav{flex-wrap:wrap;height:auto;padding:12px}}
"""

# ═══════════════════════════════════════════════════════
#  Template functions — each returns complete file content
# ═══════════════════════════════════════════════════════

def make_config_py(config: dict) -> str:
    """Generate config.py — no LLM needed."""
    return '''import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    BASEDIR = os.path.abspath(os.path.dirname(__file__))
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', f"sqlite:///{os.path.join(BASEDIR, 'app.db')}")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
'''


def make_models_py(config: dict) -> str:
    """Generate models.py from config.models — no LLM needed."""
    models = config.get('models', {})
    lines = [
        'from datetime import datetime',
        'from flask_sqlalchemy import SQLAlchemy',
        '',
        'db = SQLAlchemy()',
        '',
    ]

    # Generate each model class
    for class_name, model_def in models.items():
        safe_class = _sanitize_identifier(class_name)
        table = model_def.get('table', safe_class.lower())
        fields = model_def.get('fields', {})

        lines.append(f'class {safe_class}(db.Model):')
        lines.append(f"    __tablename__ = '{table}'")
        lines.append('    id = db.Column(db.Integer, primary_key=True)')

        for field_name, field_type in fields.items():
            safe_field = _sanitize_identifier(field_name)
            col = _map_field(field_name, field_type)
            lines.append(f'    {safe_field} = {col}')

        lines.append('')
        lines.append('    def __repr__(self):')
        fields_repr = ', '.join([f'self.{_sanitize_identifier(f)}' for f in fields.keys()][:3])
        lines.append(f"        return f'<{safe_class} {{{fields_repr}}}>'")
        lines.append('')

    return '\n'.join(lines)


def _map_field(name: str, ftype: str) -> str:
    """Map config field type to SQLAlchemy Column."""
    ftype_lower = ftype.lower()
    not_null = name != 'id' and name != 'created_at' and name != 'updated_at'
    nullable = 'nullable=False' if not_null else 'nullable=True'

    if 'string' in ftype_lower:
        size = ''.join(c for c in ftype if c.isdigit()) or '120'
        return f"db.Column(db.String({size}), {nullable})"
    if 'text' in ftype_lower:
        return f"db.Column(db.Text, {nullable})"
    if 'integer' in ftype_lower or 'int' in ftype_lower:
        return f"db.Column(db.Integer, {nullable})"
    if 'boolean' in ftype_lower or 'bool' in ftype_lower:
        return f"db.Column(db.Boolean, default=False, {nullable})"
    if 'datetime' in ftype_lower:
        default = f", default=datetime.utcnow" if name in ('created_at', 'updated_at') else ''
        return f"db.Column(db.DateTime{default}, {nullable})"
    if 'float' in ftype_lower:
        return f"db.Column(db.Float, {nullable})"
    if 'foreignkey' in ftype_lower or name.endswith('_id'):
        ref = ftype.replace('ForeignKey(', '').replace(')', '').strip("'").strip('"') if '(' in ftype else f"{name.replace('_id','')}s.id"
        return f"db.Column(db.Integer, db.ForeignKey('{ref}'), {nullable})"

    return f"db.Column(db.String(120), {nullable})"



def _sanitize_identifier(name: str) -> str:
    """Ensure a string is a valid Python identifier."""
    if not name:
        return 'unnamed'
    name = re.sub(r'[^a-zA-Z0-9_]', '_', name)
    if name and name[0].isdigit():
        name = '_' + name
    import keyword
    if keyword.iskeyword(name):
        name = name + '_'
    return name or 'unnamed'


def make_requirements_txt(config: dict) -> str:
    """Generate requirements.txt — no LLM."""
    features = config.get('features', [])
    deps = ['flask>=3.0.0', 'flask-sqlalchemy>=3.1.0', 'python-dotenv>=1.0.0']
    if any(kw in str(features).lower() for kw in ['auth', 'login', 'password']):
        deps.append('werkzeug>=3.0.0')
    if any(kw in str(features).lower() for kw in ['form', 'wtf']):
        deps.append('flask-wtf>=1.2.0')
        deps.append('wtforms>=3.1.0')
    return '\n'.join(deps) + '\n'


def make_test_app_py(config: dict) -> str:
    """Generate test_app.py — no LLM."""
    project_name = config.get('project_name', 'project')
    return f'''import pytest
from app import create_app
from models import db

@pytest.fixture
def app():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    with app.app_context():
        db.create_all()
    return app

@pytest.fixture
def client(app):
    return app.test_client()

def test_index(client):
    resp = client.get('/')
    assert resp.status_code in (200, 302)

def test_app_exists(app):
    assert app is not None
'''


def make_readme_md(config: dict) -> str:
    """Generate README.md — no LLM."""
    project_name = config.get('project_name', 'Project')
    summary = config.get('project_summary', '')
    routes = config.get('routes', {})
    models = config.get('models', {})
    features = config.get('features', [])

    route_list = '\n'.join(f'| {name} | {r.get("method","GET")} | {r.get("path","/")} | {r.get("template","")} |'
                          for name, r in routes.items())

    model_list = '\n'.join(f'| {name} | {m.get("table","")} | {len(m.get("fields",{}))} fields |'
                          for name, m in models.items())

    return f'''# {project_name}

> {summary}

## Features
{chr(10).join(f'- {f}' for f in features) if features else '- Flask Web Application'}

## Tech Stack
- Python 3.11+
- Flask
- SQLAlchemy + SQLite
{"- Flask-WTF" if any("form" in f.lower() for f in features) else ""}

## Quick Start
```bash
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

## Routes
| Name | Method | Path | Template |
|------|--------|------|----------|
{route_list}

## Models
| Class | Table | Fields |
|-------|-------|--------|
{model_list}

## Project Structure
```
{project_name}/
├── app.py
├── config.py
├── models.py
├── requirements.txt
├── templates/
│   ├── base.html
{''.join(f'│   ├── {r.get("template","")}' + chr(10) for r in routes.values())}├── static/
│   └── style.css
└── test_app.py
```

## License
MIT
'''


def make_errors_py(config: dict) -> str:
    """Generate errors.py with proper error handlers."""
    return '''from flask import Blueprint, render_template

errors_bp = Blueprint('errors', __name__)


@errors_bp.app_errorhandler(404)
def not_found_error(error):
    return render_template('errors/404.html'), 404


@errors_bp.app_errorhandler(500)
def internal_error(error):
    return render_template('errors/500.html'), 500
'''


def make_init_py(config: dict) -> str:
    """Generate __init__.py for package structure."""
    return ''


def make_security_headers(config: dict) -> str:
    """Generate security middleware as a decorator."""
    return '''from functools import wraps
from flask import request, abort

def require_https():
    """Decorator to enforce HTTPS in production."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if request.headers.get('X-Forwarded-Proto', 'http') != 'https':
                return abort(403, description="HTTPS required")
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def add_security_headers(response):
    """Add security headers to every response."""
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    response.headers['Content-Security-Policy'] = "default-src 'self'; style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net"
    return response
'''


# ═══════════════════════════════════════════════════════
#  LLM-fill functions — LLM only fills content gaps
# ═══════════════════════════════════════════════════════

VIEW_LOGIC_PROMPT = """你是Flask视图逻辑专家。下面是app.py中的路由函数框架。请为标记了"# LLM fills this block"的部分填写具体的业务逻辑。

## 项目配置
{config_json}

## 当前app.py
{app_code}

## 要求
1. 只填写 # LLM fills this block 后面的pass部分, 替换为实际的数据操作逻辑
2. POST方法: 从request.form获取数据, 创建/更新数据库记录, redirect到列表页
3. GET方法: 查询数据库, 传给模板渲染
4. 使用db.session.add/commit进行数据库操作
5. 添加适当的flash消息
6. 只输出完整修复后的app.py代码, 用```python包裹
"""

TEMPLATE_CONTENT_PROMPT = """你是前端模板设计专家。下面是Jinja2模板, 请为每个页面填写美观的内容。

## 项目配置
{config_json}

## 模板文件
{template_code}

## 要求
1. 用Jinja2循环/条件渲染数据
2. 表单使用美观的布局(label+input+button)
3. 列表页用card展示数据
4. 详情页清晰展示字段
5. 空状态时显示友好提示
6. 颜色使用CSS变量(var(--primary), var(--success)等)
7. 直接输出完整模板, 用```html包裹
"""


def build_view_fill_prompt(config: dict, app_code: str) -> str:
    return VIEW_LOGIC_PROMPT.format(
        config_json=json.dumps(config, ensure_ascii=False, indent=2),
        app_code=app_code,
    )


def build_template_fill_prompt(config: dict, template_code: str) -> str:
    return TEMPLATE_CONTENT_PROMPT.format(
        config_json=json.dumps(config, ensure_ascii=False, indent=2),
        template_code=template_code,
    )


# ---------------------------------------------------------------------------
# Stable built-in generators
# ---------------------------------------------------------------------------
# These definitions intentionally override the older lightweight skeletons
# above. The platform's default path must create a runnable app without relying
# on an LLM response.

def _route_args(path: str) -> list:
    return re.findall(r'<(?:int:)?([a-zA-Z_][a-zA-Z0-9_]*)>', path or '')



def _literal(value):
    return repr(value)


def make_app_py(config: dict) -> str:
    """Generate a complete, runnable app.py with generic CRUD for any model config."""
    routes = config.get('routes') or {'index': {'method': 'GET', 'path': '/', 'template': 'index.html', 'variable': 'title'}}
    models = config.get('models') or {}
    model_imports = ', '.join(_sanitize_identifier(k) for k in models.keys())
    project_name = config.get('project_name', 'project')

    lines = [
        'import os',
        'from flask import Flask, render_template, request, redirect, url_for, flash',
        'from config import Config',
        'from models import db' + (f', {model_imports}' if model_imports else ''),
        '',
        '',
        'def create_app():',
        '    app = Flask(__name__)',
        '    app.config.from_object(Config)',
        '    app.secret_key = Config.SECRET_KEY',
        '    db.init_app(app)',
        '',
        '    with app.app_context():',
        '        db.create_all()',
        '',
    ]

    for route_name, route_def in routes.items():
        method_text = (route_def.get('method') or 'GET').upper()
        methods = [m.strip() for m in method_text.split('|') if m.strip()]
        path = route_def.get('path') or '/'
        template = route_def.get('template')
        variable = route_def.get('variable') or 'data'
        func_name = _sanitize_identifier(route_name)
        args = _route_args(path)
        args_text = ', '.join(args)
        methods_text = ', '.join(repr(m) for m in methods)
        page_type = _classify_page(route_name, route_def)
        model_name, model_def = _match_model_for_route(route_name, models)
        fields = list((model_def.get('fields') or {}).keys()) if model_def else []

        lines.append(f"    @app.route({_literal(path)}, methods=[{methods_text}])")
        lines.append(f"    def {func_name}({args_text}):")

        # --- Action-only routes (no template, just redirect) ---
        if not template:
            if model_name and args:
                # Try action detection from route name
                rn_lower = route_name.lower()
                if 'delete' in rn_lower:
                    lines.extend([
                        f'        item = {model_name}.query.get_or_404({args[0]})',
                        '        db.session.delete(item)',
                        '        db.session.commit()',
                        "        flash('删除成功')",
                        "        return redirect(url_for('index'))",
                        '',
                    ])
                elif 'complete' in rn_lower or 'toggle' in rn_lower:
                    lines.extend([
                        f'        item = {model_name}.query.get_or_404({args[0]})',
                        f"        item.{args[0] if len(args) > 1 else 'completed'} = not item.{args[0] if len(args) > 1 else 'completed'}",
                        '        db.session.commit()',
                        "        flash('状态已更新')",
                        "        return redirect(url_for('index'))",
                        '',
                    ])
                else:
                    lines.extend([
                        f"        return redirect(url_for('index'))",
                        '',
                    ])
            else:
                lines.extend([
                    f"        return redirect(url_for('index'))",
                    '',
                ])
            continue

        # --- Detail page: GET /model/<id> ---
        if page_type == 'detail' and model_name and args:
            lines.extend([
                f'        item = {model_name}.query.get_or_404({args[0]})',
                f"        return render_template({_literal(template)}, {variable}=item)",
                '',
            ])
            continue

        # --- Edit page: GET|POST /model/<id>/edit ---
        if page_type == 'edit' and model_name and args:
            lines.extend([
                f'        item = {model_name}.query.get_or_404({args[0]})',
                "        if request.method == 'POST':",
            ])
            for fname in fields:
                if fname in ('id', 'created_at', 'updated_at'):
                    continue
                safe = _sanitize_identifier(fname)
                ftype = str((model_def.get('fields') or {}).get(fname, '')).lower()
                lines.append(f"            item.{safe} = {_form_getter(fname, ftype)}")
            lines.extend([
                '            db.session.commit()',
                "            flash('更新成功')",
                "            return redirect(url_for('index'))",
                f"        return render_template({_literal(template)}, {variable}=item)",
                '',
            ])
            continue

        # --- Create page: GET|POST /create ---
        if page_type == 'create' and model_name:
            lines.extend([
                "        if request.method == 'POST':",
                f'            item = {model_name}()',
            ])
            for fname in fields:
                if fname in ('id', 'created_at', 'updated_at'):
                    continue
                safe = _sanitize_identifier(fname)
                ftype = str((model_def.get('fields') or {}).get(fname, '')).lower()
                lines.append(f"            item.{safe} = {_form_getter(fname, ftype)}")
            lines.extend([
                '            db.session.add(item)',
                '            db.session.commit()',
                "            flash('创建成功')",
                "            return redirect(url_for('index'))",
                f"        return render_template({_literal(template)}, {variable}={{}})",
                '',
            ])
            continue

        # --- List page: GET / ---
        if page_type == 'list' and model_name:
            model_key = _sanitize_identifier(model_name)
            order_by = f'{model_key}.id.desc()'
            # If model has created_at, order by that
            if 'created_at' in fields:
                order_by = f'{model_key}.created_at.desc()'
            lines.extend([
                f'        items = {model_key}.query.order_by({order_by}).all()',
                f"        return render_template({_literal(template)}, {variable}=items)",
                '',
            ])
            continue

        # --- Fallback ---
        lines.extend([
            f"        return render_template({_literal(template)}, {variable}={_literal(project_name)})",
            '',
        ])

    lines.extend([
        '    return app',
        '',
        '',
        "if __name__ == '__main__':",
        '    app = create_app()',
        "    port = int(os.environ.get('FLASK_RUN_PORT', '5000'))",
        "    app.run(host='127.0.0.1', port=port, debug=False, use_reloader=False)",
        '',
    ])
    return '\n'.join(lines)


def _form_getter(fname: str, ftype: str) -> str:
    """Generate the expression for reading a form field value."""
    ftype_l = ftype.lower()
    if 'bool' in ftype_l:
        return f"bool(request.form.get('{fname}'))"
    if 'int' in ftype_l:
        return f"int(request.form.get('{fname}') or 0)"
    if 'float' in ftype_l:
        return f"float(request.form.get('{fname}') or 0.0)"
    return f"request.form.get('{fname}', '').strip()"


def _match_model_for_route(route_name: str, models: dict) -> tuple:
    """Match route name to a model: 'book_list' -> ('Book', model_def). Returns (None, {}) on miss."""
    if not models:
        return None, {}
    route_lower = route_name.lower()
    for mname, mdef in models.items():
        prefix = mname.lower()
        if route_lower.startswith(prefix + '_') or route_lower == prefix:
            return mname, mdef
    # Fallback: if route contains a model name
    for mname, mdef in models.items():
        if mname.lower() in route_lower:
            return mname, mdef
    # Absolute fallback: first model
    first = next(iter(models.items()))
    return first


def _classify_page(route_name: str, route_def: dict) -> str:
    """Classify a route as 'list', 'detail', 'create', 'edit', or 'generic'."""
    method = (route_def.get('method') or 'GET').upper()
    path = route_def.get('path') or '/'
    has_post = 'POST' in method
    has_path_id = '<' in path
    name_lower = route_name.lower()

    if has_post and has_path_id:
        return 'edit'
    if has_post and not has_path_id:
        return 'create'
    if not has_post and has_path_id:
        return 'detail'
    if not has_post and not has_path_id:
        return 'list'
    return 'generic'


def make_page_template(config: dict, route_name: str, route_def: dict) -> str:
    """Generate a page template — data-driven, Chinese UI, all CRUD actions."""
    variable = route_def.get('variable') or 'data'
    project_name = config.get('project_name', 'Project')
    models = config.get('models') or {}
    page_type = _classify_page(route_name, route_def)
    model_name, model_def = _match_model_for_route(route_name, models)
    fields = list((model_def.get('fields') or {}).keys()) if model_def else []

    if config.get('_template_layout') == 'blog':
        return _make_blog_page_template(config, route_name, route_def, variable, project_name, page_type, model_name, model_def, fields)

    # -- Build Chinese page title --
    cn_model = _en_model_to_cn(model_name) if model_name else ''
    if model_name:
        label_map = {
            'list': f'{cn_model}列表',
            'detail': f'{cn_model}详情',
            'create': f'新增{cn_model}',
            'edit': f'编辑{cn_model}',
        }
        title = label_map.get(page_type, project_name)
    else:
        title = route_name.replace('_', ' ').title()

    # -- Build body by page type --
    if page_type == 'create' or page_type == 'edit':
        # === Form page ===
        controls = []
        for fname in fields:
            if fname in ('id', 'created_at', 'updated_at'):
                continue
            cn_label = _field_cn_label(fname)
            ftype = str((model_def.get('fields') or {}).get(fname, '')).lower()
            if 'text' in ftype or 'content' in fname or 'description' in fname or 'body' in fname:
                controls.append(f'<div class="form-group"><label>{cn_label}</label><textarea class="form-control" name="{fname}" rows="5"></textarea></div>')
            elif 'bool' in ftype:
                controls.append(f'<div class="form-group"><label><input type="checkbox" name="{fname}"> {cn_label}</label></div>')
            elif 'int' in ftype or 'float' in ftype:
                controls.append(f'<div class="form-group"><label>{cn_label}</label><input class="form-control" type="number" name="{fname}" required></div>')
            else:
                controls.append(f'<div class="form-group"><label>{cn_label}</label><input class="form-control" type="text" name="{fname}" required></div>')
        controls_html = '\n        '.join(controls) if controls else '<div class="form-group"><label>标题</label><input class="form-control" name="title" required></div>'

        body = f'''<div class="page-header"><h1>{title}</h1></div>
<div class="card">
    <form method="post">
        {controls_html}
        <div class="form-actions">
            <button class="btn btn-primary" type="submit">保存</button>
            <a class="btn btn-secondary" href="/">取消</a>
        </div>
    </form>
</div>'''

    elif page_type == 'list':
        # === List page ===
        if fields and variable:
            field_bits = ''.join(
                f'            <p><strong>{_field_cn_label(f)}:</strong> {{{{ item.{f} }}}}</p>\n'
                for f in fields[:6] if f not in ('id',)
            ) or '            <p>{{ item }}</p>\n'

            # Build action URLs
            detail_href = '#'
            edit_href = '#'
            detail_route = _find_detail_route(config, model_name)
            edit_route = _find_route_by_type(config, model_name, 'edit')
            delete_route = _find_route_by_type(config, model_name, 'delete')

            if detail_route:
                raw_path = detail_route.get('path', '').lstrip('/')
                detail_href = raw_path.replace('<int:id>', '{{ item.id }}')
            if edit_route:
                raw_path = edit_route.get('path', '').lstrip('/')
                edit_href = raw_path.replace('<int:id>', '{{ item.id }}')

            # Delete button: only if a delete route exists
            delete_btn = ''
            if delete_route:
                del_path = delete_route.get('path', '').lstrip('/').replace('<int:id>', '{{ item.id }}')
                delete_btn = f'<form method="post" action="/{del_path}" style="display:inline" onsubmit="return confirm(\'确定删除?\')"><button class="btn btn-danger btn-sm" type="submit">删除</button></form>'

            edit_btn = f'<a class="btn btn-sm" href="/{edit_href}">编辑</a>' if edit_route else ''

            # Create button: use actual create route path, not hardcoded /create
            create_route = _find_route_by_type(config, model_name, 'create')
            create_link = '/create'
            if create_route:
                create_link = '/' + create_route.get('path', '').lstrip('/')

            body = f'''<div class="page-header">
    <div><h1>{title}</h1><div class="subtitle">共 {{% if {variable} %}}{{{{ {variable}|length }}}}{{% endif %}} 条记录</div></div>
    <a class="btn btn-primary" href="{create_link}">新增</a>
</div>
<div class="card">
    <table class="data-table"><thead><tr>'''
            for f in fields[:6]:
                if f == 'id': continue
                body += f'<th>{_field_cn_label(f)}</th>'
            body += '<th style="width:160px">操作</th></tr></thead>'
            body += f'''
        <tbody>{{% for item in {variable} %}}<tr>'''
            for f in fields[:6]:
                if f == 'id': continue
                body += f'<td>{{{{ item.{f} }}}}</td>'
            body += f'''
                <td><a class="btn btn-xs" href="/{detail_href}">查看</a> {edit_btn} {delete_btn}</td></tr>
            {{% else %}}<tr><td colspan="99"><div class="empty-state"><div class="empty-icon">📭</div><h3>暂无数据</h3><p>还没有任何记录</p></div></td></tr>
            {{% endfor %}}</tbody></table>
</div>'''
        else:
            body = f'''<h1>{project_name}</h1>
<div class="card">
    <p>{project_name} — {route_name}</p>
</div>'''

    elif page_type == 'detail':
        # === Detail page ===
        field_bits = ''.join(
            f'        <p><strong>{_field_cn_label(f)}:</strong> {{{{ {variable}.{f} }}}}</p>\n'
            for f in fields if f not in ('id',)
        ) if fields else f'        <p>{{{{ {variable} }}}}</p>\n'

        edit_btn = ''
        delete_btn = ''
        edit_route = _find_route_by_type(config, model_name, 'edit')
        delete_route = _find_route_by_type(config, model_name, 'delete')
        if edit_route:
            raw_path = edit_route.get('path', '').lstrip('/').replace('<int:id>', f'{{{{{variable}.id}}}}')
            edit_btn = f'<a class="btn btn-primary btn-sm" href="/{raw_path}">编辑</a>'
        if delete_route:
            del_path = delete_route.get('path', '').lstrip('/').replace('<int:id>', f'{{{{{variable}.id}}}}')
            delete_btn = f'<form method="post" action="/{del_path}" style="display:inline" onsubmit="return confirm(\'确定删除?\')"><button class="btn btn-danger btn-sm" type="submit">删除</button></form>'

        body = f'''<div class="page-header"><h1>{title}</h1></div>
<div class="card">
{field_bits}</div>
<div class="form-actions">
    <a class="btn btn-secondary" href="/">返回列表</a>
    {edit_btn} {delete_btn}
</div>'''

    else:
        # === Generic / fallback ===
        body = f'''<h1>{title}</h1>
<div class="card">
    <p>{{{{ {variable} }}}}</p>
</div>'''

    return f'''{{% extends "base.html" %}}
{{% block title %}}{project_name}{{% endblock %}}
{{% block content %}}
{body}
{{% endblock %}}'''


def _make_blog_page_template(config: dict, route_name: str, route_def: dict, variable: str,
                             project_name: str, page_type: str, model_name: str,
                             model_def: dict, fields: list) -> str:
    """Generate richer Jinja pages for built-in blog templates."""
    route_lower = route_name.lower()
    create_route = _find_route_by_type(config, 'Article', 'create')
    create_path = create_route.get('path', '/articles/create') if create_route else '/articles/create'
    detail_route = _find_detail_route(config, 'Article')
    detail_path = detail_route.get('path', '/articles/<int:id>') if detail_route else '/articles/<int:id>'
    edit_route = _find_route_by_type(config, 'Article', 'edit')
    edit_path = edit_route.get('path', '/articles/<int:id>/edit') if edit_route else '/articles/<int:id>/edit'
    delete_route = _find_route_by_type(config, 'Article', 'delete')
    delete_path = delete_route.get('path', '/articles/<int:id>/delete') if delete_route else '/articles/<int:id>/delete'

    if page_type == 'create' or page_type == 'edit':
        title = '编辑文章' if page_type == 'edit' else '发布文章'
        value_prefix = variable if page_type == 'edit' else ''
        def value_attr(fname):
            return f' value="{{{{ {value_prefix}.{fname} }}}}"' if value_prefix and fname not in ('content', 'summary') else ''
        content_value = f'{{{{ {value_prefix}.content }}}}' if value_prefix else ''
        summary_value = f'{{{{ {value_prefix}.summary }}}}' if value_prefix else ''
        body = f'''<section class="compose-shell">
    <div class="compose-header">
        <p class="eyebrow">Compose</p>
        <h1>{title}</h1>
        <p>把标题、摘要、正文和标签一次写清楚，生成后的博客会自动保持统一阅读风格。</p>
    </div>
    <form method="post" class="compose-form">
        <div class="form-grid">
            <div class="form-group span-2"><label>标题</label><input class="form-control" name="title" required{value_attr('title')}></div>
            <div class="form-group"><label>作者</label><input class="form-control" name="author"{value_attr('author')}></div>
            <div class="form-group"><label>分类</label><input class="form-control" name="category"{value_attr('category')} placeholder="技术 / 随笔 / 资讯"></div>
            <div class="form-group span-2"><label>封面图 URL</label><input class="form-control" name="cover_url"{value_attr('cover_url')} placeholder="https://..."></div>
            <div class="form-group span-2"><label>标签</label><input class="form-control" name="tags"{value_attr('tags')} placeholder="多个标签用逗号分隔"></div>
            <div class="form-group span-2"><label>摘要</label><textarea class="form-control" name="summary" rows="3">{summary_value}</textarea></div>
            <div class="form-group span-2"><label>正文</label><textarea class="form-control article-editor" name="content" rows="12" required>{content_value}</textarea></div>
            <div class="form-group"><label>状态</label><input class="form-control" name="status"{value_attr('status')} placeholder="draft / published"></div>
        </div>
        <div class="form-actions">
            <button class="btn btn-primary" type="submit">保存文章</button>
            <a class="btn btn-secondary" href="/">返回首页</a>
        </div>
    </form>
</section>'''
    elif page_type == 'detail':
        item = variable
        edit_href = edit_path.replace('<int:id>', f'{{{{ {item}.id }}}}')
        delete_href = delete_path.replace('<int:id>', f'{{{{ {item}.id }}}}')
        body = f'''<article class="article-detail">
    <header class="article-hero">
        <p class="eyebrow">{{{{ {item}.category or 'Article' }}}}</p>
        <h1>{{{{ {item}.title }}}}</h1>
        <div class="article-meta">
            <span>{{{{ {item}.author or '匿名作者' }}}}</span>
            <span>{{{{ {item}.created_at or '' }}}}</span>
            <span>{{{{ {item}.status or 'published' }}}}</span>
        </div>
        {{% if {item}.cover_url %}}<img class="article-cover" src="{{{{ {item}.cover_url }}}}" alt="{{{{ {item}.title }}}}">{{% endif %}}
    </header>
    <div class="article-layout">
        <main class="article-body">
            {{% if {item}.summary %}}<blockquote>{{{{ {item}.summary }}}}</blockquote>{{% endif %}}
            <div class="prose">{{{{ {item}.content }}}}</div>
            <div class="tag-row">
                {{% for tag in ({item}.tags or '').split(',') if tag.strip() %}}<span class="tag">{{{{ tag.strip() }}}}</span>{{% endfor %}}
            </div>
        </main>
        <aside class="article-side">
            <a class="btn btn-primary btn-block" href="/{edit_href.lstrip('/')}">编辑文章</a>
            <form method="post" action="/{delete_href.lstrip('/')}" onsubmit="return confirm('确定删除这篇文章?')">
                <button class="btn btn-danger btn-block" type="submit">删除文章</button>
            </form>
            <a class="btn btn-secondary btn-block" href="/">返回文章列表</a>
        </aside>
    </div>
    <section class="comment-panel">
        <h2>读者讨论</h2>
        <div class="comment-empty">评论功能已在数据模型中预留，可以继续扩展提交表单和审核流程。</div>
    </section>
</article>'''
    else:
        page_title = '搜索结果' if 'search' in route_lower else ('分类文章' if 'category' in route_lower else '最新文章')
        body = f'''{{% block hero %}}
<section class="blog-hero">
    <div>
        <p class="eyebrow">Blog Studio</p>
        <h1>{project_name}</h1>
        <p>沉淀文章、分类、标签和评论，让内容站在生成后就有清晰的阅读结构。</p>
    </div>
    <form class="search-card" action="/search" method="get">
        <label>搜索文章</label>
        <div class="search-inline">
            <input name="q" placeholder="输入标题、标签或作者">
            <button class="btn btn-primary" type="submit">搜索</button>
        </div>
    </form>
</section>
{{% endblock %}}
<section class="content-toolbar">
    <div>
        <p class="eyebrow">Archive</p>
        <h2>{page_title}</h2>
    </div>
    <a class="btn btn-primary" href="{create_path}">发布文章</a>
</section>
<section class="article-grid">
    {{% for item in {variable} %}}
    <article class="article-card">
        {{% if item.cover_url %}}<img class="card-cover" src="{{{{ item.cover_url }}}}" alt="{{{{ item.title }}}}">{{% endif %}}
        <div class="card-body">
            <div class="article-meta">
                <span>{{{{ item.category or '未分类' }}}}</span>
                <span>{{{{ item.created_at or '' }}}}</span>
            </div>
            <h3><a href="/{detail_path.lstrip('/').replace('<int:id>', '{{ item.id }}')}">{{{{ item.title }}}}</a></h3>
            <p>{{{{ item.summary or item.content or '暂无摘要' }}}}</p>
            <div class="tag-row">
                {{% for tag in (item.tags or '').split(',') if tag.strip() %}}<span class="tag">{{{{ tag.strip() }}}}</span>{{% endfor %}}
            </div>
        </div>
    </article>
    {{% else %}}
    <div class="empty-state">
        <h3>还没有文章</h3>
        <p>先发布第一篇文章，模板会自动展示封面、摘要、分类和标签。</p>
        <a class="btn btn-primary" href="{create_path}">发布文章</a>
    </div>
    {{% endfor %}}
</section>'''

    return f'''{{% extends "base.html" %}}
{{% block title %}}{project_name}{{% endblock %}}
{{% block content %}}
{body}
{{% endblock %}}'''


def _find_detail_route(config: dict, model_name: str) -> dict:
    """Find a detail route for the given model in config routes."""
    if not model_name:
        return {}
    routes = config.get('routes') or {}
    prefix = model_name.lower()
    for rname, rdef in routes.items():
        rname_l = rname.lower()
        path = rdef.get('path') or ''
        if '<' in path and (rname_l.startswith(prefix + '_') or prefix in rname_l):
            return rdef
    return {}


def _find_route_by_type(config: dict, model_name: str, route_type: str) -> dict:
    """Find a route of given type (edit/delete) for the model."""
    if not model_name:
        return {}
    routes = config.get('routes') or {}
    prefix = model_name.lower()
    for rname, rdef in routes.items():
        rname_l = rname.lower()
        # Match: route name contains both the model name and the action type
        if route_type in rname_l and prefix in rname_l:
            return rdef
    return {}


def _field_cn_label(fname: str) -> str:
    """Convert an English field name to a Chinese display label."""
    mapping = {
        'title': '标题', 'name': '名称', 'content': '内容', 'description': '描述',
        'detail': '详情', 'summary': '摘要', 'notes': '备注',
        'email': '邮箱', 'phone': '电话', 'contact': '联系方式',
        'address': '地址', 'location': '位置',
        'price': '价格', 'amount': '金额', 'cost': '费用', 'salary': '薪资',
        'quantity': '数量', 'stock': '库存', 'capacity': '容量',
        'age': '年龄', 'score': '分数', 'rating': '评分',
        'username': '用户名', 'nickname': '昵称', 'password_hash': '密码',
        'status': '状态', 'type': '类型', 'category': '分类', 'tag': '标签',
        'date': '日期', 'time': '时间', 'deadline': '截止日期',
        'author': '作者', 'source': '来源',
        'priority': '优先级', 'level': '等级',
        'image_url': '图片', 'avatar_url': '头像', 'photo_url': '照片',
        'completed': '是否完成', 'is_active': '是否激活', 'is_public': '是否公开',
        'department': '部门', 'position': '职位',
        'employee_id': '工号', 'student_id': '学号',
        'gender': '性别', 'birthday': '生日',
        'isbn': 'ISBN', 'publisher': '出版社',
        'brand': '品牌', 'model': '型号', 'spec': '规格',
        'company': '公司', 'organization': '组织',
        'website': '网站', 'url': '链接',
        'created_at': '创建时间', 'updated_at': '更新时间',
    }
    if fname in mapping:
        return mapping[fname]
    # Fallback: humanize the snake_case name
    return fname.replace('_', ' ').title()


def _en_model_to_cn(name: str) -> str:
    """Convert an English model name to Chinese display name."""
    mapping = {
        'Book': '图书', 'Employee': '员工', 'Student': '学生',
        'Product': '商品', 'Order': '订单', 'Post': '文章', 'News': '新闻',
        'Task': '任务', 'Project': '项目', 'User': '用户', 'Member': '会员',
        'Customer': '客户', 'Supplier': '供应商', 'Comment': '评论',
        'Message': '留言', 'Feedback': '反馈', 'Invoice': '发票',
        'Event': '活动', 'Meeting': '会议', 'Note': '笔记', 'Document': '文档',
        'Contact': '联系人', 'Application': '申请', 'Approval': '审批',
        'Recipe': '食谱', 'Menu': '菜单', 'Music': '音乐', 'Video': '视频',
        'Image': '图片', 'Vehicle': '车辆', 'Device': '设备', 'Asset': '资产',
        'Contract': '合同', 'Survey': '问卷', 'Exam': '考试', 'Question': '试题',
        'Doctor': '医生', 'Patient': '病人', 'Appointment': '预约',
        'Room': '房间', 'Reservation': '预订', 'Dish': '菜品',
        'Pet': '宠物', 'Flower': '花卉', 'Plant': '植物',
        'Movie': '电影', 'Game': '游戏', 'Item': '项目',
    }
    return mapping.get(name, name)


def make_base_html(config: dict, layout: str = 'sidebar') -> str:
    """Generate base.html with different layouts: sidebar, topnav, blog, dashboard, landing, ecommerce, minimal."""
    project_name = config.get('project_name', 'Project')
    nav_links = _build_nav_links(config)

    if layout == 'minimal':
        return _make_minimal_base(project_name)
    elif layout == 'topnav':
        return _make_topnav_base(project_name, nav_links)
    elif layout == 'blog':
        return _make_blog_base(project_name, nav_links)
    elif layout == 'dashboard':
        return _make_dashboard_base(project_name, nav_links)
    elif layout == 'landing':
        return _make_landing_base(project_name, nav_links)
    elif layout == 'ecommerce':
        return _make_ecommerce_base(project_name, nav_links)
    else:
        return _make_sidebar_base(project_name, nav_links)


def _build_nav_links(config: dict) -> str:
    """Build navigation links HTML from routes config."""
    links = ''
    for name, rdef in (config.get('routes') or {}).items():
        if not rdef.get('template'):
            continue
        path = rdef.get('path') or '/'
        if '<' in path:
            continue
        label_src = name if rdef.get('variable', '') in ('form', 'data', 'title') else (rdef.get('variable') or name)
        label = str(label_src).replace('_', ' ').title()
        for suffix in [' List', ' Create', ' Form']:
            if label.endswith(suffix):
                label = label[:-len(suffix)]
                break
        links += f'        <a href="{path}">{label}</a>\n'
    return links


def _make_sidebar_base(project_name: str, nav_links: str) -> str:
    """Sidebar layout: fixed left sidebar + top header + main content."""
    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{% block title %}}{project_name}{{% endblock %}}</title>
    <link rel="stylesheet" href="{{{{ url_for('static', filename='style.css') }}}}">
</head>
<body>
    <nav class="sidebar">
        <div class="brand">{project_name}</div>
        <div class="nav-label">导航</div>
{nav_links}        <div class="sidebar-footer">
            <div class="avatar">{{{{ project_name[0] }}}}</div>
            <span>管理员</span>
        </div>
    </nav>
    <div class="main-wrapper">
        <div class="topbar">
            <div class="breadcrumb">首页 / <span>浏览</span></div>
            <div class="actions"></div>
        </div>
        <div class="container">
            {{% with messages = get_flashed_messages() %}}
            {{% if messages %}}
            <div class="alert alert-success">{{{{ messages[0] }}}}</div>
            {{% endif %}}
            {{% endwith %}}
            {{% block content %}}{{% endblock %}}
        </div>
        <footer class="app-footer">
            <p>Powered by Draco</p>
        </footer>
    </div>
</body>
</html>'''


def _make_topnav_base(project_name: str, nav_links: str) -> str:
    """Top nav layout: sticky top bar + full-width content."""
    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{% block title %}}{project_name}{{% endblock %}}</title>
    <link rel="stylesheet" href="{{{{ url_for('static', filename='style.css') }}}}">
</head>
<body>
    <nav>
        <div class="brand">{project_name}</div>
{nav_links}    </nav>
    <div class="main-wrapper">
        <div class="container">
            {{% with messages = get_flashed_messages() %}}
            {{% if messages %}}
            <div class="alert alert-success">{{{{ messages[0] }}}}</div>
            {{% endif %}}
            {{% endwith %}}
            {{% block content %}}{{% endblock %}}
        </div>
        <footer>
            <p>Powered by Draco</p>
        </footer>
    </div>
</body>
</html>'''


def _make_topnav_base(project_name: str, nav_links: str) -> str:
    """Top nav layout: sticky top bar + full-width content."""
    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{% block title %}}{project_name}{{% endblock %}}</title>
    <link rel="stylesheet" href="{{{{ url_for('static', filename='style.css') }}}}">
</head>
<body>
    <nav>
        <a href="/" class="brand">{project_name}</a>
{nav_links}        <div class="nav-right"></div>
    </nav>
    <div class="container">
        {{% with messages = get_flashed_messages() %}}
        {{% if messages %}}
        <div class="alert alert-success">{{{{ messages[0] }}}}</div>
        {{% endif %}}
        {{% endwith %}}
        {{% block content %}}{{% endblock %}}
    </div>
    <footer>
        <p>Powered by Draco</p>
    </footer>
</body>
</html>'''


def _make_blog_base(project_name: str, nav_links: str) -> str:
    """Blog layout: sticky top bar + hero area + content + sidebar-like tags."""
    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{% block title %}}{project_name}{{% endblock %}}</title>
    <link rel="stylesheet" href="{{{{ url_for('static', filename='style.css') }}}}">
</head>
<body>
    <nav>
        <a href="/" class="brand">{project_name}</a>
{nav_links}    </nav>
    <div class="container">
        {{% with messages = get_flashed_messages() %}}
        {{% if messages %}}
        <div class="alert alert-success">{{{{ messages[0] }}}}</div>
        {{% endif %}}
        {{% endwith %}}
        {{% block hero %}}{{% endblock %}}
        {{% block content %}}{{% endblock %}}
    </div>
    <footer>
        <p>Powered by Draco</p>
    </footer>
</body>
</html>'''


def _make_dashboard_base(project_name: str, nav_links: str) -> str:
    """Dashboard layout: dark top bar + full-width stats + charts area."""
    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{% block title %}}{project_name}{{% endblock %}}</title>
    <link rel="stylesheet" href="{{{{ url_for('static', filename='style.css') }}}}">
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.5.0/dist/echarts.min.js"></script>
</head>
<body>
    <nav>
        <a href="/" class="brand">{project_name}</a>
{nav_links}    </nav>
    <div class="container">
        {{% with messages = get_flashed_messages() %}}
        {{% if messages %}}
        <div class="alert alert-success">{{{{ messages[0] }}}}</div>
        {{% endif %}}
        {{% endwith %}}
        {{% block stats %}}{{% endblock %}}
        {{% block content %}}{{% endblock %}}
    </div>
    <footer>
        <p>Powered by Draco</p>
    </footer>
</body>
</html>'''


def _make_minimal_base(project_name: str) -> str:
    """Minimal layout for API services (no complex nav)."""
    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{project_name} API</title>
    <link rel="stylesheet" href="{{{{ url_for('static', filename='style.css') }}}}">
</head>
<body>
    <h1>{project_name} API</h1>
    {{% block content %}}{{% endblock %}}
</body>
</html>'''


def _make_landing_base(project_name: str, nav_links: str) -> str:
    """Landing page layout: sticky header, full-width hero and sections, footer."""
    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{% block title %}}{project_name}{{% endblock %}}</title>
    <link rel="stylesheet" href="{{{{ url_for('static', filename='style.css') }}}}">
</head>
<body>
    <header class="site-header">
        <div class="header-inner">
            <a href="/" class="logo">{project_name}</a>
            <nav>
{nav_links}            </nav>
            <a href="/contact" class="btn btn-primary btn-sm">联系我们</a>
        </div>
    </header>
    {{% block content %}}{{% endblock %}}
    <footer class="site-footer">
        <div class="footer-inner">
            <div>
                <h4>{project_name}</h4>
                <a href="/">首页</a>
                <a href="/features">功能</a>
                <a href="/pricing">定价</a>
            </div>
            <div>
                <h4>关于</h4>
                <a href="#">关于我们</a>
                <a href="#">联系方式</a>
            </div>
        </div>
        <div class="copyright">Powered by Draco</div>
    </footer>
</body>
</html>'''


def _make_ecommerce_base(project_name: str, nav_links: str) -> str:
    """Ecommerce layout: header + search + category nav + product grid + footer."""
    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{% block title %}}{project_name}{{% endblock %}}</title>
    <link rel="stylesheet" href="{{{{ url_for('static', filename='style.css') }}}}">
</head>
<body>
    <header class="site-header">
        <div class="header-inner">
            <a href="/" class="logo">{project_name}</a>
            <div class="search-box">
                <span class="search-icon">🔍</span>
                <input type="text" placeholder="搜索商品...">
            </div>
            <div class="header-actions">
                <nav style="display:flex;gap:16px">
{nav_links}                </nav>
                <a href="/cart" class="cart-btn">🛒<span class="cart-count">0</span></a>
            </div>
        </div>
    </header>
    <main>
        {{% block content %}}{{% endblock %}}
    </main>
    <footer class="site-footer">
        <div class="footer-inner">
            <div><h4>商品分类</h4><a href="/">全部商品</a></div>
            <div><h4>客户服务</h4><a href="#">帮助中心</a></div>
            <div><h4>关于我们</h4><a href="#">公司介绍</a></div>
        </div>
        <div class="copyright">Powered by Draco</div>
    </footer>
</body>
</html>'''



# ═══════════════════════════════════════════════════════
#  方向二：前后端分离 — 后端 REST API + 前端 Vite 项目
# ═══════════════════════════════════════════════════════

def make_separated_backend_py(config: dict) -> str:
    """Generate a Flask REST API backend (JSON only, CORS enabled)."""
    routes = config.get('routes') or {}
    models = config.get('models') or {}
    model_imports = ', '.join(_sanitize_identifier(k) for k in models.keys())
    project_name = config.get('project_name', 'project')

    lines = [
        'import os',
        'from flask import Flask, request, jsonify',
        'from flask_cors import CORS',
        'from config import Config',
        'from models import db' + (f', {model_imports}' if model_imports else ''),
        '',
        '',
        'def create_app():',
        '    app = Flask(__name__)',
        '    app.config.from_object(Config)',
        '    CORS(app)',
        '    db.init_app(app)',
        '',
        '    with app.app_context():',
        '        db.create_all()',
        '',
    ]

    for route_name, route_def in routes.items():
        method_text = (route_def.get('method') or 'GET').upper()
        methods = [m.strip() for m in method_text.split('|') if m.strip()]
        path = route_def.get('path') or '/'
        func_name = _sanitize_identifier(route_name)
        args = _route_args(path)
        args_text = ', '.join(args)
        methods_repr = ', '.join(repr(m) for m in methods)
        page_type = _classify_page(route_name, route_def)
        model_name, model_def = _match_model_for_route(route_name, models)
        fields = list((model_def.get('fields') or {}).keys()) if model_def else []

        lines.append(f"    @app.route({_literal(path)}, methods=[{methods_repr}])")
        lines.append(f"    def {func_name}({args_text}):")

        # --- DELETE ---
        if 'DELETE' in methods and args:
            lines.extend([
                f'        item = {model_name}.query.get_or_404({args[0]})',
                '        db.session.delete(item)',
                '        db.session.commit()',
                "        return jsonify({'ok': True, 'message': '删除成功'})",
                '',
            ])
            continue

        # --- Detail: GET /model/<id> ---
        if page_type == 'detail' and model_name and args:
            lines.extend([
                f'        item = {model_name}.query.get_or_404({args[0]})',
                f'        return jsonify(item.to_dict())',
                '',
            ])
            continue

        # --- Edit: PUT /model/<id> ---
        if page_type == 'edit' and model_name and args:
            lines.extend([
                f'        item = {model_name}.query.get_or_404({args[0]})',
                '        data = request.get_json(force=True) or {}',
            ])
            for fname in fields:
                if fname in ('id', 'created_at', 'updated_at'):
                    continue
                safe = _sanitize_identifier(fname)
                ftype = str((model_def.get('fields') or {}).get(fname, '')).lower()
                lines.append(f"        if '{fname}' in data: item.{safe} = {_json_getter(fname, ftype)}")
            lines.extend([
                '        db.session.commit()',
                f"        return jsonify(item.to_dict())",
                '',
            ])
            continue

        # --- Create: POST /model ---
        if page_type == 'create' and model_name:
            lines.extend([
                '        data = request.get_json(force=True) or {}',
                f'        item = {model_name}()',
            ])
            for fname in fields:
                if fname in ('id', 'created_at', 'updated_at'):
                    continue
                safe = _sanitize_identifier(fname)
                ftype = str((model_def.get('fields') or {}).get(fname, '')).lower()
                lines.append(f"        if '{fname}' in data: item.{safe} = {_json_getter(fname, ftype)}")
            lines.extend([
                '        db.session.add(item)',
                '        db.session.commit()',
                f"        return jsonify(item.to_dict()), 201",
                '',
            ])
            continue

        # --- List: GET / ---
        if page_type == 'list' and model_name:
            model_key = _sanitize_identifier(model_name)
            order_by = f'{model_key}.id.desc()'
            if 'created_at' in fields:
                order_by = f'{model_key}.created_at.desc()'
            lines.extend([
                f'        items = {model_key}.query.order_by({order_by}).all()',
                f"        return jsonify([item.to_dict() for item in items])",
                '',
            ])
            continue

        # --- Fallback ---
        lines.extend([
            "        return jsonify({'ok': True})",
            '',
        ])

    lines.extend([
        '    return app',
        '',
        '',
        "if __name__ == '__main__':",
        '    app = create_app()',
        "    port = int(os.environ.get('FLASK_RUN_PORT', '5000'))",
        "    app.run(host='127.0.0.1', port=port, debug=True, use_reloader=False)",
        '',
    ])
    return '\n'.join(lines)


def make_separated_models_py(config: dict) -> str:
    """Generate models.py with to_dict() method for JSON serialization."""
    models = config.get('models', {})
    lines = [
        'from datetime import datetime',
        'from flask_sqlalchemy import SQLAlchemy',
        '',
        'db = SQLAlchemy()',
        '',
    ]

    for class_name, model_def in models.items():
        safe_class = _sanitize_identifier(class_name)
        table = model_def.get('table', safe_class.lower())
        fields = model_def.get('fields', {})

        lines.append(f'class {safe_class}(db.Model):')
        lines.append(f"    __tablename__ = '{table}'")
        lines.append('    id = db.Column(db.Integer, primary_key=True)')

        for field_name, field_type in fields.items():
            safe_field = _sanitize_identifier(field_name)
            col = _map_field(field_name, field_type)
            lines.append(f'    {safe_field} = {col}')

        lines.append('')
        lines.append('    def to_dict(self):')
        dict_fields = ["'id': self.id"]
        for fname in fields.keys():
            safe_f = _sanitize_identifier(fname)
            dict_fields.append(f"'{fname}': self.{safe_f}")
        lines.append('        return {' + ', '.join(dict_fields) + '}')

        lines.append('')
        lines.append('    def __repr__(self):')
        first_fields = [f'self.{_sanitize_identifier(f)}' for f in list(fields.keys())[:3]]
        fields_repr = ', '.join(first_fields) if first_fields else 'self.id'
        lines.append(f"        return f'<{safe_class} {{{fields_repr}}}>'")
        lines.append('')

    return '\n'.join(lines)


def _json_getter(fname: str, ftype: str) -> str:
    ftype_l = ftype.lower()
    if 'bool' in ftype_l:
        return f"bool(data.get('{fname}'))"
    if 'int' in ftype_l:
        return f"int(data.get('{fname}', 0))"
    if 'float' in ftype_l:
        return f"float(data.get('{fname}', 0.0))"
    return f"data.get('{fname}', '').strip()"


def make_separated_requirements_txt(config: dict) -> str:
    features = config.get('features', [])
    deps = ['flask>=3.0.0', 'flask-sqlalchemy>=3.1.0', 'flask-cors>=4.0.0', 'python-dotenv>=1.0.0']
    if any(kw in str(features).lower() for kw in ['auth', 'login', 'password']):
        deps.append('werkzeug>=3.0.0')
    return '\n'.join(deps) + '\n'
