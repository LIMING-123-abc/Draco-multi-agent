"""
方向二：前后端分离 — 后端 REST API + 前端 Vite 项目生成器。
"""
import json
import os
import re


def _sanitize_identifier(name: str) -> str:
    if not name:
        return 'unnamed'
    name = re.sub(r'[^a-zA-Z0-9_]', '_', name)
    if name and name[0].isdigit():
        name = '_' + name
    import keyword
    if keyword.iskeyword(name):
        name = name + '_'
    return name or 'unnamed'


def _literal(value):
    return repr(value)


def _route_args(path: str) -> list:
    return re.findall(r'<(?:int:)?([a-zA-Z_][a-zA-Z0-9_]*)>', path or '')


def _classify_page(route_name: str, route_def: dict) -> str:
    method = (route_def.get('method') or 'GET').upper()
    path = route_def.get('path') or '/'
    has_post = 'POST' in method
    has_path_id = '<' in path
    name_lower = route_name.lower()

    if 'DELETE' in method or 'delete' in name_lower:
        return 'delete'
    if has_post and has_path_id:
        return 'edit'
    if has_post and not has_path_id:
        return 'create'
    if not has_post and has_path_id:
        return 'detail'
    if not has_post and not has_path_id:
        return 'list'
    return 'generic'


def _match_model_for_route(route_name: str, models: dict) -> tuple:
    if not models:
        return None, {}
    route_lower = route_name.lower()
    for mname, mdef in models.items():
        prefix = mname.lower()
        if route_lower.startswith(prefix + '_') or route_lower == prefix:
            return mname, mdef
    for mname, mdef in models.items():
        if mname.lower() in route_lower:
            return mname, mdef
    first = next(iter(models.items()))
    return first


def _map_field(name: str, ftype: str) -> str:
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


def _json_getter(fname: str, ftype: str) -> str:
    ftype_l = ftype.lower()
    if 'bool' in ftype_l:
        return f"bool(data.get('{fname}'))"
    if 'int' in ftype_l:
        return f"int(data.get('{fname}', 0))"
    if 'float' in ftype_l:
        return f"float(data.get('{fname}', 0.0))"
    return f"data.get('{fname}', '').strip()"


def _en_model_to_cn(name: str) -> str:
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


def _field_cn_label(fname: str) -> str:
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
    return fname.replace('_', ' ').title()


# ═══════════════════════════════════════════════
#  Backend generators (Flask REST API)
# ═══════════════════════════════════════════════

