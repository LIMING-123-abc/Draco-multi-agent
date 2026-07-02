"""
Planner — wraps KimiBrain to generate agent role definitions from user requirements.
Provides context assembly and fallback handling.
"""
import asyncio
import concurrent.futures
import json
from config import Config
from brains.kimi_brain import KimiBrain
from tools.registry import tool_registry
from rag_injector import RagInjector


class Planner:
    def __init__(self):
        self._load_kimi_config()
        self.rag = RagInjector()

    def _load_kimi_config(self):
        cfg = Config.get_kimi_effective_config()
        self.kimi = KimiBrain(
            api_key=cfg['api_key'],
            base_url=cfg['base_url'],
            model=cfg['model']
        )

    def reload_config(self):
        """Hot-reload Kimi config after user saves settings in page."""
        cfg = Config.get_kimi_effective_config()
        self.kimi.update_config(
            api_key=cfg['api_key'],
            base_url=cfg['base_url'],
            model=cfg['model']
        )

    async def plan(self, goal: str, context: str = "") -> dict:
        """
        Analyze user goal and return a project plan with agent role definitions.
        """
        # Gather available tools info for the planner
        tools_info = []
        for name, func in tool_registry.tools.items():
            tools_info.append({
                "name": name,
                "description": (func.__doc__ or "无描述")[:200]
            })

        # Diagnostic info
        debug = {
            "kimi_available": self.kimi.available,
            "kimi_has_client": self.kimi.client is not None,
            "kimi_api_key_len": len(self.kimi.api_key) if self.kimi.api_key else 0,
        }

        plan = await self.kimi.generate_agent_roles(goal, context, tools_info)

        # Ensure interface_contract exists (add default if missing)
        if not plan.get("interface_contract") and plan.get("agents") and plan.get("_source") != "fallback":
            plan["interface_contract"] = {
                "naming_rules": "使用snake_case命名路由和Python函数，模板变量使用复数形式",
                "routes": {},
                "models": {},
                "file_references": {},
                "shared_variables": {},
            }
        elif not plan.get("interface_contract"):
            plan["interface_contract"] = {}

        # Detect if fallback was used
        plan["_debug"] = debug
        plan["_debug"]["fallback_reason"] = plan.get("_fallback_reason", "")
        plan["_debug"]["kimi_raw"] = plan.get("_kimi_raw", "")[:300]
        plan["_source"] = "kimi" if (self.kimi.available and self.kimi.client
                                      and plan.get("project_name") != "project") else "fallback"

        # Validate plan
        if not plan.get("agents"):
            plan["error"] = plan.get("error") or "无法生成智能体计划，请提供更具体的项目描述。"
            return plan

        # Limit max agents
        max_agents = Config.MAX_AGENTS
        if len(plan["agents"]) > max_agents:
            plan["agents"] = plan["agents"][:max_agents]
            plan["error"] = f"智能体数量超过上限({max_agents})，已截断。"

        # Validate each agent has required fields
        for agent in plan["agents"]:
            agent.setdefault("key", agent.get("name", "").lower().replace(" ", "_"))
            agent.setdefault("emoji", "🤖")
            agent.setdefault("tools_allowed", ["write_file", "read_file"])
            if "write_file" not in agent.get("tools_allowed", []):
                agent["tools_allowed"].append("write_file")

        return plan

    async def plan_config(self, goal: str) -> dict:
        """
        Generate project configuration (models, routes, features) via Kimi.
        Returns a structured config dict, NOT agent role definitions.
        """
        # Try LLM first in a separate thread with strict timeout.
        if self.kimi.available and self.kimi.client:
            pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)
            try:
                future = pool.submit(self._sync_llm_plan_config, goal)
                result = future.result(timeout=12.0)
                if result and result.get('routes'):
                    result['_source'] = 'kimi'
                    return result
            except (concurrent.futures.TimeoutError, Exception):
                pass
            finally:
                pool.shutdown(wait=False)
        fallback = self._fallback_config(goal)
        fallback['_source'] = 'fallback'
        fallback['_fallback_reason'] = 'Kimi 响应超时或失败，使用内置模板'
        return fallback

    def _sync_llm_plan_config(self, goal: str) -> dict:
        """Synchronous: call Kimi via requests (avoid OpenAI SDK timeout bug)."""
        import requests as req
        from agents.library import AGENT_LIBRARY

        if not self.kimi.api_key:
            return None

        features_available = []
        for a in AGENT_LIBRARY:
            if not a.get('always_active') and a.get('trigger_keywords'):
                features_available.append({
                    'feature': a['key'],
                    'name': a['name'],
                    'triggers': a['trigger_keywords'][:3],
                })

        ref_template = self.rag.get_plan_config_template()
        ref_json = json.dumps(ref_template, ensure_ascii=False, indent=2) if ref_template else "{}"

        prompt = (
            f"分析用户需求, 输出项目配置JSON。\n\n"
            f"用户需求: {goal}\n\n"
            f"## 参考模板 (来自已验证可运行的项目)\n"
            f"请参照以下结构输出, 根据用户需求调整模型和路由:\n"
            f"```json\n{ref_json}\n```\n\n"
            f"可选特性:\n"
            f"{json.dumps(features_available, ensure_ascii=False, indent=2)}\n\n"
            f"输出格式:\n{{\n"
            f'  "project_name": "英文slug",\n'
            f'  "project_summary": "一句话描述",\n'
            f'  "routes": {{"route_name": {{"method":"GET","path":"/url","template":"模板.html","variable":"变量名"}}}},\n'
            f'  "models": {{"ModelName": {{"table":"表名","fields":{{"字段名":"类型"}}}}}},\n'
            f'  "features": ["启用的feature_key列表"]\n'
            f'}}\n\n'
            f'规则: 只输出JSON, routes含所有页面, models字段用SQLAlchemy类型名, features从上面选需求明确需要的'
        )

        system = ("你是项目需求分析师。严格参照参考模板的结构和字段命名规范。"
                  "重要: 所有路由名和模型名必须使用 snake_case (小写字母+下划线), 字段名也必须 snake_case。"
                  "分析需求输出精确的项目配置JSON。只输出JSON。")

        try:
            r = req.post(
                self.kimi.base_url + '/chat/completions',
                headers={
                    'Authorization': 'Bearer ' + self.kimi.api_key,
                    'Content-Type': 'application/json',
                },
                json={
                    'model': self.kimi.model,
                    'messages': [
                        {'role': 'system', 'content': system},
                        {'role': 'user', 'content': prompt},
                    ],
                    'temperature': 1,
                    'max_tokens': 2000,
                },
                timeout=12,
            )
            if r.status_code != 200:
                return None
            content = r.json().get('choices', [{}])[0].get('message', {}).get('content', '')
            if not content:
                return None
        except Exception:
            return None

        result = self.kimi._extract_json(content)
        if not result.get('routes') and not result.get('models'):
            return None

        result.setdefault('project_name', 'project')
        result.setdefault('project_summary', goal)
        result.setdefault('features', [])
        return result

    @staticmethod
    def _fallback_config(goal: str) -> dict:
        """Smart fallback: extract entity + fields from user goal, generate generic CRUD config."""
        import re

        # ── Step 1: Extract core entity name ──
        entity_cn, entity_en = _extract_entity(goal)

        # ── Step 2: Extract fields from goal ──
        fields = _extract_fields(goal)

        # ── Step 3: Build model and routes ──
        model_name = _to_class_name(entity_en)
        table_name = entity_en.lower().replace(' ', '_')
        route_prefix = entity_en.lower().replace(' ', '_')

        if not fields:
            fields = {'title': 'String(200)', 'description': 'Text', 'created_at': 'DateTime'}

        routes = {
            'index': {'method': 'GET', 'path': '/', 'template': 'index.html', 'variable': f'{route_prefix}s'},
            f'create_{route_prefix}': {'method': 'GET|POST', 'path': '/create', 'template': f'create_{route_prefix}.html', 'variable': 'form'},
            f'{route_prefix}_detail': {'method': 'GET', 'path': f'/{route_prefix}/<int:id>', 'template': f'{route_prefix}_detail.html', 'variable': route_prefix},
            f'edit_{route_prefix}': {'method': 'GET|POST', 'path': f'/{route_prefix}/<int:id>/edit', 'template': f'edit_{route_prefix}.html', 'variable': route_prefix},
            f'delete_{route_prefix}': {'method': 'POST', 'path': f'/{route_prefix}/<int:id>/delete', 'template': None, 'variable': None},
        }

        return {
            'project_name': entity_en.lower().replace(' ', '_'),
            'project_summary': goal,
            'routes': routes,
            'models': {
                model_name: {'table': table_name + 's', 'fields': fields},
            },
            'features': [],
        }


