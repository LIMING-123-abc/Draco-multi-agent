"""
CSS theme library v2 - 6 templates x 2 skins = 12 themes.
Loads from themes_css/ directory. Falls back to compact inline CSS.
"""
import os

THEME_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'themes_css')


def _read_css(name):
    path = os.path.join(THEME_DIR, name + '.css')
    if os.path.isfile(path):
        with open(path, 'r', encoding='utf-8') as f:
            return f.read().strip()
    return ''


def _base_light():
    return ':root{--p:#4f46e5;--ph:#4338ca;--pl:#eef2ff;--bg:#f1f5f9;--cb:#fff;--t:#0f172a;--ts:#475569;--tm:#94a3b8;--b:#e2e8f0;--r:10px;--rs:6px;--sans:system-ui,sans-serif;--mono:ui-monospace,monospace;--serif:ui-serif,Georgia,serif}*{margin:0;padding:0;box-sizing:border-box}body{font-family:var(--sans);background:var(--bg);color:var(--t);line-height:1.6;min-height:100vh;display:flex}nav.sidebar{background:#1e1b4b;width:250px;min-height:100vh;padding:24px 0;position:fixed;top:0;left:0;bottom:0;z-index:100}nav.sidebar a{display:flex;align-items:center;gap:10px;color:rgba(255,255,255,.75);text-decoration:none;padding:9px 24px;font-size:14px;border-left:3px solid transparent}nav.sidebar a:hover{background:rgba(255,255,255,.08);color:#fff}.main-wrapper{margin-left:250px;flex:1;padding:28px 24px}.container{max-width:1200px;margin:0 auto}.card{background:var(--cb);border-radius:var(--r);box-shadow:0 1px 3px rgba(0,0,0,.06);padding:24px;margin-bottom:20px;border:1px solid var(--b)}.page-header h1{font-family:var(--serif);font-size:28px;font-weight:500;color:var(--t)}.btn{display:inline-flex;align-items:center;gap:6px;padding:9px 18px;border-radius:var(--rs);border:none;cursor:pointer;font-size:14px;font-weight:500;text-decoration:none;transition:all .15s}.btn-primary{background:var(--p);color:#fff}.btn-primary:hover{background:var(--ph)}.btn-danger{background:#ef4444;color:#fff}.form-group{margin-bottom:16px}.form-group label{display:block;font-family:var(--mono);font-size:11px;font-weight:500;color:var(--ts);text-transform:uppercase;letter-spacing:.05em;margin-bottom:6px}.form-control{width:100%;padding:9px 14px;border:1.5px solid var(--b);border-radius:var(--rs);font-size:14px;font-family:var(--sans);color:var(--t);background:var(--cb)}.form-control:focus{outline:none;border-color:var(--p);box-shadow:0 0 0 3px var(--pl)}textarea.form-control{min-height:100px;resize:vertical}.form-actions{display:flex;gap:10px;margin-top:20px;padding-top:16px;border-top:1px solid var(--b)}table.data-table{width:100%;border-collapse:collapse;font-size:14px}table.data-table thead th{font-family:var(--mono);font-size:10px;text-transform:uppercase;letter-spacing:.08em;color:var(--tm);padding:12px 16px;text-align:left;border-bottom:2px solid var(--b);background:var(--bg)}table.data-table tbody td{padding:12px 16px;border-bottom:1px solid #f1f5f9;color:var(--ts);vertical-align:middle}table.data-table tbody tr:hover td{background:#f8fafc}.badge{display:inline-flex;align-items:center;font-family:var(--mono);font-size:10px;font-weight:500;padding:3px 10px;border-radius:20px}.badge-primary{background:var(--pl);color:var(--p)}.badge-success{background:#ecfdf5;color:#059669}.alert{padding:14px 18px;border-radius:var(--rs);margin-bottom:16px;font-size:14px}.alert-success{background:#ecfdf5;color:#065f46;border:1px solid #a7f3d0}.alert-error{background:#fef2f2;color:#991b1b;border:1px solid #fecaca}.pagination{display:flex;align-items:center;justify-content:space-between;padding:12px 0;font-size:13px;color:var(--tm)}.pagination .page-btn{min-width:32px;height:32px;border-radius:var(--rs);border:1px solid var(--b);background:var(--cb);font-family:var(--mono);font-size:12px;cursor:pointer;color:var(--ts)}.pagination .page-btn.active{background:var(--p);color:#fff;border-color:var(--p)}.toolbar{display:flex;align-items:center;gap:12px;margin-bottom:20px;flex-wrap:wrap}.stats-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px;margin-bottom:24px}.stat-card{background:var(--cb);border-radius:var(--r);border:1px solid var(--b);padding:20px 24px}.stat-card .stat-label{font-family:var(--mono);font-size:10px;text-transform:uppercase;letter-spacing:.08em;color:var(--tm);margin-bottom:8px}.stat-card .stat-value{font-family:var(--serif);font-size:30px;font-weight:500;color:var(--t);line-height:1}footer{text-align:center;padding:20px 24px;color:var(--tm);font-size:12px;font-family:var(--mono);border-top:1px solid var(--b);margin-top:auto}@media(max-width:768px){nav.sidebar{width:64px;padding:12px 0}nav.sidebar a{font-size:0;justify-content:center;padding:10px}.main-wrapper{margin-left:64px}}'


