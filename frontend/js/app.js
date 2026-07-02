/**
 * Draco 多智能体平台 v3.0 — 模板选择 + 智能体协作
 * Workflow: 选类型 → 选模板 → 输需求 → 智能体生成 → 产出
 */
var API_BASE = 'http://127.0.0.1:8081';
var APP = {
  user: null, plan: null, agentCards: {}, totalAgents: 0,
  projectId: null, currentPage: 'workshop',
  templateTypes: [], templates: [],
  selectedType: null, selectedTemplate: null,
  currentStep: 1, maxStep: 1,
  _configLoaded: false, _agentsRendered: false,
  selectedSkin: '',
};

var $ = function(id) { return document.getElementById(id); };
function esc(s) { return String(s).replace(/</g,'&lt;').replace(/>/g,'&gt;'); }

var TEMPLATE_ICON_MAP = {
  chart: '📊',
  plug: '🔌',
  rocket: '🚀',
  cart: '🛍️',
  folder: '📁',
  edit: '✍️',
  doc: '📄',
  art: '🎨',
  sun: '☀️',
  moon: '🌙'
};

function iconGlyph(icon) {
  return TEMPLATE_ICON_MAP[icon] || icon || '📄';
}

function getTemplateById(templateId) {
  for (var i = 0; i < APP.templates.length; i++) {
    if (APP.templates[i].id === templateId) return APP.templates[i];
  }
  return null;
}

function getTypeById(typeId) {
  for (var i = 0; i < APP.templateTypes.length; i++) {
    if (APP.templateTypes[i].id === typeId) return APP.templateTypes[i];
  }
  return null;
}

function getPreviewPalette(tmpl) {
  if (tmpl && tmpl.preview && tmpl.preview.palette && tmpl.preview.palette.length >= 3) {
    return tmpl.preview.palette;
  }
  var byType = {
    fullstack_monolith: ['#2563eb', '#0f172a', '#eff6ff'],
    separated_fullstack: ['#2563eb', '#0f172a', '#93c5fd'],
    dashboard: ['#0f766e', '#14b8a6', '#ccfbf1'],
    blog: ['#be123c', '#9f1239', '#fff1f2'],
    landing: ['#ec4899', '#7c3aed', '#fdf2f8'],
    ecommerce: ['#c2410c', '#9a3412', '#fff7ed']
  };
  return byType[tmpl.type] || ['#6366f1', '#4338ca', '#eef2ff'];
}

function getPreviewLayout(tmpl) {
  if (!tmpl) return 'sidebar';
  if (tmpl.layout === 'minimal') return 'api';
  return tmpl.layout || 'sidebar';
}

function renderTemplateStats() {
  var templateTotal = APP.templates.length;
  var typeTotal = APP.templateTypes.length;
  var skinTotal = 0;
  for (var i = 0; i < APP.templates.length; i++) {
    skinTotal += (APP.templates[i].skins || []).length || 1;
  }
  if ($('stat-template-total')) $('stat-template-total').textContent = templateTotal;
  if ($('stat-type-total')) $('stat-type-total').textContent = typeTotal;
  if ($('stat-skin-total')) $('stat-skin-total').textContent = skinTotal;
}

function renderChipList(targetId, items, emptyText) {
  var el = $(targetId);
  if (!el) return;
  var list = items && items.length ? items : [emptyText];
  var html = '';
  for (var i = 0; i < list.length; i++) {
    html += '<span class="detail-chip">' + esc(list[i]) + '</span>';
  }
  el.innerHTML = html;
}