def make_separated_backend_py(config: dict) -> str:
    """Generate Flask REST API app.py with CORS and JSON endpoints."""
    routes = config.get('routes') or {}
    models = config.get('models') or {}
    model_imports = ', '.join(_sanitize_identifier(k) for k in models.keys())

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
        page_type = _classify_page(route_name, route_def)
        model_name, model_def = _match_model_for_route(route_name, models)
        fields = list((model_def.get('fields') or {}).keys()) if model_def else []

        # RESTful routing — override config path/method with standard conventions
        if page_type in ('list', 'create'):
            api_path = '/api/'
            methods = ['GET'] if page_type == 'list' else ['POST']
            args = []
        elif page_type in ('detail', 'edit', 'delete'):
            api_path = '/api/<int:id>'
            methods = {'detail': ['GET'], 'edit': ['PUT'], 'delete': ['DELETE']}[page_type]
            args = ['id']
        else:
            api_path = '/api' + (route_def.get('path') or '/')
            methods = [m.strip() for m in (route_def.get('method') or 'GET').upper().split('|') if m.strip()]
            args = _route_args(route_def.get('path') or '/')

        func_name = _sanitize_identifier(route_name)
        args_text = ', '.join(args)
        methods_repr = ', '.join(repr(m) for m in methods)

        lines.append(f"    @app.route({_literal(api_path)}, methods=[{methods_repr}])")
        lines.append(f"    def {func_name}({args_text}):")

        # DELETE
        if page_type == 'delete' and model_name and args:
            lines.append(f'        item = {model_name}.query.get_or_404({args[0]})')
            lines.append('        db.session.delete(item)')
            lines.append('        db.session.commit()')
            lines.append("        return jsonify({'ok': True, 'message': '删除成功'})")
            lines.append('')
            continue

        # Detail
        if page_type == 'detail' and model_name and args:
            lines.append(f'        item = {model_name}.query.get_or_404({args[0]})')
            lines.append('        return jsonify(item.to_dict())')
            lines.append('')
            continue

        # Edit (PUT)
        if page_type == 'edit' and model_name and args:
            lines.append(f'        item = {model_name}.query.get_or_404({args[0]})')
            lines.append('        data = request.get_json(force=True) or {}')
            for fname in fields:
                if fname in ('id', 'created_at', 'updated_at'):
                    continue
                safe = _sanitize_identifier(fname)
                ftype = str((model_def.get('fields') or {}).get(fname, '')).lower()
                lines.append(f"        if '{fname}' in data: item.{safe} = {_json_getter(fname, ftype)}")
            lines.append('        db.session.commit()')
            lines.append('        return jsonify(item.to_dict())')
            lines.append('')
            continue

        # Create (POST)
        if page_type == 'create' and model_name:
            lines.append('        data = request.get_json(force=True) or {}')
            lines.append(f'        item = {model_name}()')
            for fname in fields:
                if fname in ('id', 'created_at', 'updated_at'):
                    continue
                safe = _sanitize_identifier(fname)
                ftype = str((model_def.get('fields') or {}).get(fname, '')).lower()
                lines.append(f"        if '{fname}' in data: item.{safe} = {_json_getter(fname, ftype)}")
            lines.append('        db.session.add(item)')
            lines.append('        db.session.commit()')
            lines.append('        return jsonify(item.to_dict()), 201')
            lines.append('')
            continue

        # List
        if page_type == 'list' and model_name:
            model_key = _sanitize_identifier(model_name)
            order_by = f'{model_key}.id.desc()'
            if 'created_at' in fields:
                order_by = f'{model_key}.created_at.desc()'
            lines.append(f'        items = {model_key}.query.order_by({order_by}).all()')
            lines.append('        return jsonify([item.to_dict() for item in items])')
            lines.append('')
            continue

        lines.append("        return jsonify({'ok': True})")
        lines.append('')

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
    """Generate models.py with to_dict() for JSON serialization."""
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


def make_separated_requirements_txt(config: dict) -> str:
    features = config.get('features', [])
    deps = ['flask>=3.0.0', 'flask-sqlalchemy>=3.1.0', 'flask-cors>=4.0.0', 'python-dotenv>=1.0.0']
    if any(kw in str(features).lower() for kw in ['auth', 'login', 'password']):
        deps.append('werkzeug>=3.0.0')
    return '\n'.join(deps) + '\n'


def make_separated_config_py(config: dict) -> str:
    """Same as monolith config but for separated backend."""
    return '''import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    BASEDIR = os.path.abspath(os.path.dirname(__file__))
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', f"sqlite:///{os.path.join(BASEDIR, 'app.db')}")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
'''