def _extract_entity(goal: str) -> tuple:
    """Extract core entity name from goal. Returns (chinese_name, english_name)."""
    import re

    # Common Chinese patterns: XX管理系统, XX平台, XX系统
    cn_patterns = [
        (r'([一-鿿\w]+)管理系统', 'Management System'),
        (r'([一-鿿\w]+)管理平台', 'Management Platform'),
        (r'([一-鿿\w]+)系统', 'System'),
        (r'([一-鿿\w]+)平台', 'Platform'),
        (r'([一-鿿\w]+)管理', 'Management'),
    ]
    for pat, suffix in cn_patterns:
        m = re.search(pat, goal)
        if m:
            cn = _strip_verb_prefix(m.group(1))
            en = _cn_to_en_entity(cn)
            return cn, en

    # Pattern: "做一个XX" / "一个XX" / "build a XX"
    en_patterns = [
        r'(?:做|建|创建|开发|搭建|编写|写)(?:一[个种])?([一-鿿\w]{1,10})',
        r'(?:build|create|make|develop)\s+(?:a|an)\s+(\w{2,20})',
    ]
    for pat in en_patterns:
        m = re.search(pat, goal, re.IGNORECASE)
        if m:
            word = m.group(1)
            if re.search(r'[一-鿿]', word):
                return word, _cn_to_en_entity(word)
            return word, word.capitalize()

    # Last resort: pick first meaningful word(s)
    words = re.findall(r'[一-鿿\w]+', goal)
    meaningful = [w for w in words if len(w) > 1 and w.lower() not in
                  ('做', '一个', '个', '的', '了', '是', '我', '要', '想', '帮', '请', '生成', '关于', '宣传站',
                   'a', 'an', 'the', 'to', 'for', 'of', 'in', 'on', 'at', 'is', 'are',
                   'build', 'create', 'make', 'develop', 'want', 'need', 'help', 'with')]
    if meaningful:
        word = meaningful[0]
        if re.search(r'[一-鿿]', word):
            return word, _cn_to_en_entity(word)
        return word, word.capitalize()

    return 'item', 'Item'


