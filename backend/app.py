"""
Draco 多智能体平台 v2.0 — Pure API server (frontend separated).
"""
import asyncio
import json
import os
import time
import threading
from flask import Flask, Response, request, jsonify, send_file

from config import Config
from llm_service import LLMService
from requirement_analyzer import RequirementAnalyzer
from graph_orchestrator import GraphOrchestrator
from aggregator import Aggregator
from database import Database
from tools.registry import tool_registry
from templates.registry import list_template_types, list_templates, get_template, get_template_css, get_template_skins, get_template_layout, is_separated as is_separated_template

app = Flask(__name__, static_folder=None)

# ── Services ──
llm = LLMService()
analyzer = RequirementAnalyzer(llm_service=llm)
aggregator = Aggregator(Config.WORKSPACE_DIR)
orchestrator = GraphOrchestrator(
    llm_service=llm,
    tool_registry=tool_registry,
    workspace_root=Config.WORKSPACE_DIR
)
db = Database()

# ── In-memory project store ──
_pending_plans = {}
_plan_lock = threading.Lock()


# ═══════════════════════════════════════════════
#  Health
# ═══════════════════════════════════════════════

@app.route('/api/health')
def health():
    user_id = request.args.get('userId', '')
    executor_ok = Config.llm_available(user_id)
    kimi_ok = Config.kimi_available(user_id)
    return jsonify({
        'status': 'ok',
        'app': Config.APP_NAME,
        'version': Config.APP_VERSION,
        'llmAvailable': executor_ok,
        'analyzerAvailable': executor_ok,
        'llmModel': Config.get_llm_effective_config(user_id)['model'],
        'llmBaseUrl': Config.get_llm_effective_config(user_id)['base_url'],
        'llmError': getattr(llm, 'last_error', None),
    })


# ═══════════════════════════════════════════════
#  Templates — 模板浏览和选择
# ═══════════════════════════════════════════════

@app.route('/api/templates')
def get_templates():
    """返回所有模板类型和模板列表。"""
    template_type = request.args.get('type', '')
    types = list_template_types()
    templates = list_templates(template_type if template_type else None)
    return jsonify({
        'types': types,
        'templates': templates,
        'total': len(templates),
    })


@app.route('/api/templates/<template_id>')
def get_template_detail(template_id):
    """获取单个模板详情（含 CSS 主题、皮肤列表、JSON Schema 提示）。"""
    tmpl = get_template(template_id)
    if not tmpl:
        return jsonify({'error': '模板不存在'}), 404

    skin_id = request.args.get('skin', '')
    css = get_template_css(template_id, skin_id if skin_id else None)

    return jsonify({
        'id': tmpl.get('id'),
        'name': tmpl.get('name'),
        'type': tmpl.get('type'),
        'type_name': tmpl.get('type_name'),
        'description': tmpl.get('description'),
        'icon': tmpl.get('icon'),
        'tags': tmpl.get('tags', []),
        'suitable_for': tmpl.get('suitable_for', []),
        'has_frontend': tmpl.get('has_frontend', True),
        'layout': tmpl.get('layout', 'sidebar'),
        'theme_name': tmpl.get('_theme_name', ''),
        'current_skin': skin_id or tmpl.get('_theme_name', ''),
        'skins': get_template_skins(template_id),
        'prompt_hint': tmpl.get('prompt_hint', ''),
        'json_schema_hint': tmpl.get('json_schema_hint', ''),
    })


@app.route('/api/templates/<template_id>/skins')
def get_template_skins_endpoint(template_id):
    """获取模板的所有皮肤选项。"""
    skins = get_template_skins(template_id)
    return jsonify({'skins': skins})


# ═══════════════════════════════════════════════
#  Auth (v2: register with username+account+password, login with account+password)
# ═══════════════════════════════════════════════

@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.get_json(force=True) or {}
    username = (data.get('username') or '').strip()
    account = (data.get('account') or '').strip()
    password = (data.get('password') or '').strip()

    if not username or not account or not password:
        return jsonify({'error': '用户名、账号和密码不能为空'}), 400
    if len(account) < 3:
        return jsonify({'error': '账号至少3个字符'}), 400
    if len(password) < 6:
        return jsonify({'error': '密码至少6个字符'}), 400

    user, err = db.register_user(username, account, password)
    if err:
        return jsonify({'error': err}), 400

    return jsonify({
        'ok': True,
        'message': '注册成功！请登录',
        'user': {
            'id': user['id'],
            'username': user['username'],
            'account': user['account'],
        }
    })


