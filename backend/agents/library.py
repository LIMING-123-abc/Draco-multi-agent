"""
预置Agent库 — 20个经过验证的Agent模板，覆盖Web项目全方面。
每个Agent: name + emoji + 系统提示词(含代码模板) + 输出文件 + 触发条件。
Planner选择Agent + 生成config → Agent按config填空 → 稳定产出。
"""

# ═══════════════════════════════════════════════════════
#  共享CSS样式 — 所有模板Agent共用，现代精美风格
# ═══════════════════════════════════════════════════════

SHARED_CSS = """/* Modern UI Styles — Draco Generated */
:root {
  --primary: #6366f1; --primary-dark: #4f46e5; --accent: #06b6d4;
  --bg: #f8fafc; --card-bg: #ffffff; --text: #1e293b; --text-light: #64748b;
  --border: #e2e8f0; --success: #10b981; --warning: #f59e0b; --error: #ef4444;
  --radius: 12px; --shadow: 0 1px 3px rgba(0,0,0,.08), 0 1px 2px rgba(0,0,0,.06);
  --shadow-lg: 0 10px 25px rgba(0,0,0,.1);
}
* { margin:0; padding:0; box-sizing:border-box; }
body { font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); line-height:1.6; min-height:100vh; }
nav { background: linear-gradient(135deg, var(--primary), var(--primary-dark)); padding:0 24px; display:flex; align-items:center; height:60px; box-shadow: var(--shadow-lg); }
nav a { color:#fff; text-decoration:none; padding:8px 16px; border-radius:8px; margin:0 4px; font-size:14px; transition:background .2s; }
nav a:hover { background:rgba(255,255,255,.15); }
nav .brand { font-size:18px; font-weight:700; margin-right:auto; letter-spacing:-0.5px; }
.container { max-width:1100px; margin:0 auto; padding:32px 24px; }
.card { background:var(--card-bg); border-radius:var(--radius); box-shadow:var(--shadow); padding:24px; margin-bottom:20px; border:1px solid var(--border); transition:box-shadow .2s; }
.card:hover { box-shadow:var(--shadow-lg); }
h1 { font-size:28px; font-weight:700; margin-bottom:8px; background:linear-gradient(135deg, var(--primary), var(--accent)); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
h2 { font-size:20px; font-weight:600; margin-bottom:12px; color:var(--text); }
h3 { font-size:16px; font-weight:600; margin-bottom:8px; }
.btn { display:inline-block; padding:10px 20px; border-radius:8px; border:none; cursor:pointer; font-size:14px; font-weight:500; text-decoration:none; transition:all .2s; }
.btn-primary { background:var(--primary); color:#fff; } .btn-primary:hover { background:var(--primary-dark); transform:translateY(-1px); box-shadow:0 4px 12px rgba(99,102,241,.4); }
.btn-success { background:var(--success); color:#fff; } .btn-success:hover { opacity:.9; transform:translateY(-1px); }
.btn-danger { background:var(--error); color:#fff; }
.btn-sm { padding:6px 14px; font-size:13px; }
input, textarea, select { width:100%; padding:10px 14px; border:1px solid var(--border); border-radius:8px; font-size:14px; transition:border .2s, box-shadow .2s; background:#fff; }
input:focus, textarea:focus { outline:none; border-color:var(--primary); box-shadow:0 0 0 3px rgba(99,102,241,.15); }
label { display:block; font-size:13px; font-weight:500; color:var(--text-light); margin-bottom:4px; margin-top:12px; }
table { width:100%; border-collapse:collapse; } th,td { padding:12px; text-align:left; border-bottom:1px solid var(--border); } th { font-size:12px; font-weight:600; color:var(--text-light); text-transform:uppercase; }
.alert { padding:14px 18px; border-radius:8px; margin-bottom:16px; font-size:14px; }
.alert-success { background:#ecfdf5; color:#065f46; border:1px solid #a7f3d0; }
.alert-error { background:#fef2f2; color:#991b1b; border:1px solid #fecaca; }
.badge { display:inline-block; padding:2px 10px; border-radius:20px; font-size:12px; font-weight:500; }
.badge-primary { background:#eef2ff; color:var(--primary); }
footer { text-align:center; padding:24px; color:var(--text-light); font-size:13px; border-top:1px solid var(--border); margin-top:40px; }
.grid { display:grid; gap:20px; } .grid-2 { grid-template-columns:repeat(2,1fr); } .grid-3 { grid-template-columns:repeat(3,1fr); }
@media(max-width:768px){ .grid-2,.grid-3{grid-template-columns:1fr;} nav{flex-wrap:wrap;height:auto;padding:12px;} }
"""