def _strip_verb_prefix(text: str) -> str:
    """Remove leading verb prefixes like 做/建/创建/开发 from captured entity text."""
    prefixes = ['做一个', '做', '建一个', '建', '创建一个', '创建', '开发一个', '开发',
                '搭建', '编写', '写一个', '写', '弄一个', '搞一个']
    for p in sorted(prefixes, key=len, reverse=True):
        if text.startswith(p) and len(text) > len(p):
            return text[len(p):]
    return text


def _extract_fields(goal: str) -> dict:
    """Try to extract field definitions from goal text. Returns {field_name: type} or {}."""
    import re

    # Pattern: "有/包含/包括 X、Y、Z" or "fields: x, y, z"
    field_patterns = [
        r'(?:有|包含|包括|需要|字段[：:]?\s*)[\s]*([一-鿿\w、，, ]{4,80}?)(?:[。.等]|\Z)',
        r'(?:fields?|columns?|属性)[：:]\s*([\w\s,，、]{4,80})',
    ]

    raw_fields = None
    for pat in field_patterns:
        m = re.search(pat, goal, re.IGNORECASE)
        if m:
            raw_fields = m.group(1).strip().rstrip('。.。等')
            break

    if not raw_fields:
        # Try to find comma/、separated list anywhere
        m = re.search(r'([一-鿿]{2,4}[、，,][一-鿿]{2,4}(?:[、，,][一-鿿]{2,4})+)', goal)
        if m:
            raw_fields = m.group(1)

    if not raw_fields:
        return {}

    # Split by 、，, or spaces
    parts = re.split(r'[、，,]+', raw_fields)
    fields = {}
    for part in parts:
        part = part.strip()
        if len(part) < 2:
            continue
        en_name, ftype = _cn_field_to_en(part)
        if en_name and en_name not in fields:
            fields[en_name] = ftype

    return fields