@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json(force=True) or {}
    account = (data.get('account') or '').strip()
    password = (data.get('password') or '').strip()

    if not account or not password:
        return jsonify({'error': '账号和密码不能为空'}), 400

    user, err = db.login_user(account, password)
    if err:
        return jsonify({'error': err}), 401

    return jsonify({
        'id': user['id'],
        'username': user['username'],
        'account': user['account'],
        'displayName': user['username'],
        'created_at': user['created_at'],
    })


# ═══════════════════════════════════════════════
#  LLM Config (per-user, stored in DB)
# ═══════════════════════════════════════════════

@app.route('/api/llm-config', methods=['GET', 'POST'])
def llm_config():
    if request.method == 'GET':
        user_id = request.args.get('userId', '')
        llm_cfg = Config.get_llm_effective_config(user_id)
        llm_cfg['api_key'] = _mask_key(llm_cfg['api_key'])
        kimi_cfg = Config.get_kimi_effective_config(user_id)
        kimi_cfg['api_key'] = _mask_key(kimi_cfg['api_key'])
        return jsonify({'executor': llm_cfg, 'kimi': kimi_cfg})

    # POST: save per-user config to DB
    data = request.get_json(force=True) or {}
    user_id = data.get('userId', '').strip()
    if not user_id:
        return jsonify({'error': '缺少 userId'}), 400

    config_to_save = {}
    executor_keys = ['base_url', 'model', 'max_tokens', 'temperature', 'timeout']
    for key in executor_keys:
        val = data.get(key)
        if val is not None:
            config_to_save[key] = val
    # api_key 特殊处理：只在新输入非空且不含脱敏标记时才更新
    new_exec_key = (data.get('api_key') or '').strip()
    if new_exec_key and '****' not in new_exec_key:
        config_to_save['api_key'] = new_exec_key

    kimi_page_keys = ['kimi_base_url', 'kimi_model']
    for key in kimi_page_keys:
        val = data.get(key)
        if val is not None:
            config_to_save[key] = val
    new_kimi_key = (data.get('kimi_api_key') or '').strip()
    if new_kimi_key and '****' not in new_kimi_key:
        config_to_save['kimi_api_key'] = new_kimi_key

    db.save_user_llm_config(user_id, config_to_save)
    llm.reload_for_user(user_id)
    return jsonify({'ok': True, 'llmAvailable': llm.available, 'llmModel': llm.model})


def _mask_key(key):
    if key and len(key) > 8:
        return key[:8] + '****'
    return key


# ═══════════════════════════════════════════════
#  Core: Plan → Generate
# ═══════════════════════════════════════════════

@app.route('/api/plan', methods=['POST'])
def do_plan():
    """DeepSeek 分析需求 → 输出 JSON → 智能体直接用，无需单独规划步骤。"""
    data = request.get_json(force=True) or {}
    goal = (data.get('goal') or '').strip()
    if not goal:
        return jsonify({'error': '请描述你的项目需求'}), 400

    user_id = data.get('userId', '')
    template_id = data.get('template_id', '')
    skin_id = data.get('skin_id', '')

    # 按当前用户重载 LLM 配置（从数据库读取用户的 API Key）
    if user_id:
        llm.reload_for_user(user_id)

    # 模板上下文 — 注入模板的 JSON Schema 提示
    template_context = None
    if template_id:
        tmpl = get_template(template_id)
        if tmpl:
            theme_name = skin_id or tmpl.get('_theme_name', '')
            template_context = {
                'id': tmpl.get('id'),
                'name': tmpl.get('name'),
                'type': tmpl.get('type'),
                'type_name': tmpl.get('type_name'),
                'prompt_hint': tmpl.get('prompt_hint', ''),
                'json_schema_hint': tmpl.get('json_schema_hint', ''),
                'layout': tmpl.get('layout', 'sidebar'),
                'has_frontend': tmpl.get('has_frontend', True),
                'theme_name': theme_name,
                'skin_id': skin_id,
            }

    config = analyzer.analyze(goal, template_context=template_context)
    plan_source = config.pop('_source', 'fallback')

    if config.get('error'):
        return jsonify({'error': config['error']}), 400

    from agents.library import select_agents, AGENT_LIBRARY
    agent_keys = select_agents(goal, features=config.get('features', []), template_context=template_context)

    plan = {
        'project_name': config.get('project_name', 'project'),
        'project_summary': config.get('project_summary', goal),
        'project_config': config,
        'agent_keys': agent_keys,
        'template_id': template_id,
        'skin_id': skin_id,
        'template_context': template_context,
        'interface_contract': {
            'routes': config.get('routes', {}),
            'models': config.get('models', {}),
            'naming_rules': '使用snake_case命名, 模板变量使用描述性名称',
        },
        'entry_point': 'app.py',
        'plan_source': plan_source,
    }

    plan_id = str(int(time.time()))
    with _plan_lock:
        _pending_plans[plan_id] = {
            'plan': plan, 'goal': goal, 'user_id': user_id,
            'template_id': template_id, 'template_context': template_context,
        }

    route_count = len(config.get('routes', {}))
    model_count = len(config.get('models', {}))
    source_label = 'DeepSeek' if plan_source == 'deepseek' else '内置模板'

    return jsonify({**plan, 'plan_id': plan_id, 'plan_source': plan_source,
        'template_id': template_id,
        'template_context': template_context,
        'summary': f'{source_label}分析：{model_count}个数据模型，{route_count}条路由',
        'llm_status': {
            'available': llm.available, 'model': llm.model,
            'error': getattr(llm, 'last_error', None),
        }})