function buildPreviewMarkup(tmpl) {
  var palette = getPreviewPalette(tmpl);
  var layout = getPreviewLayout(tmpl);
  var style = '--tone-1:' + palette[0] + ';--tone-2:' + palette[1] + ';--tone-3:' + palette[2] + ';';
  var shell = '<div class="preview-shell preview-layout-' + layout + '" style="' + style + '">';
  if (layout === 'topnav') {
    return shell +
      '<div class="preview-topbar"></div>' +
      '<div class="preview-topnav-body"><span></span><span></span><span></span></div>' +
      '<div class="preview-cards"><i></i><i></i><i></i></div>' +
      '</div>';
  }
  if (layout === 'dashboard') {
    return shell +
      '<div class="preview-topbar"></div>' +
      '<div class="preview-stats"><i></i><i></i><i></i><i></i></div>' +
      '<div class="preview-chart"></div>' +
      '<div class="preview-table-lines"><i></i><i></i><i></i></div>' +
      '</div>';
  }
  if (layout === 'blog') {
    return shell +
      '<div class="preview-hero-line short"></div>' +
      '<div class="preview-hero-line"></div>' +
      '<div class="preview-article-card"></div>' +
      '<div class="preview-article-lines"><i></i><i></i><i></i></div>' +
      '</div>';
  }
  if (layout === 'landing') {
    return shell +
      '<div class="preview-hero"></div>' +
      '<div class="preview-button-row"><i></i><i></i></div>' +
      '<div class="preview-cards"><i></i><i></i><i></i></div>' +
      '</div>';
  }
  if (layout === 'ecommerce') {
    return shell +
      '<div class="preview-topbar"></div>' +
      '<div class="preview-product-grid"><i></i><i></i><i></i><i></i></div>' +
      '<div class="preview-price-row"><i></i><i></i></div>' +
      '</div>';
  }
  if (layout === 'api') {
    return shell +
      '<div class="preview-code-header"></div>' +
      '<div class="preview-code-lines"><i></i><i></i><i></i><i></i></div>' +
      '<div class="preview-endpoint-row"><i></i><i></i></div>' +
      '</div>';
  }
  return shell +
    '<div class="preview-sidebar-rail"></div>' +
    '<div class="preview-main-stack"><i></i><i></i><i></i></div>' +
    '<div class="preview-table-lines"><i></i><i></i><i></i></div>' +
    '</div>';
}

function resetTemplateDetail() {
  if ($('template-detail-empty')) $('template-detail-empty').style.display = 'block';
  if ($('template-detail-content')) $('template-detail-content').style.display = 'none';
  if ($('skin-picker')) {
    $('skin-picker').style.display = 'none';
    $('skin-picker').innerHTML = '';
  }
}

function renderTemplateDetail(templateId) {
  var tmpl = getTemplateById(templateId);
  if (!tmpl) {
    resetTemplateDetail();
    return;
  }
  if ($('template-detail-empty')) $('template-detail-empty').style.display = 'none';
  if ($('template-detail-content')) $('template-detail-content').style.display = 'block';
  if ($('detail-template-icon')) $('detail-template-icon').textContent = iconGlyph(tmpl.icon);
  if ($('detail-template-name')) $('detail-template-name').textContent = tmpl.name || '未命名模板';
  if ($('detail-template-meta')) {
    $('detail-template-meta').textContent =
      (tmpl.type_name || '模板') + ' · ' +
      (tmpl.layout || 'default') + ' · ' +
      ((tmpl.skins || []).length || 1) + ' 个主题';
  }
  if ($('detail-template-highlight')) {
    $('detail-template-highlight').textContent = tmpl.highlight || '内置模板，适合快速生成稳定页面骨架。';
  }
  if ($('detail-template-desc')) $('detail-template-desc').textContent = tmpl.description || '';
  renderChipList('detail-template-scenes', (tmpl.suitable_for || []).slice(0, 6), '通用场景');
  renderChipList('detail-template-features', (tmpl.features || tmpl.tags || []).slice(0, 6), '标准模板');
  renderSkinPicker(templateId);
}

// ═══════════════════════════════════════════
//  AUTH GUARD
// ═══════════════════════════════════════════
function checkAuth() {
  try {
    var saved = localStorage.getItem('draco_user');
    if (!saved) { window.location.href = 'login.html'; return false; }
    APP.user = JSON.parse(saved);
    if (!APP.user || !APP.user.id) { window.location.href = 'login.html'; return false; }
    return true;
  } catch(e) {
    window.location.href = 'login.html';
    return false;
  }
}

// ═══════════════════════════════════════════
//  AGENT LIBRARY DATA (v4: 1 coder + 8 tools)
// ═══════════════════════════════════════════
var AGENT_DATA = [
  { key:"coder_agent", name:"主编码师", emoji:"🧠", cat:"coder", desc:"方向一调LLM生成app.py；方向二确定性生成REST API" },
  { key:"config_manager", name:"配置管家", emoji:"⚙️", cat:"core", desc:"确定性生成 config.py" },
  { key:"model_builder", name:"模型构建师", emoji:"🗄️", cat:"core", desc:"确定性生成 models.py" },
  { key:"dependency_manager", name:"依赖管家", emoji:"📦", cat:"core", desc:"确定性生成 requirements.txt" },
  { key:"static_designer", name:"静态资源师", emoji:"💎", cat:"core", desc:"确定性生成 style.css — 方向一独有" },
  { key:"template_designer", name:"模板设计师", emoji:"🎨", cat:"core", desc:"确定性生成 Jinja2 HTML 模板 — 方向一独有" },
  { key:"frontend_generator", name:"前端生成器", emoji:"🖥️", cat:"core", desc:"生成 Vite + JS SPA 前端项目 — 方向二独有" },
  { key:"test_writer", name:"测试编写师", emoji:"🧪", cat:"aux", desc:"确定性生成 test_app.py" },
  { key:"readme_generator", name:"文档生成师", emoji:"📖", cat:"aux", desc:"确定性生成 README.md" },
  { key:"error_handler", name:"错误处理师", emoji:"🚨", cat:"aux", desc:"确定性生成 errors.py — 方向一独有" }
];