def _base_dark():
    css = _base_light()
    css = css.replace('--p:#4f46e5;--ph:#4338ca;--pl:#eef2ff;--bg:#f1f5f9;--cb:#fff;--t:#0f172a;--ts:#475569;--tm:#94a3b8;--b:#e2e8f0','--p:#818cf8;--ph:#6366f1;--pl:rgba(129,140,248,.12);--bg:#0f172a;--cb:#1e293b;--t:#e2e8f0;--ts:#94a3b8;--tm:#64748b;--b:#334155')
    css = css.replace('#1e1b4b','#0f0f23')
    css = css.replace('#f8fafc','rgba(255,255,255,.03)')
    return css


def _api_light():
    return ':root{--p:#059669;--ph:#047857;--bg:#fafafa;--cb:#fff;--t:#1a1a1a;--ts:#525252;--tm:#a3a3a3;--b:#e5e5e5;--r:8px;--mono:ui-monospace,monospace}*{margin:0;padding:0;box-sizing:border-box}body{font-family:var(--mono);background:var(--bg);color:var(--t);line-height:1.7;padding:40px 24px;max-width:860px;margin:0 auto}header{margin-bottom:32px;padding-bottom:20px;border-bottom:1px solid var(--b)}header h1{font-size:20px;font-weight:600;color:var(--p)}.endpoint{margin-bottom:8px;padding:14px 18px;background:var(--cb);border-radius:0 var(--r) var(--r) 0;border:1px solid var(--b);border-left:3px solid var(--p)}.endpoint .method{font-weight:700;color:var(--p);margin-right:14px;font-size:13px}.endpoint .path{color:var(--ts);font-size:14px;font-family:var(--mono)}pre{background:#1e293b;color:#34d399;padding:18px 20px;border-radius:var(--r);overflow-x:auto;font-size:13px;line-height:1.6;margin:12px 0}.btn{display:inline-flex;align-items:center;padding:9px 18px;border-radius:6px;border:none;cursor:pointer;font-size:14px;font-weight:600;text-decoration:none}.btn-primary{background:var(--p);color:#fff}.btn-primary:hover{background:var(--ph)}footer{text-align:center;padding:24px 0;color:var(--tm);font-size:11px;font-family:var(--mono);margin-top:40px;border-top:1px solid var(--b)}'