# ═══════════════════════════════════════════════════════
#  Agent定义
# ═══════════════════════════════════════════════════════

AGENT_LIBRARY = [
    # ─────────────────────────────────────────────
    #  0. 主编码师 (always) — 唯一LLM节点
    # ─────────────────────────────────────────────
    {
        "key": "coder_agent",
        "name": "主编码师",
        "emoji": "🧠",
        "always_active": True,
        "role": "coder",
        "description": "接收所有确定性文件+项目配置，一次LLM调用生成完整app.py",
        "output_files": ["app.py"],
        "depends_on": ["config_manager", "model_builder", "dependency_manager", "static_designer", "template_designer"],
    },

    # ─────────────────────────────────────────────
    #  1. 配置管家 (always)
    # ─────────────────────────────────────────────
    {
        "key": "config_manager",
        "name": "配置管家",
        "emoji": "⚙️",
        "always_active": True,
        "role": "tool",
        "description": "生成项目配置文件: config.py + .env",
        "output_files": ["config.py"],
        "depends_on": [],
        "system_prompt": """你是Flask项目配置专家。根据下面的项目配置参数生成 config.py。

必须包含:
- SECRET_KEY (随机生成)
- SQLALCHEMY_DATABASE_URI (使用SQLite)
- SQLALCHEMY_TRACK_MODIFICATIONS = False
- 所有配置使用环境变量作为默认值

用```python 包裹完整代码。""",
    },

    # ─────────────────────────────────────────────
    #  2. 模型构建师 (always)
    # ─────────────────────────────────────────────
    {
        "key": "model_builder",
        "name": "模型构建师",
        "emoji": "🗄️",
        "always_active": True,
        "role": "tool",
        "description": "生成SQLAlchemy数据模型定义",
        "output_files": ["models.py"],
        "depends_on": ["config_manager"],
        "system_prompt": """你是SQLAlchemy数据建模专家。根据项目配置中的models定义生成 models.py。

规则:
1. 从flask_sqlalchemy导入SQLAlchemy
2. db = SQLAlchemy()
3. 每个模型类必须有 __tablename__, id主键, __repr__
4. 使用db.Column, db.Integer, db.String, db.Text, db.DateTime, db.ForeignKey
5. 用db.relationship建立关联
6. 所有字段类型与配置匹配
7. 导入datetime

用```python 包裹完整代码。""",
    },

    # ─────────────────────────────────────────────
    #  3. 应用组装师 (always)
    # ─────────────────────────────────────────────
    {
        "key": "app_assembler",
        "name": "应用组装师",
        "emoji": "🏗️",
        "always_active": False,
        "role": "merged_into_coder",
        "description": "[已合并到主编码师] 生成app.py: Flask工厂+蓝图注册+错误处理",
        "output_files": ["app.py"],
        "depends_on": ["config_manager", "model_builder", "view_controller"],
        "system_prompt": """你是Flask应用架构师。根据项目配置生成 app.py。

必须包含:
1. 从config导入配置类
2. 从models导入db
3. create_app()工厂函数, 使用app.config.from_object()
4. db.init_app(app)
5. create_all()在app context中创建表
6. 注册所有蓝图(从views导入, 使用url_prefix)
7. 自定义404和500错误页面
8. 使用项目配置中定义的所有路由信息
9. app.run()在 if __name__=='__main__' 中, host='127.0.0.1', port=5000

用```python 包裹完整代码。""",
    },

    # ─────────────────────────────────────────────
    #  4. 视图控制器 (always)
    # ─────────────────────────────────────────────
    {
        "key": "view_controller",
        "name": "视图控制器",
        "emoji": "🎮",
        "always_active": False,
        "role": "merged_into_coder",
        "description": "[已合并到主编码师] 生成所有Flask路由和视图函数",
        "output_files": ["views.py"],
        "depends_on": ["model_builder", "config_manager"],
        "system_prompt": """你是Flask视图层专家。根据项目配置中的routes生成 views.py。

必须严格遵循:
1. 每个route使用Blueprint
2. route的路径、HTTP方法必须与配置完全一致
3. 视图函数名与route名称对应
4. 使用render_template()渲染, 模板文件名与配置一致
5. 传给模板的变量名与配置一致
6. 包含完整的CRUD操作逻辑(如适用)
7. 所有数据库操作使用db.session
8. 导入models中的所有模型类
9. 重定向使用url_for()且参数与配置route名一致

用```python 包裹完整代码。""",
    },

    # ─────────────────────────────────────────────
    #  5. 模板设计师 (always)  — 精美样式
    # ─────────────────────────────────────────────
    {
        "key": "template_designer",
        "name": "模板设计师",
        "emoji": "🎨",
        "always_active": True,
        "role": "tool",
        "description": "生成所有Jinja2模板, 使用精美现代UI",
        "output_files": ["templates/base.html"] + [
            f"templates/{r.get('template', 'index.html')}"
            for r in {}  # Will be filled dynamically
        ],
        "depends_on": ["view_controller", "static_designer"],
        "system_prompt": """你是Jinja2模板设计专家。根据项目配置生成所有HTML模板。

CSS样式文件已生成在 static/style.css, base.html必须引入:
<link rel="stylesheet" href="{{{{ url_for('static', filename='style.css') }}}}">

base.html要求:
- HTML5标准结构, lang="zh-CN"
- 引入style.css
- 导航栏: 项目名称 + 导航链接(根据routes配置)
- {% block content %}{% endblock %}
- 页脚: "Powered by Draco"

每个页面模板要求:
- {% extends "base.html" %}
- 页面标题用h1
- 表单页面: 美观的表单布局, label+input, 提交按钮
- 列表页面: 用card展示每条数据
- 详情页面: card布局展示详情
- 使用配置中定义的模板变量名渲染数据
- 所有模板文件名与配置完全一致
- 空状态时有友好提示

对每个模板文件单独输出, 格式:
### templates/xxx.html
```html
完整HTML代码
```

用```html 包裹每个文件。""",
    },

    # ─────────────────────────────────────────────
    #  6. 静态资源师 (always) — 现代配色
    # ─────────────────────────────────────────────
    {
        "key": "static_designer",
        "name": "静态资源师",
        "emoji": "💎",
        "always_active": True,
        "role": "tool",
        "description": "生成CSS+JS静态资源, 现代渐变配色",
        "output_files": ["static/style.css"],
        "depends_on": [],
        "system_prompt": f"""你是前端样式专家。生成 static/style.css。

必须使用以下CSS(直接写文件, 不要修改):
```css
{SHARED_CSS}
```

只需要输出上述CSS代码, 用```css 包裹。""",
    },

    # ─────────────────────────────────────────────
    #  7. 依赖管理 (always)
    # ─────────────────────────────────────────────
    {
        "key": "dependency_manager",
        "name": "依赖管家",
        "emoji": "📦",
        "always_active": True,
        "role": "tool",
        "description": "生成requirements.txt",
        "output_files": ["requirements.txt"],
        "depends_on": [],
        "system_prompt": """你负责生成项目的 requirements.txt。

基础依赖(必须包含):
flask>=3.0.0
flask-sqlalchemy>=3.1.0
python-dotenv>=1.0.0

根据项目配置中的features添加:
- 有认证: flask-login>=0.6.0, werkzeug>=3.0.0
- 有表单: flask-wtf>=1.2.0, wtforms>=3.1.0
- 有邮件: flask-mail>=0.9.0
- 有上传: pillow>=10.0.0

直接输出requirements.txt内容, 每行一个依赖, 不要用```包裹。""",
    },

    # ─────────────────────────────────────────────
    #  8. 测试编写师 (always)
    # ─────────────────────────────────────────────
    {
        "key": "test_writer",
        "name": "测试编写师",
        "emoji": "🧪",
        "always_active": True,
        "role": "tool",
        "description": "生成pytest测试代码",
        "output_files": ["test_app.py"],
        "depends_on": ["coder_agent", "model_builder"],
        "system_prompt": """你是Python测试专家。生成 test_app.py, 使用pytest。

要求:
1. 测试Flask应用能正常启动
2. 测试每个路由返回200或302
3. 测试数据库模型能正常创建
4. 使用pytest.fixture创建测试客户端
5. import pytest, 从app导入create_app, 从models导入db和所有模型

用```python 包裹完整代码。""",
    },

    # ─────────────────────────────────────────────
    #  9. 认证专家 (conditional: 登录/注册/用户)
    # ─────────────────────────────────────────────
    {
        "key": "auth_expert",
        "name": "认证专家",
        "emoji": "🔐",
        "always_active": False,
        "role": "merged_into_coder",
        "trigger_keywords": ["登录", "注册", "用户", "密码", "认证", "权限", "个人中心", "注销"],
        "description": "注册/登录/会话管理/密码哈希",
        "output_files": ["auth.py"],
        "depends_on": ["model_builder", "config_manager"],
        "system_prompt": """你是Flask认证专家。生成 auth.py 实现用户认证。

必须包含:
1. Blueprint('auth', __name__, url_prefix='/auth')
2. 使用werkzeug.security的generate_password_hash和check_password_hash
3. 注册路由: GET+POST /auth/register, GET+POST /auth/login, GET /auth/logout
4. 使用flask.session管理登录状态
5. 密码验证至少6位
6. 用户名唯一性检查
7. 已登录用户重定向到首页
8. 导入models中的User模型和db

用```python 包裹完整代码。""",
    },

    # ─────────────────────────────────────────────
    #  10. 表单验证师 (conditional: 表单/提交)
    # ─────────────────────────────────────────────
    {
        "key": "form_validator",
        "name": "表单验证师",
        "emoji": "📋",
        "always_active": False,
        "role": "merged_into_coder",
        "trigger_keywords": ["表单", "提交", "验证", "输入", "填写", "申请"],
        "description": "生成WTForms表单类+验证逻辑",
        "output_files": ["forms.py"],
        "depends_on": ["model_builder"],
        "system_prompt": """你是WTForms专家。生成 forms.py。

要求:
1. 从flask_wtf导入FlaskForm
2. 从wtforms导入StringField, PasswordField, TextAreaField, SubmitField等
3. 从wtforms.validators导入DataRequired, Email, Length, EqualTo等
4. 为每个需要表单的模型创建FlaskForm类
5. 字段名与模型字段对应
6. 包含合理的验证器
7. CSRF自动启用

用```python 包裹完整代码。""",
    },

    # ─────────────────────────────────────────────
    #  11. API设计师 (conditional: API/REST)
    # ─────────────────────────────────────────────
    {
        "key": "api_designer",
        "name": "API设计师",
        "emoji": "🔌",
        "always_active": False,
        "role": "merged_into_coder",
        "trigger_keywords": ["API", "REST", "接口", "JSON", "前后端分离"],
        "description": "生成REST API路由+JSON响应",
        "output_files": ["api.py"],
        "depends_on": ["model_builder", "view_controller"],
        "system_prompt": """你是REST API设计专家。生成 api.py。

要求:
1. Blueprint('api', __name__, url_prefix='/api')
2. 所有响应使用jsonify()
3. 支持GET列表, GET单个, POST创建, PUT更新, DELETE删除
4. 正确的HTTP状态码(200/201/400/404)
5. 错误时返回 {"error": "message"}, 对应状态码
6. 使用模型进行数据库操作

用```python 包裹完整代码。""",
    },

    # ─────────────────────────────────────────────
    #  12. 文件处理师 (conditional: 上传/图片)
    # ─────────────────────────────────────────────
    {
        "key": "file_handler",
        "name": "文件处理师",
        "emoji": "📁",
        "always_active": False,
        "role": "merged_into_coder",
        "trigger_keywords": ["上传", "图片", "文件", "下载", "附件", "头像"],
        "description": "文件上传/下载/存储管理",
        "output_files": ["uploads.py"],
        "depends_on": ["config_manager", "app_assembler"],
        "system_prompt": """你是文件处理专家。生成 uploads.py 实现文件上传功能。

要求:
1. Blueprint('uploads', __name__, url_prefix='/uploads')
2. 使用werkzeug.utils.secure_filename安全处理文件名
3. 定义ALLOWED_EXTENSIONS和MAX_FILE_SIZE
4. 上传目录在项目根目录的uploads/文件夹
5. 支持: POST /uploads/upload (单文件上传)
6. 支持: GET /uploads/<filename> (文件下载)
7. 文件类型白名单验证
8. 自动创建上传目录

用```python 包裹完整代码。""",
    },

    # ─────────────────────────────────────────────
    #  13. 后台构建师 (conditional: 管理/后台)
    # ─────────────────────────────────────────────
    {
        "key": "admin_builder",
        "name": "后台构建师",
        "emoji": "🛡️",
        "always_active": False,
        "role": "merged_into_coder",
        "trigger_keywords": ["管理", "后台", "CMS", "仪表盘", "统计"],
        "description": "生成管理后台+数据仪表盘",
        "output_files": ["admin.py"],
        "depends_on": ["model_builder", "view_controller", "auth_expert", "template_designer"],
        "system_prompt": """你是管理后台构建专家。生成 admin.py。

要求:
1. Blueprint('admin', __name__, url_prefix='/admin')
2. 所有路由需要管理员权限检查(装饰器)
3. 仪表盘首页: GET /admin — 显示各模型数据统计
4. CRUD管理: 每个模型的列表+创建+编辑+删除
5. 使用和主应用一致的模板布局
6. 分页显示(每页20条)
7. 删除操作需要确认

用```python 包裹完整代码。""",
    },

    # ─────────────────────────────────────────────
    #  14. 搜索集成师 (conditional: 搜索)
    # ─────────────────────────────────────────────
    {
        "key": "search_integrator",
        "name": "搜索集成师",
        "emoji": "🔍",
        "always_active": False,
        "role": "merged_into_coder",
        "trigger_keywords": ["搜索", "查找", "检索", "筛选", "全文"],
        "description": "集成搜索功能+结果高亮",
        "output_files": ["search.py"],
        "depends_on": ["model_builder", "view_controller"],
        "system_prompt": """你是搜索功能专家。生成 search.py 实现搜索功能。

要求:
1. Blueprint('search', __name__, url_prefix='/search')
2. GET /search?q=keyword — 搜索表单+结果展示
3. 使用SQLAlchemy的like查询实现搜索
4. 对文本字段进行模糊匹配
5. 结果页面高亮匹配的关键词
6. 空搜索或无结果时的友好提示

用```python 包裹完整代码。""",
    },

    # ─────────────────────────────────────────────
    #  15. 分页排序师 (conditional: 列表/分页)
    # ─────────────────────────────────────────────
    {
        "key": "pagination_expert",
        "name": "分页排序师",
        "emoji": "📄",
        "always_active": False,
        "role": "merged_into_coder",
        "trigger_keywords": ["列表", "分页", "排序", "浏览", "更多", "加载"],
        "description": "数据列表分页+排序+过滤",
        "output_files": [],  # 增强现有视图, 不单独生成文件
        "depends_on": ["view_controller", "template_designer"],
        "system_prompt": """你是数据展示专家。你需要修改 views.py 和模板, 增强分页和排序功能。

在views.py中:
1. 添加分页逻辑: page = request.args.get('page', 1, type=int)
2. 使用.paginate(page=page, per_page=12)
3. 添加排序参数: order_by = request.args.get('sort', 'id')

在模板中:
1. 添加分页导航: 上一页/下一页/页码
2. Bootstrap风格的分页组件

修改现有views.py, 不要新建文件。用```python 包裹修改后的完整views.py。""",
    },

    # ─────────────────────────────────────────────
    #  16. 错误处理师 (always)
    # ─────────────────────────────────────────────
    {
        "key": "error_handler",
        "name": "错误处理师",
        "emoji": "🚨",
        "always_active": True,
        "role": "tool",
        "description": "自定义错误页面+日志配置",
        "output_files": ["errors.py"],
        "depends_on": ["app_assembler", "template_designer"],
        "system_prompt": """你是错误处理专家。生成 errors.py。

要求:
1. Blueprint('errors', __name__)
2. 自定义404页面: 美观的"页面未找到"提示
3. 自定义500页面: "服务器内部错误"
4. 自定义403页面: "权限不足"
5. 使用项目统一的模板布局
6. 添加logging配置到app.py的错误处理器中

用```python 包裹完整代码。""",
    },

    # ─────────────────────────────────────────────
    #  17. SEO优化师 (always)
    # ─────────────────────────────────────────────
    {
        "key": "seo_optimizer",
        "name": "SEO优化师",
        "emoji": "📈",
        "always_active": False,
        "role": "merged_into_coder",
        "description": "meta标签+sitemap+robots.txt",
        "output_files": [],
        "depends_on": ["template_designer"],
        "system_prompt": """你是SEO优化专家。你需要更新所有HTML模板, 确保SEO最佳实践。

在base.html中添加:
1. <meta name="description" content="...">
2. <meta name="keywords" content="...">
3. Open Graph标签(og:title, og:description)
4. 正确的<title>标签结构: "页面名 - 项目名"

不生成新文件, 用```html 包裹修改后的base.html。""",
    },

    # ─────────────────────────────────────────────
    #  18. 安全卫士 (always)
    # ─────────────────────────────────────────────
    {
        "key": "security_guard",
        "name": "安全卫士",
        "emoji": "🛡️",
        "always_active": False,
        "role": "merged_into_coder",
        "description": "CSRF保护+XSS防护+安全头",
        "output_files": [],
        "depends_on": ["app_assembler"],
        "system_prompt": """你是Web安全专家。检查并增强app.py的安全性。

确保app.py包含:
1. CSRF保护: flask-wtf已自动启用CSRF
2. 安全响应头: X-Content-Type-Options, X-Frame-Options
3. session配置: cookie_httponly=True, cookie_secure(生产环境)
4. 输入清理提示(在视图层注释说明)
5. SQL注入防护(SQLAlchemy已内置, 但提示使用参数化查询)

不生成新文件, 用```python 包裹增强后的app.py。""",
    },

    # ─────────────────────────────────────────────
    #  19. 邮件专员 (conditional: 邮件/通知)
    # ─────────────────────────────────────────────
    {
        "key": "email_specialist",
        "name": "邮件专员",
        "emoji": "📧",
        "always_active": False,
        "role": "merged_into_coder",
        "trigger_keywords": ["邮件", "通知", "提醒", "邮箱", "发送"],
        "description": "邮件发送+通知模板",
        "output_files": ["emails.py"],
        "depends_on": ["config_manager"],
        "system_prompt": """你是邮件集成专家。生成 emails.py。

要求:
1. 使用flask_mail的Mail扩展
2. 配置从环境变量读取(MAIL_SERVER, MAIL_PORT, MAIL_USERNAME等)
3. 提供send_email(to, subject, body)通用函数
4. 支持HTML邮件模板
5. 异步发送提示(使用threading)
6. 邮件发送失败时的日志记录

用```python 包裹完整代码。""",
    },

    # ─────────────────────────────────────────────
    #  20. 前端生成器 (separated mode)
    # ─────────────────────────────────────────────
    {
        "key": "frontend_generator",
        "name": "前端生成器",
        "emoji": "🖥️",
        "always_active": False,
        "role": "tool",
        "description": "生成 Vite + 原生 JS 前端项目（前后端分离方向）。包含 package.json、vite.config.js、index.html、main.js、style.css",
        "output_files": ["frontend/package.json"],
        "depends_on": ["config_manager", "model_builder"],
        "trigger_keywords": ["前后端分离", "Vite", "SPA"],
    },

    # ─────────────────────────────────────────────
    #  21. README生成师 (always)
    # ─────────────────────────────────────────────
    {
        "key": "readme_generator",
        "name": "文档生成师",
        "emoji": "📖",
        "always_active": True,
        "role": "tool",
        "description": "生成README.md项目文档",
        "output_files": ["README.md"],
        "depends_on": [],
        "system_prompt": """你是技术文档专家。根据项目配置生成 README.md。

必须包含:
1. 项目名称+简介
2. 功能特性列表
3. 技术栈说明(Flask + SQLAlchemy + ...)
4. 快速开始(安装依赖、配置、运行)
5. 项目结构说明
6. 路由列表(所有URL及其功能)
7. 许可证信息

用Markdown格式, 不要用```包裹。""",
    },
]