var CAT_LABELS = { coder: "主编码师", core: "核心工具", aux: "辅助工具" };
var CAT_COUNTS = {};
AGENT_DATA.forEach(function(a) { CAT_COUNTS[a.cat] = (CAT_COUNTS[a.cat] || 0) + 1; });

// ═══════════════════════════════════════════
//  API
// ═══════════════════════════════════════════
async function api(url, body) {
  var opt = body ? { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body) } : {};
  var r = await fetch(API_BASE + url, opt);
  return r.json();
}

// ═══════════════════════════════════════════
//  NAVIGATION (Sidebar)
// ═══════════════════════════════════════════
var PAGE_IDS = { workshop: 'sec-workshop', agents: 'sec-agents', config: 'sec-config' };

function switchPage(page) {
  APP.currentPage = page;
  for (var k in PAGE_IDS) {
    var el = $(PAGE_IDS[k]); if (el) el.classList.toggle('on', k === page);
  }
  var items = document.querySelectorAll('.sidebar-nav .nav-item');
  for (var i = 0; i < items.length; i++) {
    items[i].classList.toggle('active', items[i].dataset.page === page);
  }
  if (page === 'workshop') { checkLLMStatus(); loadTemplates(); }
  if (page === 'config' && !APP._configLoaded) { loadConfig(); }
  if (page === 'agents' && !APP._agentsRendered) { renderAgentLibrary(); APP._agentsRendered = true; }
}

function setupSidebar() {
  var nav = document.getElementById('sidebar-nav');
  if (!nav) return;
  nav.innerHTML =
    '<button class="nav-item active" data-page="workshop" onclick="switchPage(\'workshop\')">' +
      '<span class="nav-icon">🏠</span> 项目工坊' +
    '</button>' +
    '<button class="nav-item" data-page="agents" onclick="switchPage(\'agents\')">' +
      '<span class="nav-icon">🤖</span> 智能体库' +
      '<span class="nav-badge">10</span>' +
    '</button>' +
    '<button class="nav-item" data-page="config" onclick="switchPage(\'config\')">' +
      '<span class="nav-icon">⚙️</span> 配置中心' +
    '</button>';
}

// ═══════════════════════════════════════════
//  STEP NAVIGATION
// ═══════════════════════════════════════════
function goToStep(step) {
  if (step > APP.maxStep) return;
  APP.currentStep = step;

  for (var s = 1; s <= 5; s++) {
    var panel = $('step-panel-' + s);
    if (panel) panel.classList.toggle('on', s === step);
  }

  var items = document.querySelectorAll('.step-nav-item');
  for (var i = 0; i < items.length; i++) {
    var sNum = parseInt(items[i].dataset.step);
    items[i].classList.remove('active', 'done');
    if (sNum < step) items[i].classList.add('done');
    if (sNum === step) items[i].classList.add('active');
  }
}

function advanceStep(step) {
  if (step > APP.maxStep) APP.maxStep = step;
  goToStep(step);
}

// ═══════════════════════════════════════════
//  TEMPLATE LOADING & RENDERING
// ═══════════════════════════════════════════
var _templatesLoaded = false;

async function loadTemplates() {
  if (_templatesLoaded) return;
  try {
    var data = await api('/api/templates');
    APP.templateTypes = data.types || [];
    APP.templates = data.templates || [];
    _templatesLoaded = true;
    renderTemplateStats();
    renderTemplateTypes();
  } catch(e) {
    setTimeout(function() {
      if (!_templatesLoaded) {
        api('/api/templates').then(function(data) {
          APP.templateTypes = data.types || [];
          APP.templates = data.templates || [];
          _templatesLoaded = true;
          renderTemplateStats();
          renderTemplateTypes();
        }).catch(function() {});
      }
    }, 2000);
  }
}