def _api_dark():
    css = _api_light()
    for a,b in [('--p:#059669','--p:#34d399'),('--ph:#047857','--ph:#6ee7b7'),('--bg:#fafafa','--bg:#0a0a0a'),('--cb:#fff','--cb:#111'),('--t:#1a1a1a','--t:#e5e5e5'),('--ts:#525252','--ts:#a3a3a3'),('--tm:#a3a3a3','--tm:#525252'),('--b:#e5e5e5','--b:#262626')]:
        css = css.replace(a,b)
    return css


def _blog_components():
    return '''
.blog-hero{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(280px,.8fr);gap:32px;align-items:end;padding:56px 0 34px;border-bottom:1px solid var(--b);margin-bottom:28px}
.blog-hero h1{font-size:clamp(34px,5vw,64px);line-height:1.02;margin:8px 0 14px;color:var(--t)}
.blog-hero p{max-width:680px;color:var(--ts);font-size:17px}
.eyebrow{font-family:var(--mono);font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--p);font-weight:700}
.search-card{background:var(--cb);border:1px solid var(--b);border-radius:var(--r);padding:18px;box-shadow:0 10px 30px rgba(15,23,42,.08)}
.search-inline{display:flex;gap:10px}.search-inline input{margin:0}.search-inline .btn{white-space:nowrap}
.content-toolbar{display:flex;align-items:end;justify-content:space-between;gap:16px;margin:0 0 22px}
.content-toolbar h2{font-size:28px;color:var(--t);margin:4px 0 0}
.article-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:20px}
.article-card{background:var(--cb);border:1px solid var(--b);border-radius:var(--r);overflow:hidden;box-shadow:0 10px 28px rgba(15,23,42,.06);transition:transform .18s,box-shadow .18s}
.article-card:hover{transform:translateY(-3px);box-shadow:0 18px 38px rgba(15,23,42,.1)}
.card-cover{width:100%;height:180px;object-fit:cover;background:var(--pl)}
.card-body{padding:22px}.card-body h3{font-size:22px;line-height:1.25;margin:10px 0}.card-body h3 a{color:var(--t);text-decoration:none}.card-body p{color:var(--ts);font-size:14px}
.article-meta{display:flex;flex-wrap:wrap;gap:10px;color:var(--tm);font-family:var(--mono);font-size:11px;text-transform:uppercase}
.tag-row{display:flex;flex-wrap:wrap;gap:7px;margin-top:16px}.tag{font-size:11px;color:var(--p);background:var(--pl);border-radius:999px;padding:4px 9px}
.empty-state{grid-column:1/-1;text-align:center;border:1px dashed var(--b);border-radius:var(--r);padding:46px;background:var(--cb)}
.empty-state h3{font-size:24px;margin-bottom:8px}.empty-state p{color:var(--ts);margin-bottom:18px}
.compose-shell{max-width:980px;margin:0 auto}.compose-header{padding:32px 0 20px}.compose-header h1{font-size:42px;color:var(--t);margin:6px 0 8px}.compose-header p{color:var(--ts)}
.compose-form{background:var(--cb);border:1px solid var(--b);border-radius:var(--r);padding:24px;box-shadow:0 14px 34px rgba(15,23,42,.08)}
.form-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.span-2{grid-column:1/-1}.article-editor{min-height:260px}
.article-hero{padding:48px 0 26px;border-bottom:1px solid var(--b);margin-bottom:28px}.article-hero h1{font-size:clamp(34px,5vw,68px);line-height:1.05;margin:8px 0 18px;color:var(--t)}
.article-cover{width:100%;max-height:460px;object-fit:cover;border-radius:var(--r);margin-top:24px;border:1px solid var(--b)}
.article-layout{display:grid;grid-template-columns:minmax(0,1fr) 240px;gap:32px}.article-body{background:var(--cb);border:1px solid var(--b);border-radius:var(--r);padding:32px}
.article-body blockquote{border-left:4px solid var(--p);padding:12px 18px;background:var(--pl);border-radius:0 var(--rs) var(--rs) 0;color:var(--ts);margin-bottom:24px}
.prose{font-size:17px;line-height:1.85;color:var(--t);white-space:pre-wrap}.article-side{display:flex;flex-direction:column;gap:10px;position:sticky;top:18px;align-self:start}
.btn-block{width:100%;justify-content:center;text-align:center}.comment-panel{margin-top:28px;background:var(--cb);border:1px solid var(--b);border-radius:var(--r);padding:24px}.comment-panel h2{margin-bottom:8px}.comment-empty{color:var(--ts);font-size:14px}
@media(max-width:800px){.blog-hero,.article-layout{grid-template-columns:1fr}.content-toolbar{align-items:stretch;flex-direction:column}.form-grid{grid-template-columns:1fr}.search-inline{flex-direction:column}.article-side{position:static}}
'''