def _make_dir_structure(config: dict) -> dict:
    dirs = {'templates': '模板文件', 'static': '静态资源'}
    if config.get('models'):
        dirs['src'] = '源代码'
    return {'directories': dirs, 'root_files': ['requirements.txt', 'README.md']}


@app.route('/api/generate/stream')
def generate_stream():
    plan_id = request.args.get('plan_id', '')
    goal = request.args.get('goal', '')
    user_id = request.args.get('userId', '')

    with _plan_lock:
        pending = _pending_plans.get(plan_id)

    if not pending:
        if not goal:
            def _error_gen():
                yield f"data: {json.dumps({'type': 'error', 'error': '缺少 plan_id 或 goal 参数'}, ensure_ascii=False)}\n\n"
            return Response(_error_gen(), mimetype='text/event-stream')
        # 按当前用户重载 LLM 配置
        if user_id:
            llm.reload_for_user(user_id)
        config = analyzer.analyze(goal)
        from agents.library import select_agents
        agent_keys = select_agents(goal, features=config.get('features', []))
        plan = {
            'project_config': config,
            'agent_keys': agent_keys,
            'project_name': config.get('project_name', 'project'),
            'entry_point': 'app.py',
        }
    else:
        goal = pending['goal']
        user_id = pending['user_id']
        plan = pending['plan']
        agent_keys = plan.get('agent_keys', [])
        if not agent_keys:
            from agents.library import select_agents
            agent_keys = select_agents(goal, template_context=plan.get('template_context'))

    # 按当前用户重载 LLM 配置（从数据库读取用户的 API Key）
    if user_id:
        llm.reload_for_user(user_id)

    # 注入模板 CSS 和布局信息
    plan_config = plan.get('project_config', {})
    template_id_from_plan = plan.get('template_id', '')
    skin_id_from_plan = plan.get('skin_id', '')
    is_separated = is_separated_template(template_id_from_plan)
    orchestrator.is_separated = is_separated
    orchestrator.template_id = template_id_from_plan
    if template_id_from_plan:
        plan_config['_template_css'] = get_template_css(template_id_from_plan, skin_id_from_plan if skin_id_from_plan else None)
        plan_config['_template_layout'] = get_template_layout(template_id_from_plan)
        plan_config['_template_id'] = template_id_from_plan
        plan_config['_skin_id'] = skin_id_from_plan

    project_context = {
        'goal': goal,
        'project_name': plan.get('project_name', 'project'),
        'project_summary': plan.get('project_summary', ''),
        'project_config': plan.get('project_config', {}),
        'entry_point': plan.get('entry_point', 'app.py'),
    }

    def sse_generator():
        full_manifest = None
        for event in orchestrator.generate_stream(project_context, agent_keys):
            if event['type'].startswith('verify_') or event['type'].startswith('integration_'):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                continue

            if event['type'] == 'complete':
                full_manifest = event['manifest']
                manifest = aggregator.finalize(
                    full_manifest['workspace'],
                    full_manifest['agent_trace'],
                    plan.get('entry_point'),
                    is_separated=is_separated
                )

                heal_log = full_manifest.get('heal_log', [])
                package_info = full_manifest.get('package')
                package_error = full_manifest.get('package_error')

                project_id = None
                if user_id:
                    try:
                        db.save_project(user_id, goal, [], full_manifest['workspace'], 'completed', manifest)
                    except Exception:
                        pass

                event['manifest'] = {
                    **event['manifest'],
                    'aggregation': manifest,
                    'project_id': project_id,
                    'package': package_info,
                    'package_error': package_error,
                }
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    return Response(sse_generator(), mimetype='text/event-stream',
        headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no',
                 'Access-Control-Allow-Origin': '*'})