def make_separated_readme_md(config: dict) -> str:
    project_name = config.get('project_name', 'Project')
    summary = config.get('project_summary', '')
    routes = config.get('routes', {})
    models = config.get('models', {})

    route_list = '\n'.join(f'| {name} | {r.get("method","GET")} | {r.get("path","/")} |'
                          for name, r in routes.items())
    model_list = '\n'.join(f'| {name} | {m.get("table","")} | {len(m.get("fields",{}))} fields |'
                          for name, m in models.items())

    return f'''# {project_name}

> {summary}

## 项目结构
```
{project_name}/
├── backend/
│   ├── app.py          # Flask REST API
│   ├── config.py
│   ├── models.py
│   └── requirements.txt
└── frontend/
    ├── package.json     # Vite 项目
    ├── vite.config.js
    ├── index.html
    └── src/
        ├── main.js      # 前端逻辑 (原生 JS SPA)
        └── style.css    # 样式
```

## 环境要求
- Python 3.9+
- Node.js 18+（前端开发需要）

## 后端（在 PyCharm 中运行）

在 PyCharm 终端中依次执行：

```bash
cd backend
python -m venv venv
venv\\Scripts\\activate
pip install -r requirements.txt
python app.py
```

后端启动后运行在 http://127.0.0.1:5000

## 前端（在 VS Code 中运行）

在 VS Code 终端中依次执行：

```bash
cd frontend
npm install
npm run dev
```

前端启动后运行在 http://127.0.0.1:3000，已配置 API 代理转发到后端 :5000。

## API 路由
| Name | Method | Path |
|------|--------|------|
{route_list}

## 数据模型
| Class | Table | Fields |
|-------|-------|--------|
{model_list}
'''


# ═══════════════════════════════════════════════
#  Frontend generators (Vite + vanilla JS SPA)
# ═══════════════════════════════════════════════

FRONTEND_CSS = """/* Draco Frontend */
:root{--primary:#6366f1;--primary-dark:#4f46e5;--bg:#f8fafc;--card-bg:#fff;--text:#1e293b;--text-light:#64748b;--border:#e2e8f0;--success:#10b981;--error:#ef4444;--radius:12px;--shadow:0 1px 3px rgba(0,0,0,.08)}
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Segoe UI',system-ui,sans-serif;background:var(--bg);color:var(--text);line-height:1.6;min-height:100vh}
.container{max-width:1100px;margin:0 auto;padding:32px 24px}
h1{font-size:28px;font-weight:700;margin-bottom:24px;background:linear-gradient(135deg,var(--primary),#06b6d4);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
.card{background:var(--card-bg);border-radius:var(--radius);box-shadow:var(--shadow);padding:24px;margin-bottom:16px;border:1px solid var(--border)}
.toolbar{display:flex;gap:12px;margin-bottom:20px;flex-wrap:wrap}
.btn{display:inline-block;padding:10px 20px;border-radius:8px;border:none;cursor:pointer;font-size:14px;font-weight:500;text-decoration:none;transition:.2s}
.btn-primary{background:var(--primary);color:#fff}.btn-primary:hover{background:var(--primary-dark)}
.btn-danger{background:var(--error);color:#fff}.btn-danger:hover{opacity:.9}
.btn-sm{padding:6px 14px;font-size:13px}
input,textarea,select{width:100%;padding:10px 14px;border:1px solid var(--border);border-radius:8px;font-size:14px}
input:focus,textarea:focus{outline:none;border-color:var(--primary);box-shadow:0 0 0 3px rgba(99,102,241,.15)}
label{display:block;font-size:13px;font-weight:500;color:var(--text-light);margin-bottom:4px;margin-top:12px}
table{width:100%;border-collapse:collapse;margin-top:12px}th,td{padding:12px;text-align:left;border-bottom:1px solid var(--border)}th{background:var(--bg);font-weight:600;color:var(--text-light);font-size:12px;text-transform:uppercase}
.form-actions{display:flex;gap:10px;margin-top:20px}
.modal-overlay{display:none;position:fixed;inset:0;background:rgba(0,0,0,.4);z-index:1000;align-items:center;justify-content:center}
.modal-overlay.active{display:flex}
.modal{background:var(--card-bg);border-radius:var(--radius);padding:32px;width:90%;max-width:500px;box-shadow:0 20px 60px rgba(0,0,0,.2)}
.modal h2{margin-bottom:20px}
.alert{padding:14px 18px;border-radius:8px;margin-bottom:16px;font-size:14px}
.alert-success{background:#ecfdf5;color:#065f46;border:1px solid #a7f3d0}
.alert-error{background:#fef2f2;color:#991b1b;border:1px solid #fecaca}
.empty{text-align:center;padding:48px;color:var(--text-light)}
@media(max-width:768px){.container{padding:16px}}
"""