function renderTemplateTypes() {
  var grid = $('template-type-grid');
  if (!grid || !APP.templateTypes.length) {
    if (grid) grid.innerHTML = '<div class="empty">暂无模板类型，请检查服务是否启动</div>';
    return;
  }

  var html = '';
  for (var i = 0; i < APP.templateTypes.length; i++) {
    var t = APP.templateTypes[i];
    var names = (t.templates || []).slice(0, 3).map(function(tm) { return tm.name; }).join('、');
    var tags = (t.featured_tags || []).slice(0, 3);
    var tagHtml = '';
    for (var j = 0; j < tags.length; j++) {
      tagHtml += '<span class="type-chip">' + esc(tags[j]) + '</span>';
    }
    html +=
      '<div class="template-type-card" onclick="selectType(\'' + esc(t.id) + '\')" id="type-card-' + esc(t.id) + '">' +
        '<div class="type-icon">' + esc(iconGlyph(t.icon)) + '</div>' +
        '<div class="type-name">' + esc(t.name) + '</div>' +
        '<div class="type-desc">' + esc(t.templates.length) + ' 个模板可选，包含 ' + esc(names) + '</div>' +
        '<div class="type-chip-row">' + tagHtml + '</div>' +
        '<div class="type-count">' + esc(t.count) + ' 模板</div>' +
      '</div>';
  }
  grid.innerHTML = html;
}

function selectType(typeId) {
  APP.selectedType = typeId;
  APP.selectedTemplate = null;
  APP.selectedSkin = '';

  var cards = document.querySelectorAll('.template-type-card');
  for (var i = 0; i < cards.length; i++) { cards[i].classList.remove('selected'); }
  var card = $('type-card-' + typeId);
  if (card) card.classList.add('selected');
  resetTemplateDetail();
  var typeInfo = getTypeById(typeId);

  renderTemplates(typeId);
  $('template-section-title').textContent = '选择模板 — ' + (typeInfo ? typeInfo.name : '');
  $('template-section-subtitle').textContent = '这一类模板共有 ' + (typeInfo ? typeInfo.count : 0) + ' 个风格可选，先挑一个最接近你预期的页面气质。';
  advanceStep(2);
}

function renderTemplates(typeId) {
  var grid = $('template-grid');
  if (!grid) return;

  var filtered = APP.templates.filter(function(t) { return t.type === typeId; });
  if (!filtered.length) { grid.innerHTML = '<div class="empty">该类型暂无模板</div>'; return; }

  var html = '';
  for (var i = 0; i < filtered.length; i++) {
    var tmpl = filtered[i];
    var tagsHtml = '';
    for (var j = 0; j < Math.min((tmpl.tags || []).length, 4); j++) {
      tagsHtml += '<span class="tmpl-tag">' + esc(tmpl.tags[j]) + '</span>';
    }
    var suitableHtml = '';
    if (tmpl.suitable_for && tmpl.suitable_for.length) {
      suitableHtml = '适用：<span>' + tmpl.suitable_for.slice(0, 4).join('、') + '</span>';
    }
    var modeLabel = tmpl.separated_frontend ? '前后端分离' : '页面模板';

    html +=
      '<div class="template-card" onclick="selectTemplate(\'' + esc(tmpl.id) + '\')" id="tmpl-card-' + esc(tmpl.id) + '">' +
        '<div class="tmpl-preview">' +
          buildPreviewMarkup(tmpl) +
          '<div class="tmpl-preview-badge">' + esc(modeLabel) + '</div>' +
        '</div>' +
        '<div class="tmpl-body">' +
          '<div class="tmpl-topline">' +
            '<div class="tmpl-name">' + esc(tmpl.name) + '</div>' +
            '<div class="tmpl-icon-badge">' + esc(iconGlyph(tmpl.icon)) + '</div>' +
          '</div>' +
          '<div class="tmpl-desc">' + esc(tmpl.description) + '</div>' +
          '<div class="tmpl-tags">' + tagsHtml + '</div>' +
          '<div class="tmpl-meta-row">' +
            '<span>' + esc(tmpl.layout || 'default') + '</span>' +
            '<span>' + esc((tmpl.skins || []).length || 1) + ' 个主题</span>' +
          '</div>' +
          '<div class="tmpl-suitable">' + suitableHtml + '</div>' +
        '</div>' +
      '</div>';
  }
  grid.innerHTML = html;
  $('btn-confirm-template').disabled = true;
}

function selectTemplate(templateId) {
  APP.selectedTemplate = templateId;
  var cards = document.querySelectorAll('.template-card');
  for (var i = 0; i < cards.length; i++) { cards[i].classList.remove('selected'); }
  var card = $('tmpl-card-' + templateId);
  if (card) card.classList.add('selected');
  $('btn-confirm-template').disabled = false;
  renderTemplateDetail(templateId);
}