@app.route('/api/generate', methods=['POST'])
def generate_sync():
    data = request.get_json(force=True) or {}
    goal = (data.get('goal') or '').strip()
    user_id = data.get('userId', '')

    if not goal:
        return jsonify({'error': '请描述你的项目需求'}), 400

    config = analyzer.analyze(goal)
    from agents.library import select_agents
    agent_keys = select_agents(goal, features=config.get('features', []))
    project_name = config.get('project_name', 'project')

    return jsonify({
        'project_name': project_name,
        'agent_keys': agent_keys,
        'config': config,
        'message': '请使用 /api/generate/stream 端点获取SSE流式生成',
    })


# ═══════════════════════════════════════════════
#  Project download
# ═══════════════════════════════════════════════

@app.route('/api/project/<project_id>/download')
def project_download(project_id):
    project = db.get_project(project_id)
    if not project:
        return jsonify({'error': '项目不存在'}), 404
    workspace = project.get('workspace_path', '')
    if not workspace or not os.path.isdir(workspace):
        return jsonify({'error': '工作目录不存在'}), 404
    zip_path = aggregator.create_download_zip(workspace)
    return send_file(zip_path, mimetype='application/zip',
                     as_attachment=True, download_name=os.path.basename(zip_path))


@app.route('/api/download')
def download_workspace():
    workspace = request.args.get('workspace', '')
    if not workspace or not os.path.exists(workspace):
        return jsonify({'error': '路径不存在'}), 404
    if os.path.isfile(workspace) and workspace.endswith('.zip'):
        return send_file(workspace, mimetype='application/zip',
                         as_attachment=True, download_name=os.path.basename(workspace))
    if os.path.isdir(workspace):
        zip_path = aggregator.create_download_zip(workspace)
        return send_file(zip_path, mimetype='application/zip',
                         as_attachment=True, download_name=os.path.basename(zip_path))
    return jsonify({'error': '无效路径'}), 404


@app.route('/api/project/<project_id>/files')
def project_files(project_id):
    project = db.get_project(project_id)
    if not project:
        return jsonify({'error': '项目不存在'}), 404

    workspace = project.get('workspace_path', '')
    if not workspace or not os.path.isdir(workspace):
        return jsonify({'error': '工作目录不存在'}), 404

    files = []
    for root, dirs, filenames in os.walk(workspace):
        for f in filenames:
            abs_path = os.path.join(root, f)
            rel_path = os.path.relpath(abs_path, workspace)
            files.append({
                'path': rel_path,
                'size': os.path.getsize(abs_path),
            })
    return jsonify({'files': files, 'workspace': workspace})


@app.route('/api/projects')
def list_projects():
    user_id = request.args.get('userId', '')
    if not user_id:
        return jsonify({'projects': []})
    projects = db.get_projects_by_user(user_id)
    return jsonify({'projects': projects})


# ═══════════════════════════════════════════════
#  LLM test
# ═══════════════════════════════════════════════

@app.route('/api/llm-test', methods=['POST'])
def llm_test():
    data = request.get_json(force=True) or {}
    test_type = data.get('type', 'executor')

    if test_type == 'kimi':
        from brains.kimi_brain import KimiBrain
        test_kimi = KimiBrain(
            api_key=data.get('api_key') or Config.get_kimi_effective_config()['api_key'],
            base_url=data.get('base_url') or Config.get_kimi_effective_config()['base_url'],
        )
        if not test_kimi.available:
            return jsonify({'ok': False, 'error': 'Kimi API Key 无效或未配置'})
        try:
            response = test_kimi.client.chat.completions.create(
                model=test_kimi.model,
                messages=[{"role": "user", "content": "Reply with just: OK"}],
                max_tokens=10,
            )
            content = response.choices[0].message.content
            return jsonify({'ok': True, 'response': content[:200]})
        except Exception as e:
            return jsonify({'ok': False, 'error': str(e)[:200]})
    else:
        test_llm = LLMService()
        if data.get('api_key'):
            test_llm.update_config(
                api_key=data['api_key'],
                base_url=data.get('base_url'),
                model=data.get('model'),
            )
        result = test_llm.generate("Hello, respond with 'OK' only.", expect_json=False)
        if result:
            return jsonify({'ok': True, 'response': result[:200]})
        return jsonify({'ok': False, 'error': 'LLM 连接失败，请检查 API Key 和 Base URL'})


# ═══════════════════════════════════════════════
#  CORS
# ═══════════════════════════════════════════════

@app.after_request
def add_cors(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    return response