def make_frontend_package_json(config: dict) -> str:
    project_name = config.get('project_name', 'project')
    return json.dumps({
        "name": f"{project_name}-frontend",
        "private": True,
        "version": "1.0.0",
        "scripts": {"dev": "vite", "build": "vite build"},
        "devDependencies": {"vite": "^5.0.0"}
    }, indent=2, ensure_ascii=False) + '\n'


def make_frontend_vite_config(config: dict) -> str:
    return """import { defineConfig } from 'vite'

export default defineConfig({
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true,
      }
    }
  }
})
"""


def make_frontend_index_html(config: dict) -> str:
    project_name = config.get('project_name', 'project')
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{project_name}</title>
  <link rel="stylesheet" href="/src/style.css">
</head>
<body>
  <div id="app"></div>
  <script type="module" src="/src/main.js"></script>
</body>
</html>
"""


def make_frontend_main_js(config: dict) -> str:
    """Generate complete SPA main.js with CRUD operations."""
    models = config.get('models') or {}
    model_name = list(models.keys())[0] if models else 'Item'
    model_def = models.get(model_name, {})
    fields = list((model_def.get('fields') or {}).keys())
    cn_name = _en_model_to_cn(model_name)
    field_list = [f for f in fields if f not in ('id', 'created_at', 'updated_at')]
    if not field_list:
        field_list = ['name', 'description']
    project_name = config.get('project_name', 'project')

    # Build table headers
    th_fields = ''.join(f'<th>{_field_cn_label(f)}</th>' for f in field_list)

    # Build table row template
    td_cells = ''.join(f'<td>${{item.{f}}}</td>' for f in field_list)

    # Build form fields HTML
    form_parts = []
    for fname in field_list:
        cn_label = _field_cn_label(fname)
        ftype = str((model_def.get('fields') or {}).get(fname, '')).lower()
        fid = f'field-{fname}'
        if 'text' in ftype:
            form_parts.append(f'      <label>{cn_label}</label><textarea id="{fid}" rows="4"></textarea>')
        elif 'int' in ftype or 'float' in ftype:
            form_parts.append(f'      <label>{cn_label}</label><input type="number" id="{fid}">')
        else:
            form_parts.append(f'      <label>{cn_label}</label><input type="text" id="{fid}">')
    form_fields_html = '\n'.join(form_parts)

    # Build form data object
    form_data_obj = ', '.join(f"{f}: document.getElementById('field-{f}').value" for f in field_list)

    # Build edit fill lines
    edit_fill = '\n'.join(f"    document.getElementById('field-{f}').value = item.{f} || '';" for f in field_list)

    # Build clear form lines
    clear_form = '\n'.join(f"  document.getElementById('field-{f}').value = '';" for f in field_list)

    BT = '`'

    return f"""// {project_name} — Draco Generated SPA
const API = '/api';

let items = [];
let editingId = null;

document.addEventListener('DOMContentLoaded', () => {{
  renderApp();
  loadItems();
}});

function renderApp() {{
  document.getElementById('app').innerHTML = {BT}
    <div class="container">
      <h1>{cn_name}管理</h1>
      <div id="msg"></div>
      <div class="toolbar">
        <button class="btn btn-primary" onclick="showCreate()">+ 新增{cn_name}</button>
      </div>
      <div class="card">
        <table>
          <thead><tr><th>ID</th>{th_fields}<th>操作</th></tr></thead>
          <tbody id="list-body"><tr><td colspan="100" class="empty">加载中...</td></tr></tbody>
        </table>
      </div>
    </div>
    <div class="modal-overlay" id="modal">
      <div class="modal">
        <h2 id="modal-title">新增{cn_name}</h2>
{form_fields_html}
        <div class="form-actions">
          <button class="btn btn-primary" onclick="saveItem()">保存</button>
          <button class="btn" onclick="closeModal()">取消</button>
        </div>
      </div>
    </div>
  {BT};
}}