def _swap(css, replacements):
    for old, new in replacements:
        css = css.replace(old, new)
    return css


def _build():
    L = _base_light()
    D = _base_dark()
    AL = _api_light()
    AD = _api_dark()
    # Variants by color replacement
    dashboard = L.replace('--p:#4f46e5;--ph:#4338ca;--pl:#eef2ff;--bg:#f1f5f9;--cb:#fff;--t:#0f172a;--ts:#475569;--tm:#94a3b8;--b:#e2e8f0','--p:#6366f1;--ph:#4f46e5;--pl:#eef2ff;--bg:#f8fafc;--cb:#fff;--t:#0f172a;--ts:#475569;--tm:#94a3b8;--b:#e2e8f0')
    blog = L.replace('--p:#4f46e5;--ph:#4338ca;--pl:#eef2ff;--bg:#f1f5f9;--cb:#fff;--t:#0f172a;--ts:#475569;--tm:#94a3b8;--b:#e2e8f0','--p:#b45309;--ph:#92400e;--pl:#fffbeb;--bg:#fefce8;--cb:#fff;--t:#1c1917;--ts:#57534e;--tm:#a8a29e;--b:#e7e5e4').replace('#1e1b4b','#fefce8').replace('display:flex','display:block') + _blog_components()
    landing = blog.replace('--p:#b45309;--ph:#92400e;--pl:#fffbeb;--bg:#fefce8;--cb:#fff;--t:#1c1917;--ts:#57534e;--tm:#a8a29e;--b:#e7e5e4','--p:#7c3aed;--ph:#6d28d9;--pl:#faf5ff;--bg:#fff;--cb:#fff;--t:#18181b;--ts:#52525b;--tm:#a1a1aa;--b:#e4e4e7')
    eco = L.replace('--p:#4f46e5;--ph:#4338ca;--pl:#eef2ff;--bg:#f1f5f9;--cb:#fff;--t:#0f172a;--ts:#475569;--tm:#94a3b8;--b:#e2e8f0','--p:#0891b2;--ph:#0e7490;--pl:#ecfeff;--bg:#fafafa;--cb:#fff;--t:#171717;--ts:#525252;--tm:#a3a3a3;--b:#e5e5e5').replace('#1e1b4b','#fafafa')
    admin_paper = _swap(L, [
        ('--p:#4f46e5', '--p:#2563eb'),
        ('--ph:#4338ca', '--ph:#1d4ed8'),
        ('--pl:#eef2ff', '--pl:#eff6ff'),
        ('--bg:#f1f5f9', '--bg:#f8fafc'),
        ('--cb:#fff', '--cb:#ffffff'),
    ])
    admin_obsidian = _swap(D, [
        ('--p:#818cf8', '--p:#38bdf8'),
        ('--ph:#6366f1', '--ph:#0ea5e9'),
        ('--pl:rgba(129,140,248,.12)', '--pl:rgba(56,189,248,.14)'),
        ('#0f0f23', '#07111f'),
    ])
    studio_light = _swap(L, [
        ('--p:#4f46e5', '--p:#ea580c'),
        ('--ph:#4338ca', '--ph:#c2410c'),
        ('--pl:#eef2ff', '--pl:#fff7ed'),
        ('--bg:#f1f5f9', '--bg:#fff7ed'),
        ('#1e1b4b', '#7c2d12'),
    ])
    studio_dark = _swap(D, [
        ('--p:#818cf8', '--p:#fb923c'),
        ('--ph:#6366f1', '--ph:#f97316'),
        ('--pl:rgba(129,140,248,.12)', '--pl:rgba(251,146,60,.14)'),
        ('#0f0f23', '#1c0f0a'),
    ])
    dashboard_signal = _swap(dashboard, [
        ('--p:#6366f1', '--p:#0f766e'),
        ('--ph:#4f46e5', '--ph:#0d9488'),
        ('--pl:#eef2ff', '--pl:#ccfbf1'),
    ])
    dashboard_signal_dark = _swap(D, [
        ('--p:#818cf8', '--p:#2dd4bf'),
        ('--ph:#6366f1', '--ph:#14b8a6'),
        ('--pl:rgba(129,140,248,.12)', '--pl:rgba(45,212,191,.12)'),
    ])
    dashboard_executive = _swap(dashboard, [
        ('--p:#6366f1', '--p:#7c3aed'),
        ('--ph:#4f46e5', '--ph:#6d28d9'),
        ('--bg:#f8fafc', '--bg:#faf5ff'),
        ('--pl:#eef2ff', '--pl:#f3e8ff'),
    ])
    dashboard_executive_dark = _swap(D, [
        ('--p:#818cf8', '--p:#c084fc'),
        ('--ph:#6366f1', '--ph:#a855f7'),
        ('--pl:rgba(129,140,248,.12)', '--pl:rgba(192,132,252,.14)'),
    ])
    editorial_light = _swap(blog, [
        ('--p:#b45309', '--p:#be123c'),
        ('--ph:#92400e', '--ph:#9f1239'),
        ('--pl:#fffbeb', '--pl:#fff1f2'),
        ('--bg:#fefce8', '--bg:#fff7f7'),
        ('#fefce8', '#fff7f7'),
    ])
    editorial_dark = _swap(D, [
        ('--p:#818cf8', '--p:#fb7185'),
        ('--ph:#6366f1', '--ph:#f43f5e'),
        ('--pl:rgba(129,140,248,.12)', '--pl:rgba(251,113,133,.14)'),
    ])
    journal_light = _swap(blog, [
        ('--p:#b45309', '--p:#15803d'),
        ('--ph:#92400e', '--ph:#166534'),
        ('--pl:#fffbeb', '--pl:#f0fdf4'),
        ('--bg:#fefce8', '--bg:#f7fee7'),
        ('#fefce8', '#f7fee7'),
    ])
    journal_dark = _swap(D, [
        ('--p:#818cf8', '--p:#4ade80'),
        ('--ph:#6366f1', '--ph:#22c55e'),
        ('--pl:rgba(129,140,248,.12)', '--pl:rgba(74,222,128,.14)'),
    ])
    devlog_light = _swap(blog, [
        ('--p:#b45309', '--p:#2563eb'),
        ('--ph:#92400e', '--ph:#1d4ed8'),
        ('--pl:#fffbeb', '--pl:#eff6ff'),
        ('--bg:#fefce8', '--bg:#f8fafc'),
        ('#fefce8', '#f8fafc'),
    ])
    devlog_dark = _swap(D, [
        ('--p:#818cf8', '--p:#60a5fa'),
        ('--ph:#6366f1', '--ph:#3b82f6'),
        ('--pl:rgba(129,140,248,.12)', '--pl:rgba(96,165,250,.14)'),
    ])
    notebook_light = _swap(blog, [
        ('--p:#b45309', '--p:#15803d'),
        ('--ph:#92400e', '--ph:#166534'),
        ('--pl:#fffbeb', '--pl:#f0fdf4'),
        ('--bg:#fefce8', '--bg:#f7fee7'),
        ('#fefce8', '#f7fee7'),
    ])
    notebook_dark = _swap(D, [
        ('--p:#818cf8', '--p:#4ade80'),
        ('--ph:#6366f1', '--ph:#22c55e'),
        ('--pl:rgba(129,140,248,.12)', '--pl:rgba(74,222,128,.14)'),
    ])
    newsroom_light = _swap(blog, [
        ('--p:#b45309', '--p:#be123c'),
        ('--ph:#92400e', '--ph:#9f1239'),
        ('--pl:#fffbeb', '--pl:#fff1f2'),
        ('--bg:#fefce8', '--bg:#fff1f2'),
        ('#fefce8', '#fff1f2'),
    ])
    newsroom_dark = _swap(D, [
        ('--p:#818cf8', '--p:#fb7185'),
        ('--ph:#6366f1', '--ph:#f43f5e'),
        ('--pl:rgba(129,140,248,.12)', '--pl:rgba(251,113,133,.14)'),
    ])
    visual_essay_light = _swap(blog, [
        ('--p:#b45309', '--p:#7c3aed'),
        ('--ph:#92400e', '--ph:#6d28d9'),
        ('--pl:#fffbeb', '--pl:#faf5ff'),
        ('--bg:#fefce8', '--bg:#faf5ff'),
        ('#fefce8', '#faf5ff'),
    ])
    visual_essay_dark = _swap(D, [
        ('--p:#818cf8', '--p:#c084fc'),
        ('--ph:#6366f1', '--ph:#a855f7'),
        ('--pl:rgba(129,140,248,.12)', '--pl:rgba(192,132,252,.14)'),
    ])
    launch_vivid = _swap(landing, [
        ('--p:#7c3aed', '--p:#ec4899'),
        ('--ph:#6d28d9', '--ph:#db2777'),
        ('--pl:#faf5ff', '--pl:#fdf2f8'),
        ('--bg:#fff', '--bg:#fff7fb'),
    ])
    launch_vivid_dark = _swap(D, [
        ('--p:#818cf8', '--p:#f472b6'),
        ('--ph:#6366f1', '--ph:#ec4899'),
        ('--pl:rgba(129,140,248,.12)', '--pl:rgba(244,114,182,.14)'),
    ])
    launch_cosmos = _swap(landing, [
        ('--p:#7c3aed', '--p:#2563eb'),
        ('--ph:#6d28d9', '--ph:#1d4ed8'),
        ('--pl:#faf5ff', '--pl:#eff6ff'),
        ('--bg:#fff', '--bg:#f8fbff'),
    ])
    launch_cosmos_dark = _swap(D, [
        ('--p:#818cf8', '--p:#60a5fa'),
        ('--ph:#6366f1', '--ph:#3b82f6'),
        ('--pl:rgba(129,140,248,.12)', '--pl:rgba(96,165,250,.14)'),
    ])
    boutique_light = _swap(eco, [
        ('--p:#0891b2', '--p:#c2410c'),
        ('--ph:#0e7490', '--ph:#9a3412'),
        ('--pl:#ecfeff', '--pl:#fff7ed'),
        ('--bg:#fafafa', '--bg:#fffaf5'),
        ('#fafafa', '#fff7ed'),
    ])
    boutique_dark = _swap(D, [
        ('--p:#818cf8', '--p:#fdba74'),
        ('--ph:#6366f1', '--ph:#fb923c'),
        ('--pl:rgba(129,140,248,.12)', '--pl:rgba(253,186,116,.14)'),
    ])
    market_light = _swap(eco, [
        ('--p:#0891b2', '--p:#059669'),
        ('--ph:#0e7490', '--ph:#047857'),
        ('--pl:#ecfeff', '--pl:#ecfdf5'),
        ('--bg:#fafafa', '--bg:#f0fdf4'),
        ('#fafafa', '#ecfccb'),
    ])
    market_dark = _swap(D, [
        ('--p:#818cf8', '--p:#34d399'),
        ('--ph:#6366f1', '--ph:#10b981'),
        ('--pl:rgba(129,140,248,.12)', '--pl:rgba(52,211,153,.14)'),
    ])
    api_console = _swap(AL, [
        ('--p:#059669', '--p:#2563eb'),
        ('--ph:#047857', '--ph:#1d4ed8'),
        ('pre{background:#1e293b;color:#34d399', 'pre{background:#0f172a;color:#93c5fd'),
    ])
    api_console_dark = _swap(AD, [
        ('--p:#34d399', '--p:#60a5fa'),
        ('--ph:#6ee7b7', '--ph:#3b82f6'),
        ('pre{background:#1e293b;color:#34d399', 'pre{background:#020617;color:#93c5fd'),
    ])
    return {
        'crud_light': L, 'crud_dark': D,
        'api_light': AL, 'api_dark': AD,
        'dashboard_light': dashboard, 'dashboard_dark': D,
        'blog_light': blog, 'blog_dark': D,
        'landing_light': landing, 'landing_dark': D,
        'ecommerce_light': eco, 'ecommerce_dark': D,
        'admin_paper_light': admin_paper, 'admin_paper_dark': admin_obsidian,
        'studio_light': studio_light, 'studio_dark': studio_dark,
        'dashboard_signal_light': dashboard_signal, 'dashboard_signal_dark': dashboard_signal_dark,
        'dashboard_executive_light': dashboard_executive, 'dashboard_executive_dark': dashboard_executive_dark,
        'editorial_light': editorial_light, 'editorial_dark': editorial_dark,
        'journal_light': journal_light, 'journal_dark': journal_dark,
        'devlog_light': devlog_light, 'devlog_dark': devlog_dark,
        'notebook_light': notebook_light, 'notebook_dark': notebook_dark,
        'newsroom_light': newsroom_light, 'newsroom_dark': newsroom_dark,
        'visual_essay_light': visual_essay_light, 'visual_essay_dark': visual_essay_dark,
        'launch_vivid_light': launch_vivid, 'launch_vivid_dark': launch_vivid_dark,
        'launch_cosmos_light': launch_cosmos, 'launch_cosmos_dark': launch_cosmos_dark,
        'boutique_light': boutique_light, 'boutique_dark': boutique_dark,
        'market_light': market_light, 'market_dark': market_dark,
        'api_console_light': api_console, 'api_console_dark': api_console_dark,
    }