function renderSkinPicker(templateId) {
  var container = $('skin-picker');
  if (!container) return;
  var tmpl = getTemplateById(templateId);
  var skins = tmpl && tmpl.skins ? tmpl.skins : [];
  if (skins.length <= 1) { container.style.display = 'none'; return; }
  container.style.display = 'block';
  var html = '';
  for (var j = 0; j < skins.length; j++) {
    var s = skins[j];
    var icon = iconGlyph(s.icon);
    var active = (APP.selectedSkin ? APP.selectedSkin === s.id : j === 0);
    html += '<button class="skin-btn' + (active ? ' active' : '') + '" data-skin="' + esc(s.id) + '" onclick="selectSkin(\'' + esc(s.id) + '\')">' +
      '<span class="skin-btn-icon">' + esc(icon) + '</span>' +
      '<span class="skin-btn-text"><strong>' + esc(s.name) + '</strong>' +
      (s.description ? '<em>' + esc(s.description) + '</em>' : '') +
      '</span>' +
      '</button>';
  }
  container.innerHTML = html;
  if (!APP.selectedSkin || !skins.some(function(item) { return item.id === APP.selectedSkin; })) {
    APP.selectedSkin = skins[0] ? skins[0].id : '';
  }
}

function selectSkin(skinId) {
  APP.selectedSkin = skinId;
  var btns = document.querySelectorAll('#skin-picker .skin-btn');
  for (var i = 0; i < btns.length; i++) { btns[i].classList.remove('active'); }
  var btn = document.querySelector('#skin-picker .skin-btn[data-skin="' + esc(skinId) + '"]');
  if (btn) btn.classList.add('active');
}

function confirmTemplate() {
  if (!APP.selectedTemplate) return;
  var tmpl = getTemplateById(APP.selectedTemplate);
  if (!tmpl) return;
  var selectedSkin = null;
  for (var i = 0; i < (tmpl.skins || []).length; i++) {
    if (tmpl.skins[i].id === APP.selectedSkin) { selectedSkin = tmpl.skins[i]; break; }
  }

  $('sel-tmpl-icon').textContent = iconGlyph(tmpl.icon);
  $('sel-tmpl-name').textContent = tmpl.name;
  $('sel-tmpl-type').textContent = tmpl.type_name || '';
  if ($('sel-tmpl-skin')) {
    if (selectedSkin) {
      $('sel-tmpl-skin').style.display = 'inline-flex';
      $('sel-tmpl-skin').textContent = '主题：' + selectedSkin.name;
    } else {
      $('sel-tmpl-skin').style.display = 'none';
      $('sel-tmpl-skin').textContent = '';
    }
  }
  $('selected-template-info').style.display = 'flex';
  $('plan-area').style.display = 'none';
  $('gen-btn').disabled = true;
  $('plan-btn').disabled = false;
  $('plan-btn').textContent = '🧠 分析需求，生成智能体计划';

  advanceStep(3);
}

// ═══════════════════════════════════════════
//  AGENT LIBRARY RENDERING
// ═══════════════════════════════════════════
function renderAgentLibrary(cat) {
  cat = cat || 'all';
  var grid = $('agent-lib-grid');
  if (!grid) return;
  var filtered = cat === 'all' ? AGENT_DATA : AGENT_DATA.filter(function(a) { return a.cat === cat; });
  var html = '';
  for (var i = 0; i < filtered.length; i++) {
    var a = filtered[i];
    html +=
      '<div class="agent-lib-card">' +
        '<div class="lib-icon">' + esc(a.emoji) + '</div>' +
        '<div class="lib-name">' + esc(a.name) + '</div>' +
        '<div class="lib-desc">' + esc(a.desc) + '</div>' +
        '<span class="lib-tag tag-' + a.cat + '">' + (CAT_LABELS[a.cat] || a.cat) + '</span>' +
      '</div>';
  }
  grid.innerHTML = html;
}

document.addEventListener('click', function(e) {
  if (e.target.classList.contains('cat-tab')) {
    var tabs = document.querySelectorAll('.cat-tab');
    for (var i = 0; i < tabs.length; i++) { tabs[i].classList.remove('active'); }
    e.target.classList.add('active');
    renderAgentLibrary(e.target.dataset.cat);
  }
});

// ═══════════════════════════════════════════
//  LOGIN / LOGOUT
// ═══════════════════════════════════════════
async function checkLLMStatus() {
  try {
    var userId = APP.user ? APP.user.id : '';
    var r = await api('/api/health?userId=' + encodeURIComponent(userId));
    var warn = $('llm-warning');
    if (warn) {
      if (r.llmAvailable) {
        warn.style.display = 'none';
      } else {
        warn.style.display = 'block';
        warn.innerHTML = '⚠️ 大模型未配置 — ' + esc(r.llmError || '请在配置中心设置 API Key') +
          ' <a href="#" onclick="switchPage(\'config\');return false">前往配置</a>';
      }
    }
  } catch(e) {}
}

