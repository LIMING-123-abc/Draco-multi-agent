"""
DeepSeek 需求分析器 — 从用户自然语言描述中提取项目配置 JSON。
替代原来的 Kimi Planner，直接输出标准化 JSON 供所有智能体使用。
"""
import json
import re
from llm_service import LLMService


ANALYZE_SYSTEM_PROMPT = (
    "你是一个需求分析师。从用户的自然语言描述中，准确提取项目配置信息。"
    "严格按 JSON 格式输出，不要添加任何解释。"
    "重要规则：\n"
    "1. project_name 使用英文 snake_case\n"
    "2. 从需求中提取所有实体（表）和字段，字段类型使用 SQLAlchemy 类型名\n"
    "3. 为每个实体自动生成标准 CRUD 路由（列表、创建、详情、编辑、删除）\n"
    "4. features 从 [user_auth, search, pagination, file_upload, comment, like, favorite, tag, category, export, dashboard, api] 中选择明确需要的\n"
    "5. 如果需求提到用户、登录、注册，自动加入 user_auth 特性并添加 User 实体\n"
)


def build_analyze_prompt(goal: str, template_context: dict = None) -> str:
    """构建分析提示词，可选注入模板上下文。"""
    base = (
        f"分析以下项目需求，输出 JSON 配置：\n\n"
        f"【用户需求】\n{goal}\n\n"
    )

    # 模板上下文 — 告诉 LLM 应该按什么风格/结构输出
    if template_context:
        tname = template_context.get('name', '')
        ttype = template_context.get('type_name', '')
        hint = template_context.get('prompt_hint', '')
        schema_hint = template_context.get('json_schema_hint', '')
        has_frontend = template_context.get('has_frontend', True)
        base += (
            f"【模板要求】用户选择了「{tname}」模板（类型：{ttype}）。\n"
            f"模板说明：{hint}\n"
            f"JSON结构提示：{schema_hint}\n"
        )
        if not has_frontend:
            base += "注意：这是纯 API 服务，所有路由的 template 字段应设为 null。\n"
        base += "\n"

    base += (
        f"【输出格式】严格按此 JSON 结构输出，不要添加解释：\n"
        f'{{\n'
        f'  "project_name": "英文项目名",\n'
        f'  "project_summary": "一句话中文描述",\n'
        f'  "routes": {{\n'
        f'    "route_key": {{\n'
        f'      "method": "GET 或 GET|POST",\n'
        f'      "path": "/url路径",\n'
        f'      "template": "模板文件名.html 或 null",\n'
        f'      "description": "功能描述"\n'
        f'    }}\n'
        f'  }},\n'
        f'  "models": {{\n'
        f'    "ModelName": {{\n'
        f'      "table": "数据库表名复数形式",\n'
        f'      "fields": {{\n'
        f'        "field_name": "SQLAlchemy类型"\n'
        f'      }}\n'
        f'    }}\n'
        f'  }},\n'
        f'  "features": ["特性列表"]\n'
        f'}}\n\n'
        f'SQLAlchemy 类型: String(长度), Integer, Float, Text, Boolean, DateTime, Date\n\n'
        f'特别说明：\n'
        f'- 每个实体至少生成 index(列表), create(创建), detail(详情), edit(编辑), delete(删除) 路由\n'
        f'- 如果提到用户/登录/注册，添加 User 实体和 auth 路由\n'
        f'- 字段类型根据中文名推断：价格→Float, 内容→Text, 标题→String(200), 数量→Integer\n'
        f'- project_name 只使用英文字母和下划线'
    )
    return base