_fallback_cache = None


def _get_fallback(name):
    global _fallback_cache
    if _fallback_cache is None:
        _fallback_cache = _build()
    return _fallback_cache.get(name, _fallback_cache['crud_light'])


def _load_all():
    keys = [
        'crud_light','crud_dark','api_light','api_dark','dashboard_light','dashboard_dark',
        'blog_light','blog_dark','landing_light','landing_dark','ecommerce_light','ecommerce_dark',
        'admin_paper_light','admin_paper_dark','studio_light','studio_dark',
        'dashboard_signal_light','dashboard_signal_dark','dashboard_executive_light','dashboard_executive_dark',
        'editorial_light','editorial_dark','journal_light','journal_dark',
        'devlog_light','devlog_dark','notebook_light','notebook_dark',
        'newsroom_light','newsroom_dark','visual_essay_light','visual_essay_dark',
        'launch_vivid_light','launch_vivid_dark','launch_cosmos_light','launch_cosmos_dark',
        'boutique_light','boutique_dark','market_light','market_dark',
        'api_console_light','api_console_dark',
    ]
    result = {}
    for k in keys:
        css = _read_css(k)
        if not css:
            css = _get_fallback(k)
        result[k] = css
    return result


THEMES = _load_all()
DEFAULT_THEME = 'crud_light'