# ═══════════════════════════════════════════════════════
#  工具函数
# ═══════════════════════════════════════════════════════

def get_agent(key: str) -> dict:
    """Get agent definition by key."""
    for agent in AGENT_LIBRARY:
        if agent["key"] == key:
            return agent
    return None

def select_agents(user_goal: str, features: list = None, template_context: dict = None) -> list:
    """
    Select agent keys for graph nodes. Excludes merged_into_coder agents.
    Coder_agent is always included as the single LLM node.
    Returns list of agent keys in dependency order.
    """
    selected = []
    template_type = (template_context or {}).get('type', '')
    blog_mode = template_type == 'blog'

    # Always-on agents (excluding merged_into_coder)
    for a in AGENT_LIBRARY:
        if a["always_active"] and a.get("role") != "merged_into_coder":
            selected.append(a["key"])

    # Conditional agents by keyword matching (excluding merged_into_coder)
    goal_lower = user_goal.lower()
    if not blog_mode:
        for agent in AGENT_LIBRARY:
            if agent["always_active"] or agent.get("role") == "merged_into_coder":
                continue
            keywords = agent.get("trigger_keywords", [])
            if any(kw.lower() in goal_lower for kw in keywords):
                if agent["key"] not in selected:
                    selected.append(agent["key"])

    # Add explicit features
    if features and not blog_mode:
        for feat in features:
            for agent in AGENT_LIBRARY:
                if feat in agent.get("trigger_keywords", []):
                    if agent["key"] not in selected:
                        selected.append(agent["key"])

    # Ensure coder_agent is included
    if "coder_agent" not in selected:
        selected.append("coder_agent")

    # Sort by dependency order: agents with no deps first
    return _topological_sort(selected)

def _topological_sort(agent_keys: list) -> list:
    """Sort agents so that dependencies come before dependents."""
    all_agents = {a["key"]: a for a in AGENT_LIBRARY}
    visited = set()
    result = []

    def visit(key):
        if key in visited:
            return
        visited.add(key)
        agent = all_agents.get(key)
        if agent:
            for dep in agent.get("depends_on", []):
                if dep in agent_keys:
                    visit(dep)
            result.append(key)

    for key in agent_keys:
        visit(key)

    return result

def get_always_active_agents() -> list:
    """Get keys of always-active agents."""
    return [a["key"] for a in AGENT_LIBRARY if a["always_active"]]