function doLogout() {
  APP.user = null; APP.plan = null; APP._configLoaded = false; APP._agentsRendered = false;
  APP.selectedType = null; APP.selectedTemplate = null;
  APP.currentStep = 1; APP.maxStep = 1;
  _templatesLoaded = false;
  localStorage.removeItem('draco_user');
  window.location.href = 'login.html';
}

// ═══════════════════════════════════════════
//  CONFIG
// ═══════════════════════════════════════════
async function loadConfig() {
  try {
    var userId = APP.user ? APP.user.id : '';
    var cfg = await api('/api/llm-config?userId=' + encodeURIComponent(userId));
    var ex = cfg.executor || {};
    $('cfg-base-url').value = ex.base_url || '';
    $('cfg-model').value = ex.model || '';
    $('cfg-api-key').value = '';
    $('cfg-api-key').placeholder = (ex.api_key && ex.api_key.indexOf('****') !== -1) ? '(已保存，留空则不修改)' : 'sk-...';
    $('cfg-max-tokens').value = ex.max_tokens || 4096;
    $('cfg-temperature').value = ex.temperature || 0.3;
    $('cfg-timeout').value = ex.timeout || 120;
    APP._configLoaded = true;
  } catch(e) {}
}

async function saveConfig() {
  var body = {
    userId: APP.user ? APP.user.id : '',
    base_url: $('cfg-base-url').value.trim(),
    model: $('cfg-model').value.trim(),
    api_key: $('cfg-api-key').value.trim(),
    max_tokens: parseInt($('cfg-max-tokens').value) || 4096,
    temperature: parseFloat($('cfg-temperature').value) || 0.3,
    timeout: parseInt($('cfg-timeout').value) || 120,
  };
  try {
    var r = await api('/api/llm-config', body);
    if (r.error) { $('cfg-status').textContent = '❌ ' + r.error; $('cfg-status').style.color = '#e74c3c'; return; }
    $('cfg-status').textContent = '✅ 已保存（实时生效）';
    $('cfg-status').style.color = '#2ecc71';
    setTimeout(function(){ $('cfg-status').textContent = ''; }, 3000);
  } catch(e) { $('cfg-status').textContent = '❌ 保存失败'; $('cfg-status').style.color = '#e74c3c'; }
}

async function testConfig() {
  $('cfg-status').textContent = '⏳ 测试连接中...';
  $('cfg-status').style.color = '#f39c12';
  var body = { type: 'executor', api_key: $('cfg-api-key').value.trim(), base_url: $('cfg-base-url').value.trim(), model: $('cfg-model').value.trim() };
  var r = await api('/api/llm-test', body);
  if (r.ok) { $('cfg-status').textContent = '✅ 连接成功！'; $('cfg-status').style.color = '#2ecc71'; }
  else { $('cfg-status').textContent = '❌ 失败: ' + esc(r.error || '请检查配置'); $('cfg-status').style.color = '#e74c3c'; }
}

// ═══════════════════════════════════════════
//  PLAN
// ═══════════════════════════════════════════
async function doPlan() {
  var goal = $('project-goal').value.trim();
  if (!goal) { alert('请先描述你的项目需求'); return; }
  if (!APP.selectedTemplate) { alert('请先选择模板'); goToStep(2); return; }

  var btn = $('plan-btn');
  btn.disabled = true;
  btn.textContent = '⏳ 分析中...';
  $('gen-btn').disabled = true;
  $('gen-btn').textContent = '🚀 启动智能体，开始生成';
  $('plan-area').style.display = 'none';

  try {
    var r = await api('/api/plan', { goal: goal, userId: APP.user ? APP.user.id : '', template_id: APP.selectedTemplate, skin_id: APP.selectedSkin || '' });
    if (r.error) { alert('分析失败: ' + r.error); btn.disabled = false; btn.textContent = '🧠 分析需求，生成智能体计划'; return; }
    APP.plan = r;
    renderPlanCards(r);
    btn.textContent = '✅ 分析完成';
  } catch(e) { alert('连接失败: ' + e.message); btn.disabled = false; btn.textContent = '🧠 分析需求，生成智能体计划'; }
}