class RequirementAnalyzer:
    """用 DeepSeek 分析用户需求，输出标准化 JSON 配置。"""

    def __init__(self, llm_service=None):
        self.llm = llm_service or LLMService()

    def analyze(self, goal: str, template_context: dict = None) -> dict:
        if template_context and template_context.get('type') == 'blog':
            fallback = self._fallback_blog_analyze(goal, template_context)
            fallback['_source'] = 'fallback'
            return fallback

        # 尝试 LLM 分析
        if self.llm.available:
            result = self._llm_analyze(goal, template_context)
            if result and result.get('routes'):
                result['_source'] = 'deepseek'
                result.setdefault('features', [])
                result.setdefault('project_summary', goal)
                result.setdefault('models', {})
                return result

        # 回退到关键词提取
        if template_context and template_context.get('type') == 'blog':
            fallback = self._fallback_blog_analyze(goal, template_context)
        else:
            fallback = self._fallback_analyze(goal)
        fallback['_source'] = 'fallback'
        return fallback

    def _llm_analyze(self, goal: str, template_context: dict = None) -> dict:
        try:
            response = self.llm.generate(
                user_prompt=build_analyze_prompt(goal, template_context),
                system_prompt=ANALYZE_SYSTEM_PROMPT,
                expect_json=True
            )
            if response and isinstance(response, dict):
                return response
            if response and isinstance(response, str):
                return _extract_json(response)
        except Exception as e:
            self.llm.last_error = f'需求分析异常: {str(e)[:200]}'
        return None

    def _fallback_analyze(self, goal: str) -> dict:
        """关键词提取 + 模板匹配，不依赖 LLM。"""
        from planner import _extract_entity, _extract_fields, _to_class_name

        entity_cn, entity_en = _extract_entity(goal)
        fields = _extract_fields(goal)
        model_name = _to_class_name(entity_en)
        table_name = entity_en.lower().replace(' ', '_')
        route_prefix = entity_en.lower().replace(' ', '_')

        if not fields:
            fields = {'title': 'String(200)', 'description': 'Text', 'created_at': 'DateTime'}

        has_auth = any(w in goal for w in ['用户', '登录', '注册', '账号', '密码'])
        features = []
        routes = {}
        models = {}

        if has_auth:
            features.append('user_auth')
            models['User'] = {
                'table': 'users',
                'fields': {
                    'username': 'String(80)',
                    'email': 'String(120)',
                    'password_hash': 'String(256)',
                    'created_at': 'DateTime',
                }
            }
            routes.update({
                'login': {'method': 'GET|POST', 'path': '/login', 'template': 'login.html', 'description': '用户登录'},
                'register': {'method': 'GET|POST', 'path': '/register', 'template': 'register.html', 'description': '用户注册'},
                'logout': {'method': 'GET', 'path': '/logout', 'template': None, 'description': '退出登录'},
            })

        models[model_name] = {'table': table_name + 's', 'fields': fields}
        routes.update({
            f'{route_prefix}_index': {'method': 'GET', 'path': '/', 'template': 'index.html', 'description': f'{entity_cn}列表'},
            f'create_{route_prefix}': {'method': 'GET|POST', 'path': '/create', 'template': f'create_{route_prefix}.html', 'description': f'创建{entity_cn}'},
            f'{route_prefix}_detail': {'method': 'GET', 'path': f'/{route_prefix}/<int:id>', 'template': f'{route_prefix}_detail.html', 'description': f'{entity_cn}详情'},
            f'edit_{route_prefix}': {'method': 'GET|POST', 'path': f'/{route_prefix}/<int:id>/edit', 'template': f'edit_{route_prefix}.html', 'description': f'编辑{entity_cn}'},
            f'delete_{route_prefix}': {'method': 'POST', 'path': f'/{route_prefix}/<int:id>/delete', 'template': None, 'description': f'删除{entity_cn}'},
        })

        return {
            'project_name': entity_en.lower().replace(' ', '_'),
            'project_summary': goal,
            'routes': routes,
            'models': models,
            'features': features,
        }

    def _fallback_blog_analyze(self, goal: str, template_context: dict = None) -> dict:
        """Generate a practical blog config when LLM analysis is unavailable."""
        project_name = _slugify_project_name(goal)
        template_name = (template_context or {}).get('name', '博客')
        return {
            'project_name': project_name,
            'project_summary': goal or f'{template_name}内容站',
            'routes': {
                'article_index': {
                    'method': 'GET',
                    'path': '/',
                    'template': 'index.html',
                    'variable': 'articles',
                    'description': '文章首页与文章列表',
                },
                'create_article': {
                    'method': 'GET|POST',
                    'path': '/articles/create',
                    'template': 'create_article.html',
                    'variable': 'form',
                    'description': '发布新文章',
                },
                'article_detail': {
                    'method': 'GET',
                    'path': '/articles/<int:id>',
                    'template': 'article_detail.html',
                    'variable': 'article',
                    'description': '文章详情与评论',
                },
                'edit_article': {
                    'method': 'GET|POST',
                    'path': '/articles/<int:id>/edit',
                    'template': 'edit_article.html',
                    'variable': 'article',
                    'description': '编辑文章',
                },
                'delete_article': {
                    'method': 'POST',
                    'path': '/articles/<int:id>/delete',
                    'template': None,
                    'description': '删除文章',
                },
                'search': {
                    'method': 'GET',
                    'path': '/search',
                    'template': 'search.html',
                    'variable': 'articles',
                    'description': '搜索文章',
                },
                'category': {
                    'method': 'GET',
                    'path': '/category/<int:id>',
                    'template': 'category.html',
                    'variable': 'articles',
                    'description': '分类文章列表',
                },
            },
            'models': {
                'Article': {
                    'table': 'articles',
                    'fields': {
                        'title': 'String(200)',
                        'slug': 'String(220)',
                        'summary': 'Text',
                        'content': 'Text',
                        'author': 'String(100)',
                        'category': 'String(80)',
                        'tags': 'String(240)',
                        'cover_url': 'String(500)',
                        'status': 'String(40)',
                        'created_at': 'DateTime',
                        'updated_at': 'DateTime',
                    },
                },
                'Comment': {
                    'table': 'comments',
                    'fields': {
                        'author': 'String(100)',
                        'email': 'String(120)',
                        'body': 'Text',
                        'article_id': 'Integer',
                        'created_at': 'DateTime',
                    },
                },
            },
            'features': ['search', 'pagination', 'comment', 'tag', 'category'],
        }


def _extract_json(text: str) -> dict:
    """从可能夹杂解释的文本中提取 JSON。"""
    text = text.strip()
    # 去掉 markdown 代码块
    text = re.sub(r'^```(?:json)?\s*\n?', '', text, flags=re.MULTILINE)
    text = re.sub(r'\n?```\s*$', '', text, flags=re.MULTILINE)
    # 修复常见 JSON 问题
    text = re.sub(r'//.*$', '', text, flags=re.MULTILINE)
    text = re.sub(r',\s*}', '}', text)
    text = re.sub(r',\s*]', ']', text)
    # 提取最外层 JSON
    if '[' in text and ']' in text:
        start = text.index('[')
        end = text.rindex(']') + 1
        text = text[start:end]
    elif '{' in text and '}' in text:
        start = text.index('{')
        end = text.rindex('}') + 1
        text = text[start:end]
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def _slugify_project_name(text: str) -> str:
    text = (text or '').lower()
    if any(w in text for w in ['技术', '代码', '开发', '教程', '开源']):
        return 'devlog_blog'
    if any(w in text for w in ['资讯', '新闻', '企业动态', '行业']):
        return 'newsroom_blog'
    if any(w in text for w in ['摄影', '旅行', '作品', '图文']):
        return 'visual_essay_blog'
    if any(w in text for w in ['笔记', '读书', '学习', '知识']):
        return 'notebook_blog'
    return 'blog_site'