def _cn_to_en_entity(cn_word: str) -> str:
    """Map Chinese entity word to English class name."""
    mapping = {
        '图书': 'Book', '书籍': 'Book', '书': 'Book',
        '员工': 'Employee', '雇员': 'Employee', '职工': 'Employee',
        '学生': 'Student', '课程': 'Course', '成绩': 'Score',
        '商品': 'Product', '产品': 'Product', '商城': 'Shop', '商店': 'Shop', '订单': 'Order',
        '文章': 'Post', '博客': 'Post', '新闻': 'News',
        '任务': 'Task', '待办': 'Task', '项目': 'Project',
        '用户': 'User', '会员': 'Member', '客户': 'Customer',
        '库存': 'Inventory', '仓库': 'Warehouse', '供应商': 'Supplier',
        '评论': 'Comment', '留言': 'Message', '反馈': 'Feedback',
        '发票': 'Invoice', '账单': 'Bill', '支付': 'Payment',
        '日程': 'Event', '活动': 'Event', '会议': 'Meeting',
        '笔记': 'Note', '便签': 'Note', '文档': 'Document',
        '联系人': 'Contact', '地址': 'Address',
        '申请': 'Application', '审批': 'Approval',
        '食谱': 'Recipe', '菜单': 'Menu',
        '音乐': 'Music', '视频': 'Video', '图片': 'Image', '照片': 'Photo',
        '车辆': 'Vehicle', '设备': 'Device', '资产': 'Asset',
        '合同': 'Contract', '协议': 'Agreement',
        '问卷': 'Survey', '考试': 'Exam', '试题': 'Question',
        '医院': 'Hospital', '医生': 'Doctor', '病人': 'Patient', '预约': 'Appointment',
        '酒店': 'Hotel', '房间': 'Room', '预订': 'Reservation',
        '餐厅': 'Restaurant', '菜品': 'Dish',
        '健身': 'Fitness', '运动': 'Sport', '锻炼': 'Workout',
        '宠物': 'Pet', '动物': 'Animal',
        '花卉': 'Flower', '植物': 'Plant',
        '电影': 'Movie', '电视剧': 'Drama', '节目': 'Show',
        '游戏': 'Game',
        '公告': 'Announcement', '通知': 'Notification',
    }
    if cn_word in mapping:
        return mapping[cn_word]
    # Partial match: try stripping common adjective prefixes
    adj_prefixes = ['智能', '在线', '企业', '个人', '家庭', '社区', '校园', '移动', '云', '微']
    for prefix in adj_prefixes:
        if cn_word.startswith(prefix) and len(cn_word) > len(prefix):
            stripped = cn_word[len(prefix):]
            if stripped in mapping:
                return mapping[stripped]
    # Check if any known entity word is contained (longest match first)
    for key in sorted(mapping.keys(), key=len, reverse=True):
        if key in cn_word:
            return mapping[key]
    # Try pinyin-like conversion: just use ascii-safe version
    import re
    # Extract English words first (e.g. "deepseek大模型" -> "deepseek")
    eng_words = re.findall(r'[a-zA-Z]{2,}', cn_word)
    if eng_words:
        safe = ''.join(w.capitalize() for w in eng_words)
    else:
        safe = re.sub(r'[^a-zA-Z0-9]', '', cn_word)
        if not safe or len(safe) < 2:
            safe = 'Item'
    # Ensure valid Python identifier
    if safe and safe[0].isdigit():
        safe = '_' + safe
    safe = re.sub(r'[^a-zA-Z0-9_]', '', safe) if safe else 'Item'
    return safe or 'Item'