function renderPlanCards(plan) {
  $('plan-area').style.display = 'block';
  $('gen-btn').disabled = false;

  var routeCount = Object.keys(plan.project_config.routes || {}).length;
  var modelCount = Object.keys(plan.project_config.models || {}).length;
  var sourceLabel = plan.plan_source === 'deepseek' ? 'DeepSeek' : '内置分析';
  var templateLabel = plan.template_context ? (' | 模板: ' + esc(plan.template_context.name)) : '';

  $('plan-summary').innerHTML =
    '<p>✅ <strong>' + sourceLabel + '</strong>分析完成' + templateLabel + '</p>' +
    '<p style="font-size:13px;color:var(--text-dim)">项目: <strong>' + esc(plan.project_name) + '</strong> — ' + modelCount + '个模型，' + routeCount + '条路由</p>' +
    (plan.project_summary ? '<p style="font-size:12px;color:var(--text-dim)">' + esc(plan.project_summary) + '</p>' : '');

  var grid = $('agents-grid');
  grid.innerHTML = '';
  APP.agentCards = {};
  APP.totalAgents = 0;

  for (var i = 0; i < AGENT_DATA.length; i++) {
    var a = AGENT_DATA[i];
    var card = document.createElement('div');
    card.className = 'agent-card waiting';
    card.id = 'agent-card-' + a.key;
    card.innerHTML =
      '<div class="agent-icon">' + esc(a.emoji) + '</div>' +
      '<div class="agent-name">' + esc(a.name) + '</div>' +
      '<div class="agent-desc">' + esc(a.desc) + '</div>' +
      '<div style="margin-top:6px"><span class="agent-status-dot"></span><span style="font-size:11px">等待中</span></div>';
    grid.appendChild(card);
    APP.agentCards[a.key] = a;
    APP.totalAgents++;
  }

  // advanceStep(4) 移到 doGenerate() — 留在 step-3 让用户看到分析结果后再点"启动智能体"
}

// ═══════════════════════════════════════════
//  AGENT STATUS HELPERS
// ═══════════════════════════════════════════
function setAgentStatus(key, status, extra) {
  var card = $('agent-card-' + key);
  if (!card) return;
  card.className = 'agent-card ' + status;
  var info = card.querySelector('div:last-child');
  if (!info) return;
  var dot = '<span class="agent-status-dot"></span><span style="font-size:11px">等待中</span>';
  if (status === 'running') dot = '<span class="agent-status-dot"></span><span style="font-size:11px;color:#f39c12">⚡ 工作中...</span>';
  else if (status === 'done') dot = '<span class="agent-status-dot"></span><span style="font-size:11px;color:#2ecc71">✅ ' + (extra||'完成') + '</span>';
  else if (status === 'error') dot = '<span class="agent-status-dot"></span><span style="font-size:11px;color:#e74c3c">❌ 失败</span>';
  info.innerHTML = dot;
}

function resetAllAgents() {
  for (var key in APP.agentCards) { setAgentStatus(key, 'waiting'); }
}

// ═══════════════════════════════════════════
//  GENERATE: SSE Stream
// ═══════════════════════════════════════════
async function doGenerate() {
  if (!APP.plan || !APP.plan.plan_id) { alert('请先生成智能体计划'); return; }

  advanceStep(4);

  $('gen-btn').disabled = true;
  $('gen-btn').textContent = '⏳ 执行中...';
  var prog = $('gen-progress');
  if (prog) prog.style.display = 'block';
  var fill = $('gen-progress-fill');
  if (fill) fill.style.width = '0%';
  var text = $('gen-progress-text');
  if (text) text.textContent = '智能体准备中...';
  var secOut = $('sec-output');
  if (secOut) secOut.style.display = 'none';
  resetAllAgents();

  var url = API_BASE + '/api/generate/stream?plan_id=' + APP.plan.plan_id +
            '&goal=' + encodeURIComponent($('project-goal').value.trim()) +
            '&userId=' + (APP.user ? APP.user.id : '');
  var eventSource = new EventSource(url);
  var completedCount = 0;

  eventSource.onmessage = function(e) {
    var event = JSON.parse(e.data);
    var progText = $('gen-progress-text');
    var progFill = $('gen-progress-fill');

    if (event.type === 'agent_running' || (event.type === 'agent_update' && event.status === 'running')) {
      setAgentStatus(event.key, 'running');
      if (progText) progText.textContent = (event.name || event.key) + ' 正在工作...';
      if (progFill) progFill.style.width = Math.max(5, completedCount / APP.totalAgents * 100) + '%';
    } else if (event.type === 'agent_done' || (event.type === 'agent_update' && event.status === 'done')) {
      var srcLabel = '';
      if (event.result && event.result.source === 'coder+llm') srcLabel = ' 🧠LLM';
      else if (event.result && event.result.source === 'tool') srcLabel = ' 🔧';
      setAgentStatus(event.key, 'done', (event.elapsed||'') + 's' + srcLabel);
      completedCount++;
      if (progFill) progFill.style.width = Math.round(completedCount / APP.totalAgents * 100) + '%';
      if (progText) progText.textContent = '已完成 ' + completedCount + '/' + APP.totalAgents + ' 个智能体';
    } else if (event.type === 'agent_error' || (event.type === 'agent_update' && event.status === 'error')) {
      setAgentStatus(event.key, 'error');
      completedCount++;
    } else if (event.type === 'verify_start') {
      if (progText) progText.textContent = '🔍 沙箱验证中...';
    } else if (event.type === 'integration_test_start') {
      if (progText) progText.textContent = '🌐 集成测试中...';
    } else if (event.type === 'integration_test_done') {
      if (progText) progText.textContent = event.passed ? '✅ 集成测试全部通过 (' + event.route_count + '条路由)' : '⚠️ 项目已生成';
    } else if (event.type === 'complete') {
      eventSource.close();
      if (progFill) progFill.style.width = '100%';
      if (progText) progText.textContent = '✅ 全部完成！项目生成完毕';
      $('gen-btn').disabled = false;
      $('gen-btn').textContent = '🚀 启动智能体，开始生成';
      $('plan-btn').disabled = false;
      $('plan-btn').textContent = '🧠 分析需求，生成智能体计划';
      renderOutput(event.manifest);
      advanceStep(5);
    } else if (event.type === 'error') {
      eventSource.close();
      $('output-area').innerHTML = '<div class="empty">❌ 生成失败: ' + esc(event.error || '未知错误') + '</div>';
      $('gen-btn').disabled = false;
      $('gen-btn').textContent = '🚀 启动智能体，开始生成';
    }
  };

  eventSource.onerror = function(e) {
    if (eventSource.readyState === EventSource.CLOSED) { /* stream ended */ }
  };
}