async function loadItems() {{
  try {{
    const r = await fetch(`${{API}}/`);
    items = await r.json();
    renderList();
  }} catch(e) {{
    showMsg('error', '加载失败: ' + e.message);
  }}
}}

function renderList() {{
  const tbody = document.getElementById('list-body');
  if (!items.length) {{
    tbody.innerHTML = '<tr><td colspan="100" class="empty">暂无记录</td></tr>';
    return;
  }}
  tbody.innerHTML = items.map(item => {BT}
    <tr>
      <td>${{item.id}}</td>
      {td_cells}
      <td>
        <button class="btn btn-sm" onclick="showEdit(${{item.id}})">编辑</button>
        <button class="btn btn-sm btn-danger" onclick="deleteItem(${{item.id}})">删除</button>
      </td>
    </tr>
  {BT}).join('');
}}

function showCreate() {{
  editingId = null;
  document.getElementById('modal-title').textContent = '新增{cn_name}';
{clear_form}
  document.getElementById('modal').classList.add('active');
}}

function showEdit(id) {{
  const item = items.find(i => i.id === id);
  if (!item) return;
  editingId = id;
  document.getElementById('modal-title').textContent = '编辑{cn_name}';
{edit_fill}
  document.getElementById('modal').classList.add('active');
}}

function closeModal() {{
  document.getElementById('modal').classList.remove('active');
}}

async function saveItem() {{
  const data = {{ {form_data_obj} }};
  try {{
    let r;
    if (editingId) {{
      r = await fetch(`${{API}}/${{editingId}}`, {{
        method: 'PUT', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify(data)
      }});
    }} else {{
      r = await fetch(`${{API}}/`, {{
        method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify(data)
      }});
    }}
    if (r.ok) {{
      closeModal();
      showMsg('success', editingId ? '更新成功' : '创建成功');
      loadItems();
    }} else {{
      const err = await r.json();
      showMsg('error', err.error || '操作失败');
    }}
  }} catch(e) {{
    showMsg('error', '请求失败: ' + e.message);
  }}
}}

async function deleteItem(id) {{
  if (!confirm('确定删除？')) return;
  try {{
    const r = await fetch(`${{API}}/${{id}}`, {{ method: 'DELETE' }});
    if (r.ok) {{
      showMsg('success', '删除成功');
      loadItems();
    }}
  }} catch(e) {{
    showMsg('error', '删除失败: ' + e.message);
  }}
}}

function showMsg(type, text) {{
  const el = document.getElementById('msg');
  if (el) {{
    el.innerHTML = {BT}<div class="alert alert-${{type === 'error' ? 'error' : 'success'}}">${{text}}</div>{BT};
    setTimeout(() => {{ el.innerHTML = ''; }}, 3000);
  }}
}}
"""


def make_frontend_style_css() -> str:
    return FRONTEND_CSS


def generate_frontend_files(config: dict, frontend_dir: str) -> list:
    """Generate all frontend project files. Returns [(relpath, content), ...]."""
    os.makedirs(os.path.join(frontend_dir, 'src'), exist_ok=True)
    files = [
        ('package.json', make_frontend_package_json(config)),
        ('vite.config.js', make_frontend_vite_config(config)),
        ('index.html', make_frontend_index_html(config)),
        ('src/main.js', make_frontend_main_js(config)),
        ('src/style.css', make_frontend_style_css()),
    ]
    written = []
    for relpath, content in files:
        full = os.path.join(frontend_dir, relpath)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'w', encoding='utf-8') as f:
            f.write(content)
        written.append((f'frontend/{relpath}', content))
    return written