def _cn_field_to_en(cn_field: str) -> tuple:
    """Map Chinese field name to (english_name, sqlalchemy_type). Returns (None, None) on miss."""
    mapping = {
        '姓名': ('name', 'String(80)'), '名字': ('name', 'String(80)'), '名称': ('name', 'String(200)'), '书名': ('title', 'String(200)'),
        '标题': ('title', 'String(200)'), '题目': ('title', 'String(200)'),
        '内容': ('content', 'Text'), '详情': ('detail', 'Text'), '描述': ('description', 'Text'),
        '说明': ('description', 'Text'), '备注': ('notes', 'Text'), '摘要': ('summary', 'Text'),
        '价格': ('price', 'Float'), '金额': ('amount', 'Float'), '费用': ('cost', 'Float'),
        '数量': ('quantity', 'Integer'), '库存': ('stock', 'Integer'), '人数': ('capacity', 'Integer'),
        '年龄': ('age', 'Integer'), '分数': ('score', 'Float'), '成绩': ('score', 'Float'),
        '邮箱': ('email', 'String(120)'), '邮件': ('email', 'String(120)'), '电子邮箱': ('email', 'String(120)'),
        '电话': ('phone', 'String(20)'), '手机': ('phone', 'String(20)'), '联系方式': ('contact', 'String(80)'),
        '地址': ('address', 'String(200)'), '位置': ('location', 'String(200)'), '地点': ('location', 'String(200)'),
        '网址': ('url', 'String(500)'), '链接': ('url', 'String(500)'), '网站': ('website', 'String(200)'),
        '用户名': ('username', 'String(80)'), '账号': ('username', 'String(80)'), '昵称': ('nickname', 'String(80)'),
        '密码': ('password_hash', 'String(256)'), '密碼': ('password_hash', 'String(256)'),
        '状态': ('status', 'String(50)'), '类型': ('type', 'String(50)'), '分类': ('category', 'String(50)'),
        '标签': ('tag', 'String(50)'), '关键词': ('keywords', 'String(200)'),
        '日期': ('date', 'DateTime'), '时间': ('time', 'DateTime'), '截止日期': ('deadline', 'DateTime'),
        '作者': ('author', 'String(80)'), '来源': ('source', 'String(200)'),
        '优先级': ('priority', 'Integer'), '等级': ('level', 'Integer'), '评分': ('rating', 'Float'),
        '图片': ('image_url', 'String(500)'), '头像': ('avatar_url', 'String(500)'), '照片': ('photo_url', 'String(500)'),
        '是否完成': ('completed', 'Boolean'), '完成': ('completed', 'Boolean'),
        '是否激活': ('is_active', 'Boolean'), '激活': ('is_active', 'Boolean'),
        '是否公开': ('is_public', 'Boolean'), '公开': ('is_public', 'Boolean'),
        '部门': ('department', 'String(80)'), '职位': ('position', 'String(80)'),
        '工号': ('employee_id', 'String(50)'), '学号': ('student_id', 'String(50)'),
        '性别': ('gender', 'String(10)'), '生日': ('birthday', 'DateTime'),
        'ISBN': ('isbn', 'String(20)'), '出版社': ('publisher', 'String(200)'),
        '品牌': ('brand', 'String(80)'), '型号': ('model', 'String(80)'), '规格': ('spec', 'String(200)'),
        '公司': ('company', 'String(200)'), '组织': ('organization', 'String(200)'),
        '薪资': ('salary', 'Float'), '工资': ('salary', 'Float'),
    }
    # Exact match
    if cn_field in mapping:
        return mapping[cn_field]
    # Partial match: check if any mapping key is contained in the field or vice versa
    for cn_key, (en, ftype) in mapping.items():
        if cn_key in cn_field or cn_field in cn_key:
            return (en, ftype)
    # Unknown field: try pinyin-derived name, default to String
    import re
    safe = re.sub(r'[^a-zA-Z]', '', cn_field.lower())  # crude, but works for English-mixed fields
    if len(safe) >= 2:
        return (safe[:30], 'String(200)')
    return (None, None)


def _to_class_name(name: str) -> str:
    """Convert a name to PascalCase class name."""
    parts = name.replace('_', ' ').replace('-', ' ').split()
    return ''.join(p.capitalize() for p in parts if p) or 'Item'