// ═══════════════════════════════════════════
//  OUTPUT RENDERING
// ═══════════════════════════════════════════
function renderOutput(manifest) {
  var secOut = $('sec-output');
  if (secOut) secOut.style.display = 'block';
  var agg = manifest.aggregation || {};
  APP.projectId = manifest.project_id || null;
  APP.lastWorkspace = manifest.workspace || '';

  var downloadBtn = '';
  if (APP.lastWorkspace) {
    downloadBtn = '<button class="btn btn-success" onclick="downloadProject()">📥 下载项目 ZIP</button>';
  }

  var html = '<div style="margin-bottom:16px">' + downloadBtn + '</div>';
  html += '<h4>📊 生成统计</h4>';
  html += '<p style="font-size:13px;color:var(--text-dim)">智能体: ' + APP.totalAgents + ' 个完成 | 文件: ' + (agg.actual_files_count||agg.files_total||0) + ' 个</p>';

  html += '<h4 style="margin-top:12px">📁 项目文件</h4><div class="file-list">';
  var files = agg.actual_files || agg.files || [];
  if (files.length === 0) { html += '(暂无文件)\n'; }
  else { for (var i = 0; i < files.length; i++) { html += '📄 ' + esc(typeof files[i] === 'string' ? files[i] : files[i].path) + '\n'; } }
  html += '</div>';

  var healLog = manifest.heal_log || [];
  if (healLog.length > 0) {
    html += '<div style="margin-top:12px;padding:12px;background:rgba(46,204,113,0.08);border:1px solid rgba(46,204,113,0.3);border-radius:8px;font-size:13px;color:#2ecc71">✅ 沙箱验证完成</div>';
  }

  var agentTrace = manifest.agent_trace || [];
  var toolCount = 0, llmCount = 0;
  for (var i = 0; i < agentTrace.length; i++) {
    var src = (agentTrace[i].result && agentTrace[i].result.source) || 'unknown';
    if (src === 'coder+llm' || src === 'llm') llmCount++;
    else if (src === 'tool' || src === 'template') toolCount++;
  }
  html += '<div style="margin-top:12px;padding:12px;background:rgba(46,204,113,0.08);border:1px solid rgba(46,204,113,0.3);border-radius:8px;font-size:13px;color:#2ecc71">✅ <strong>' + toolCount + '个工具</strong>（确定性）+ <strong>' + llmCount + '次LLM</strong></div>';

  $('output-area').innerHTML = html;
}

function downloadProject() {
  var ws = APP.lastWorkspace;
  if (!ws) { alert('未找到项目工作目录'); return; }
  if (APP.projectId) window.open(API_BASE + '/api/project/' + APP.projectId + '/download', '_blank');
  else window.open(API_BASE + '/api/download?workspace=' + encodeURIComponent(ws), '_blank');
}

// ═══════════════════════════════════════════
//  INIT
// ═══════════════════════════════════════════
(function() {
  if (!checkAuth()) return;
  $('user-area').innerHTML =
    '<div class="user-info"><span>👤</span><span>' + esc(APP.user.displayName || APP.user.username) + '</span></div>' +
    '<button class="logout-btn" onclick="doLogout()">退出登录</button>';
  setupSidebar();
  switchPage('workshop');
  goToStep(1);
  APP.maxStep = 1;
  checkLLMStatus();
  loadTemplates();
})();
