"""
模板注册表 v2 — 加载 6 个模板定义，支持多皮肤切换。
类型: fullstack_monolith, separated_fullstack, dashboard, blog, landing, ecommerce
"""
import json
import os
from .themes import THEMES, DEFAULT_THEME

_registry = None


def _load_all():
    global _registry
    if _registry is not None:
        return _registry

    _registry = {}
    def_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'definitions')
    if not os.path.isdir(def_dir):
        return _registry

    for fname in sorted(os.listdir(def_dir)):
        if not fname.endswith('.json'):
            continue
        fpath = os.path.join(def_dir, fname)
        try:
            with open(fpath, 'r', encoding='utf-8') as f:
                tmpl = json.load(f)
            tid = tmpl.get('id')
            if tid and tmpl.get('type') == 'blog':
                _populate_template(tmpl)
                _registry[tid] = tmpl
        except Exception as e:
            print(f'[TemplateRegistry] {fname}: {e}')

    return _registry


def _populate_template(tmpl: dict):
    theme_name = tmpl.get('theme', DEFAULT_THEME)
    tmpl['_css'] = THEMES.get(theme_name, THEMES[DEFAULT_THEME])
    tmpl['_theme_name'] = theme_name
    skins = tmpl.get('skins', [])
    if not skins:
        skins = [{'id': theme_name, 'name': 'default', 'icon': 'art'}]
    populated = []
    for skin in skins:
        sid = skin.get('id', '')
        skin['_css'] = THEMES.get(sid, THEMES.get(DEFAULT_THEME, ''))
        populated.append(skin)
    tmpl['_skins'] = populated


def list_template_types():
    templates = _load_all()
    types = {}
    for tmpl in templates.values():
        ttype = tmpl.get('type', 'other')
        if ttype not in types:
            types[ttype] = {
                'id': ttype,
                'name': tmpl.get('type_name', ttype),
                'icon': _type_icon(ttype),
                'count': 0,
                'templates': [],
                'featured_tags': [],
            }
        types[ttype]['count'] += 1
        summary = _summarize(tmpl)
        types[ttype]['templates'].append(summary)
        for tag in summary.get('tags', [])[:3]:
            if tag not in types[ttype]['featured_tags']:
                types[ttype]['featured_tags'].append(tag)
    return list(types.values())


def list_templates(template_type=None):
    templates = _load_all()
    result = []
    for tmpl in templates.values():
        if template_type and tmpl.get('type') != template_type:
            continue
        result.append(_summarize(tmpl))
    return result


def get_template(template_id: str):
    templates = _load_all()
    return templates.get(template_id)


def get_template_css(template_id: str, skin_id: str = None) -> str:
    tmpl = get_template(template_id)
    if not tmpl:
        return THEMES[DEFAULT_THEME]
    if skin_id:
        for s in tmpl.get('_skins', []):
            if s.get('id') == skin_id:
                return s.get('_css', THEMES[DEFAULT_THEME])
    return tmpl.get('_css', THEMES[DEFAULT_THEME])


def get_template_skins(template_id: str) -> list:
    tmpl = get_template(template_id)
    if not tmpl:
        return []
    skins = tmpl.get('_skins', [])
    return [
        {
            'id': s['id'],
            'name': s['name'],
            'icon': s.get('icon', 'art'),
            'description': s.get('description', ''),
        }
        for s in skins
    ]


def get_template_layout(template_id: str) -> str:
    tmpl = get_template(template_id)
    if tmpl:
        return tmpl.get('layout', 'sidebar')
    return 'sidebar'


def is_separated(template_id: str) -> bool:
    tmpl = get_template(template_id)
    if tmpl:
        return tmpl.get('separated_frontend', False)
    return False


def _summarize(tmpl: dict) -> dict:
    skin_list = []
    for s in tmpl.get('_skins', []):
        skin_list.append({
            'id': s['id'],
            'name': s['name'],
            'icon': s.get('icon', 'art'),
            'description': s.get('description', ''),
        })
    return {
        'id': tmpl.get('id'),
        'name': tmpl.get('name'),
        'type': tmpl.get('type'),
        'type_name': tmpl.get('type_name'),
        'description': tmpl.get('description'),
        'icon': tmpl.get('icon', 'doc'),
        'tags': tmpl.get('tags', []),
        'suitable_for': tmpl.get('suitable_for', []),
        'has_frontend': tmpl.get('has_frontend', True),
        'layout': tmpl.get('layout', 'sidebar'),
        'separated_frontend': tmpl.get('separated_frontend', False),
        'skins': skin_list,
        'skin_count': len(skin_list),
        'features': tmpl.get('features', []),
        'highlight': tmpl.get('highlight', ''),
        'difficulty': tmpl.get('difficulty', 'standard'),
        'preview': tmpl.get('preview', {}),
        'audience': tmpl.get('audience', []),
    }


def _type_icon(ttype: str) -> str:
    icons = {
        'fullstack_monolith': 'chart',
        'separated_fullstack': 'plug',
        'dashboard': 'chart',
        'blog': 'edit',
        'landing': 'rocket',
        'ecommerce': 'cart',
    }
    return icons.get(ttype, 'folder')


_load_all()
