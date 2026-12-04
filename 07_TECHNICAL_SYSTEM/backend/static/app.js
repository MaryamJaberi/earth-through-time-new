/* ============================================================================
   Global Narrative Atlas — Beta v1.1 Application Controller
   Wires ALL 8 Subsystems: Archive + Dossier, Map, Force Graph, Dual Timeline,
   Comparative Explorer, 4 Encyclopedias (03-06), Coverage Dashboard & 9-State CMS.
   ============================================================================ */

const API = '/api/v1';
let _taxonomy = null;
let _currentTab = 'archive';
let _currentEncSub = 'religions';
let _currentGovSub = 'coverage';

window.atlasHeaders = function() {
  return {
    'Content-Type': 'application/json',
    'X-Atlas-Role': document.getElementById('role-select').value,
    'X-Atlas-User': 'beta_operator'
  };
};

// Shared Tooltip Helpers
const _tipEl = document.getElementById('viz-tooltip');
window.showTooltip = function(e, html) {
  _tipEl.innerHTML = html;
  _tipEl.classList.remove('hidden');
  window.moveTooltip(e);
};
window.moveTooltip = function(e) {
  let x = e.clientX + 14, y = e.clientY + 14;
  if (x + _tipEl.offsetWidth > window.innerWidth - 10) x = e.clientX - _tipEl.offsetWidth - 14;
  if (y + _tipEl.offsetHeight > window.innerHeight - 10) y = e.clientY - _tipEl.offsetHeight - 14;
  _tipEl.style.left = Math.max(8, x) + 'px';
  _tipEl.style.top = Math.max(8, y) + 'px';
};
window.hideTooltip = function() { _tipEl.classList.add('hidden'); };

function toggleTheme() {
  const isLight = document.body.classList.toggle('theme-parchment');
  document.getElementById('theme-toggle').textContent = isLight ? 'تم شب (Obsidian)' : 'تم کاغذ کهن';
  if (_currentTab === 'graph' && typeof drawGraphCanvas === 'function') drawGraphCanvas();
}

function showTab(name, btn) {
  _currentTab = name;
  window.hideTooltip();
  ['archive', 'map', 'graph', 'timeline', 'compare', 'encyclopedias', 'governance'].forEach(t => {
    document.getElementById('tab-' + t).classList.toggle('hidden', t !== name);
  });
  document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active');
  else {
    const match = document.querySelector(`.nav-btn[data-tab="${name}"]`);
    if (match) match.classList.add('active');
  }

  if (name === 'map') renderWorldMap();
  if (name === 'graph') loadForceGraph();
  if (name === 'timeline') loadDualTimeline();
  if (name === 'compare') runCompare();
  if (name === 'encyclopedias') loadEncyclopedia(_currentEncSub);
  if (name === 'governance') refreshGovSub();
}

function onRoleChange() {
  if (_currentTab === 'archive') runFacetedSearch();
  if (_currentTab === 'map') renderWorldMap(true);
  if (_currentTab === 'graph') loadForceGraph();
  if (_currentTab === 'timeline') loadDualTimeline();
  if (_currentTab === 'compare') runCompare();
  if (_currentTab === 'encyclopedias') loadEncyclopedia(_currentEncSub);
  if (_currentTab === 'governance') refreshGovSub();
}

async function initApp() {
  _taxonomy = await (await fetch(API + '/taxonomy')).json();
  const fams = await (await fetch(API + '/families')).json();
  const motifs = await (await fetch(API + '/catalog/motifs')).json();

  // Populate Family selects across Archive, Map, Timeline
  ['f-family', 'map-family', 'tl-family'].forEach(id => {
    const sel = document.getElementById(id);
    if (!sel) return;
    (fams.items || []).forEach(f => {
      sel.innerHTML += `<option value="${f.code}">${f.code}: ${f.title_en} (${f.variant_count})</option>`;
    });
  });

  // Populate 12 Region selects across Archive, Map, Timeline
  ['f-region', 'map-region', 'tl-region'].forEach(id => {
    const sel = document.getElementById(id);
    if (!sel) return;
    _taxonomy.geographic_cultural_hierarchy.regions.forEach(r => {
      sel.innerHTML += `<option value="${r.code}">${r.code}: ${r.label_fa}</option>`;
    });
  });

  const motSel = document.getElementById('f-motif');
  (motifs.items || []).forEach(m => {
    motSel.innerHTML += `<option value="${m.code}">${m.code}: ${m.label_fa || m.label_en}</option>`;
  });

  await runFacetedSearch();
}

// ============================================================================
// 1. ARCHIVE, 8-SCENARIO SEARCH & FULL VARIANT DOSSIER MODAL (Subsystem 01)
// ============================================================================
function renderVariantCards(items, metaText) {
  document.getElementById('search-meta').textContent = metaText;
  const box = document.getElementById('variant-list');
  if (!items.length) {
    box.innerHTML = '<div class="card">هیچ روایتی با این فیلتر یافت نشد.</div>';
    return;
  }
  box.innerHTML = items.map(v => `
    <div class="card card-clickable" onclick="window.openDossier('${v.code}')">
      <div class="row-between" style="margin-bottom:6px;">
        <span class="mono badge badge-primary">${v.code} • ${v.family_code}</span>
        <div class="row" style="gap:4px;">
          <span class="badge badge-gold">Grade ${v.evidence_grade}</span>
          <span class="badge">${v.text_completeness}</span>
          <span class="badge">${v.research_status}</span>
        </div>
      </div>
      <div style="font-weight:800; font-size:14px;">${v.title_en}</div>
      ${v.local_title ? `<div style="color:var(--lapis); font-size:12px; margin-top:2px;">${v.local_title}</div>` : ''}
      <div class="muted" style="font-size:11.5px; margin:4px 0;">
        ${v.community_name || '—'} (${v.region_name_fa || v.region_code || ''}) • اعتقاد: <span class="mono">${v.belief_code || '—'}</span> • دسترسی: ${v.access_level}
        ${v.semantic_score ? ` • <strong style="color:var(--primary)">شباهت معنایی: ${(v.semantic_score * 100).toFixed(1)}%</strong>` : ''}
      </div>
      <p style="margin:6px 0; font-size:12.5px;">${v.summary_en}</p>
      ${v.reconstruction_banner ? `<div class="banner-danger">⚠ ${v.reconstruction_banner}</div>` : ''}
      ${v.access_notice ? `<div class="banner-warn">🔒 ${v.access_notice}</div>` : ''}
      ${v.cultural_notice ? `<div class="banner-warn">✦ ${v.cultural_notice}</div>` : ''}
      <div class="row" style="margin-top:8px;">
        ${(v.motifs || []).map(m => `<span class="badge mono">${m.code}${m.thompson ? ' [' + m.thompson + ']' : ''}</span>`).join('')}
      </div>
      <div class="row-between" style="margin-top:8px; padding-top:6px; border-top:1px solid var(--border); font-size:11px;">
        <span class="muted">منبع: ${(v.sources || []).map(s => `${s.source_code} (${s.page_folio_section})`).join(' | ') || '—'}</span>
        <span style="color:var(--primary); font-weight:700;">پرونده کامل ◂</span>
      </div>
    </div>
  `).join('');
}

async function runFacetedSearch() {
  const qs = new URLSearchParams();
  const map = {
    q: 'q-input', family: 'f-family', region: 'f-region',
    motif: 'f-motif', completeness: 'f-completeness'
  };
  Object.entries(map).forEach(([k, id]) => {
    const val = document.getElementById(id).value.trim();
    if (val) qs.set(k, val);
  });
  const res = await (await fetch(API + '/variants?' + qs.toString(), { headers: window.atlasHeaders() })).json();
  renderVariantCards(res.items || [], `نمایش ${res.count} روایت (نقش فعال: ${res.role}) — برای جزئیات کامل روی هر کارت کلیک کنید.`);
}

async function presetQuery(obj) {
  const qs = new URLSearchParams(obj);
  const res = await (await fetch(API + '/variants?' + qs.toString(), { headers: window.atlasHeaders() })).json();
  renderVariantCards(res.items || [], `نتیجه سناریو: ${res.count} روایت (نقش فعال: ${res.role})`);
}

async function runSemanticSearch() {
  const q = document.getElementById('q-input').value.trim() || 'underworld taboo look back wife';
  const res = await (await fetch(API + '/search/semantic?q=' + encodeURIComponent(q), { headers: window.atlasHeaders() })).json();
  renderVariantCards(res.items || [], `جستجوی معنایی برای «${q}»: ${res.count} کاندید (توجه: شباهت معنایی اثبات خویشاوندی تاریخی نیست)`);
}

window.openDossier = async function(code) {
  window.hideTooltip();
  const resp = await fetch(API + '/variants/' + encodeURIComponent(code), { headers: window.atlasHeaders() });
  const v = await resp.json();
  if (!resp.ok) {
    alert(`خطای دسترسی (${resp.status}): ${v.detail}`);
    return;
  }

  // Fetch sibling variants in the same Narrative Family for instant switching
  const sibRes = await (await fetch(API + '/variants?family=' + encodeURIComponent(v.family_code), { headers: window.atlasHeaders() })).json();
  const siblings = sibRes.items || [];

  document.getElementById('dossier-header').innerHTML = `
    <div class="row" style="margin-bottom:4px;">
      <span class="mono badge badge-primary">${v.code}</span>
      <span class="mono badge">${v.family_code}</span>
      <span class="badge badge-gold">Grade ${v.evidence_grade}</span>
      <span class="badge">${v.text_completeness}</span>
      <span class="badge">${v.research_status}</span>
    </div>
    <h2 style="margin:0; font-size:17px;">${v.title_en}</h2>
    ${v.local_title ? `<div style="color:var(--lapis); font-size:13px;">${v.local_title}</div>` : ''}
  `;

  document.getElementById('dossier-body').innerHTML = `
    ${v.reconstruction_banner ? `<div class="banner-danger" style="margin-bottom:10px;">⚠ ${v.reconstruction_banner}</div>` : ''}
    ${v.access_notice ? `<div class="banner-warn" style="margin-bottom:10px;">🔒 ${v.access_notice}</div>` : ''}
    ${v.cultural_notice ? `<div class="banner-warn" style="margin-bottom:10px;">✦ ${v.cultural_notice}</div>` : ''}

    <!-- Quick Actions & Sibling Switcher -->
    <div class="row-between card-subtle" style="margin-bottom:12px;">
      <div class="row">
        <span class="muted" style="font-size:11.5px;">سایر نسخه‌های این خانواده (${siblings.length}):</span>
        ${siblings.map(s => `
          <button class="btn-sec mono" style="padding:3px 7px; font-size:11px; ${s.code === v.code ? 'border-color:var(--primary); color:var(--primary);' : ''}" onclick="window.openDossier('${s.code}')">
            ${s.code} (${s.region_code})
          </button>
        `).join('')}
      </div>
      <div class="row">
        <button class="btn-sec" onclick="closeDossier(); showTab('graph'); jumpGraph('${v.code}');">مشاهده در گراف دانش</button>
        ${siblings.length >= 2 ? `<button class="btn" onclick="closeDossier(); showTab('compare'); setCompare('${siblings.slice(0, 3).map(x => x.code).join(',')}');">مقایسه با نسخه‌های هم‌خانواده</button>` : ''}
      </div>
    </div>

    <!-- Summary & Protected Text -->
    <div class="grid-2" style="margin-bottom:12px;">
      <div class="card-subtle">
        <h4 style="margin:0 0 6px;">خلاصه مستند (Canonical Summary EN)</h4>
        <p style="margin:0;">${v.summary_en}</p>
        ${v.documentation_status_note ? `<div class="muted" style="margin-top:8px; font-size:11.5px;"><strong>یادداشت وضعیت مستندات:</strong> ${v.documentation_status_note}</div>` : ''}
      </div>
      <div class="card-subtle">
        <h4 style="margin:0 0 6px;">شناسنامه فرهنگی، دینی و ۴ شاخص اطمینان</h4>
        <div style="display:grid; gap:4px; font-size:12px;">
          <div><strong>جامعه / قوم:</strong> ${v.community_name || '—'} (${v.community_endonym || '—'})</div>
          <div><strong>حوزه تمدنی و منطقه:</strong> ${v.cultural_sphere || '—'} • ${v.region_name_fa || v.region_code || '—'}</div>
          <div><strong>سنت دینی و جایگاه اعتقادی:</strong> <span class="mono">${v.religion_code || '—'}</span> • <span class="mono">${v.belief_code || '—'}</span></div>
          <div><strong>اطمینان منبع / فرهنگی / زمانی:</strong>
            <span class="badge">${v.source_confidence}</span>
            <span class="badge">${v.cultural_confidence}</span>
            <span class="badge">${v.chronological_confidence}</span>
          </div>
          <div><strong>وضعیت دسترسی و رضایت:</strong> ${v.access_level} • رضایت جامعه: ${v.community_consent}</div>
        </div>
      </div>
    </div>

    <!-- 7-Layer Chronology Strip -->
    <div class="card-subtle" style="margin-bottom:12px;">
      <h4 style="margin:0 0 6px;">لایه‌های مستقل زمانی (بدون خلط پیدایش با کتابت)</h4>
      <div class="row" style="gap:10px; font-size:11.5px;">
        <span class="badge badge-gold">پیدایش احتمالی: <span class="mono">${fmtYear(v.origin_lo)} .. ${fmtYear(v.origin_hi)}</span></span>
        ${v.oral_comp_lo !== null ? `<span class="badge badge-gold">سرایش شفاهی کهن (v1.1): <span class="mono">${fmtYear(v.oral_comp_lo)} .. ${fmtYear(v.oral_comp_hi)}</span></span>` : ''}
        <span class="badge badge-primary">نخستین کتابت: <span class="mono">${fmtYear(v.written_lo)} .. ${fmtYear(v.written_hi)}</span></span>
        ${v.oral_doc_lo !== null ? `<span class="badge">ثبت میدانی شفاهی: <span class="mono">${fmtYear(v.oral_doc_lo)} .. ${fmtYear(v.oral_doc_hi)}</span></span>` : ''}
        <span class="badge badge-lapis">نسخه خطی موجود: <span class="mono">${fmtYear(v.ms_lo)} .. ${fmtYear(v.ms_hi)}</span></span>
      </div>
    </div>

    <!-- Events, Characters, Motifs, Sources -->
    <div class="grid-2" style="margin-bottom:12px;">
      <div class="card-subtle">
        <h4 style="margin:0 0 6px;">موتیف‌ها (${(v.motifs || []).length}) و شخصیت‌ها (${(v.characters || []).length})</h4>
        <div class="row" style="margin-bottom:8px;">
          ${(v.motifs || []).map(m => `<span class="badge badge-gold mono">${m.code}: ${m.label_fa || m.label_en}${m.thompson ? ' [' + m.thompson + ']' : ''}</span>`).join('') || '<span class="muted">ثبت نشده</span>'}
        </div>
        <div class="row">
          ${(v.characters || []).map(c => `<span class="badge badge-lapis">${c.name_en} (${c.native_name || c.category})</span>`).join('') || '<span class="muted">ثبت نشده</span>'}
        </div>
        ${(v.events || []).length ? `
          <h4 style="margin:10px 0 6px;">توالی رویدادها (EVT + Propp)</h4>
          <ol style="margin:0; padding-right:18px; font-size:11.5px;">
            ${v.events.map(ev => `<li><span class="mono badge">${ev.event_type_code}</span> ${ev.propp_function_code ? `<span class="mono badge badge-gold">${ev.propp_function_code}</span>` : ''} ${ev.description_en}</li>`).join('')}
          </ol>
        ` : ''}
      </div>
      <div class="card-subtle">
        <h4 style="margin:0 0 6px;">منابع و استناد دقیق صفحه/لوح (${(v.sources || []).length})</h4>
        ${(v.sources || []).map(s => `
          <div style="border-bottom:1px solid var(--border); padding:5px 0; font-size:11.5px;">
            <strong class="mono">${s.source_code}</strong> • ${s.title_en}<br/>
            <span class="muted">محل دقیق: <strong>${s.page_folio_section}</strong> • مخزن: ${s.repository_name || '—'} (${s.shelfmark_archive_id || '—'})</span><br/>
            <span class="muted">کپی‌رایت متن: ${s.original_text_copyright} • ترجمه: ${s.translation_copyright}</span>
          </div>
        `).join('') || '<span class="muted">منبعی ثبت نشده</span>'}
      </div>
    </div>

    <!-- Divergences & Hypotheses -->
    ${((v.divergences || []).length || (v.hypotheses || []).length) ? `
      <div class="grid-2">
        <div class="card-subtle">
          <h4 style="margin:0 0 6px;">اختلاف روایات ثبت‌شده (${(v.divergences || []).length})</h4>
          ${(v.divergences || []).map(d => `
            <div style="margin-bottom:6px; font-size:11.5px;">
              <span class="badge badge-gold">${d.axis}</span> <strong>${d.summary_en}</strong>
              <div class="muted">${d.variant_a}: ${d.a_detail}</div>
              <div class="muted">${d.variant_b}: ${d.b_detail}</div>
            </div>
          `).join('') || '<span class="muted">—</span>'}
        </div>
        <div class="card-subtle">
          <h4 style="margin:0 0 6px;">فرضیه‌های تطبیقی مرتبط (${(v.hypotheses || []).length})</h4>
          ${(v.hypotheses || []).map(h => `
            <div style="margin-bottom:8px; font-size:11.5px;">
              <span class="mono badge badge-ruby">${h.code}</span> <span class="badge badge-gold">${h.origin_model} (${h.confidence})</span>
              <div>${h.statement}</div>
              <div style="color:var(--success);">✓ مؤید: ${h.supporting_evidence}</div>
              <div style="color:var(--ruby);">✕ مخالف: ${h.contradicting_evidence || '—'}</div>
            </div>
          `).join('') || '<span class="muted">—</span>'}
        </div>
      </div>
    ` : ''}
  `;

  document.getElementById('dossier-modal').classList.remove('hidden');
};

function closeDossier() {
  document.getElementById('dossier-modal').classList.add('hidden');
}

// ============================================================================
// 2. COMPARATIVE STORY EXPLORER (Subsystem 07 & 08.4)
// ============================================================================
function setCompare(codes) {
  document.getElementById('cmp-codes').value = codes;
  runCompare();
}

async function runCompare() {
  const codes = document.getElementById('cmp-codes').value;
  const res = await (await fetch(API + '/compare?codes=' + encodeURIComponent(codes), { headers: window.atlasHeaders() })).json();
  const out = document.getElementById('compare-output');
  if (res.detail) { out.innerHTML = `<div class="card">${res.detail}</div>`; return; }

  const vars = res.variants || [];
  const allMotifs = res.all_motifs || [];

  out.innerHTML = `
    <div class="card" style="margin-bottom:12px;">
      <div class="row-between" style="margin-bottom:8px;">
        <h3 style="margin:0;">ماتریس تطبیقی کنارهم (${res.compared_codes.join(' ↔ ')})</h3>
        <span class="badge badge-primary">موتیف مشترک: ${res.shared_motifs.join(', ') || 'ندارد'}</span>
      </div>
      <div style="overflow-x:auto;">
        <table>
          <tr>
            <th>بُعد مقایسه</th>
            ${vars.map(v => `<th><span class="mono" style="color:var(--primary); cursor:pointer;" onclick="window.openDossier('${v.code}')">${v.code}</span><br/>${v.community_name || '—'}</th>`).join('')}
          </tr>
          <tr><td><strong>عنوان</strong></td>${vars.map(v => `<td><strong>${v.title_en}</strong><br/><span class="muted">${v.local_title || ''}</span></td>`).join('')}</tr>
          <tr><td><strong>منطقه / دین / اعتقاد</strong></td>${vars.map(v => `<td>${v.region_name_fa || v.region_code}<br/><span class="mono">${v.religion_code} / ${v.belief_code}</span></td>`).join('')}</tr>
          <tr><td><strong>پیدایش احتمالی</strong></td>${vars.map(v => `<td class="mono">${fmtYear(v.origin_lo)} .. ${fmtYear(v.origin_hi)}</td>`).join('')}</tr>
          <tr><td><strong>سرایش شفاهی کهن</strong></td>${vars.map(v => `<td class="mono">${v.oral_comp_lo !== null ? fmtYear(v.oral_comp_lo) + ' .. ' + fmtYear(v.oral_comp_hi) : '—'}</td>`).join('')}</tr>
          <tr><td><strong>نخستین کتابت / ثبت</strong></td>${vars.map(v => `<td class="mono">${v.written_lo !== null ? fmtYear(v.written_lo) + ' .. ' + fmtYear(v.written_hi) : '—'}</td>`).join('')}</tr>
          <tr><td><strong>کامل‌بودن / گرید</strong></td>${vars.map(v => `<td><span class="badge">${v.text_completeness}</span> <span class="badge badge-gold">Grade ${v.evidence_grade}</span></td>`).join('')}</tr>
          ${allMotifs.map(mc => `
            <tr>
              <td><span class="mono badge badge-gold">${mc}</span></td>
              ${vars.map(v => {
                const has = (v.motifs || []).some(m => m.code === mc);
                return `<td style="text-align:center; font-weight:800; color:${has ? 'var(--success)' : 'var(--muted)'};">${has ? '✓ دارد' : '—'}</td>`;
              }).join('')}
            </tr>
          `).join('')}
        </table>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <h3 style="margin-top:0;">اختلاف روایات ثبت‌شده (محورهای DIV-01..07 بدون قضاوت)</h3>
        ${res.logged_divergences.length ? res.logged_divergences.map(d => `
          <div class="card-subtle" style="margin-bottom:8px;">
            <span class="badge badge-gold">${d.axis}</span> <strong>${d.summary_en}</strong>
            <div class="muted" style="margin-top:4px;">• <span class="mono">${d.variant_a}</span>: ${d.a_detail}</div>
            <div class="muted">• <span class="mono">${d.variant_b}</span>: ${d.b_detail}</div>
          </div>
        `).join('') : '<div class="muted">اختلاف مستقیم زوجی میان این نسخه‌ها ثبت نشده است.</div>'}
      </div>
      <div class="card">
        <h3 style="margin-top:0;">فرضیه‌های ارتباطی (شواهد مؤید + استدلال مخالف)</h3>
        <div class="banner-warn" style="margin-bottom:10px;">${res.scholarly_warning}</div>
        ${res.comparative_hypotheses.length ? res.comparative_hypotheses.map(h => `
          <div class="card-subtle" style="margin-bottom:8px;">
            <div class="row-between" style="margin-bottom:4px;">
              <span class="mono badge badge-ruby">${h.code} • ${h.rel_type}</span>
              <span class="badge badge-gold">${h.origin_model} (${h.confidence})</span>
            </div>
            <p style="margin:4px 0;"><strong>فرضیه:</strong> ${h.statement}</p>
            <p style="margin:4px 0; color:var(--success);"><strong>✓ شواهد مؤید:</strong> ${h.supporting_evidence}</p>
            <p style="margin:4px 0; color:var(--ruby);"><strong>✕ شواهد مخالف:</strong> ${h.contradicting_evidence || '—'}</p>
          </div>
        `).join('') : '<div class="muted">فرضیه ارتباطی مستقیمی میان این جفت ثبت نشده است.</div>'}
      </div>
    </div>
  `;
}

// ============================================================================
// 3. FOUR SPECIALIZED ENCYCLOPEDIAS (Subsystems 03, 04, 05 & 06)
// ============================================================================
function showEncSub(sub, btn) {
  _currentEncSub = sub;
  document.querySelectorAll('#tab-encyclopedias .sub-btn').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active');
  loadEncyclopedia(sub);
}

async function loadEncyclopedia(sub) {
  const box = document.getElementById('enc-content');
  box.innerHTML = '<div class="muted">در حال بارگذاری...</div>';

  if (sub === 'religions') {
    const data = await (await fetch(API + '/encyclopedia/religions', { headers: window.atlasHeaders() })).json();
    box.innerHTML = `
      <div class="banner-warn" style="margin-bottom:12px;">
        <strong>اصل پژوهشی لایه ادیان:</strong> ${data.policy}
      </div>
      <div class="grid-2">
        ${data.items.map(r => `
          <div class="card-subtle">
            <div class="row-between" style="margin-bottom:6px;">
              <span class="mono badge badge-primary">${r.code}</span>
              <span class="badge badge-gold">${r.variant_count} روایت ثبت‌شده</span>
            </div>
            <h3 style="margin:0 0 2px; font-size:14.5px;">${r.label_fa} <span class="muted">(${r.label_en})</span></h3>
            <div class="muted" style="font-size:11.5px; margin-bottom:8px;">شاخه‌ها: ${r.sub_branches.join(' • ')}</div>
            <div class="row" style="margin-bottom:8px;">
              ${r.belief_breakdown.map(b => `<span class="badge badge-lapis">${b.code}: ${b.label_fa} (${b.count})</span>`).join('')}
            </div>
            <div class="row">
              ${r.variants.map(v => `
                <button class="btn-sec" style="font-size:11px; padding:3px 7px;" onclick="window.openDossier('${v.code}')">
                  <span class="mono">${v.code}</span> ${v.sacred_flag ? '✦' : ''} ${v.title_en.slice(0, 32)}…
                </button>
              `).join('') || '<span class="muted">در انتظار موج اول (فاز ۸)</span>'}
            </div>
          </div>
        `).join('')}
      </div>
    `;
  } else if (sub === 'characters') {
    const data = await (await fetch(API + '/encyclopedia/characters', { headers: window.atlasHeaders() })).json();
    window._charsData = data;
    renderCharactersEnc('ALL');
  } else if (sub === 'motifs') {
    const data = await (await fetch(API + '/encyclopedia/motifs', { headers: window.atlasHeaders() })).json();
    box.innerHTML = `
      <div class="grid-2" style="margin-bottom:14px;">
        ${data.items.map(m => `
          <div class="card-subtle">
            <div class="row-between" style="margin-bottom:6px;">
              <span class="mono badge badge-gold">${m.code}</span>
              <div class="row" style="gap:4px;">
                ${m.thompson ? `<span class="badge mono">Thompson ${m.thompson}</span>` : ''}
                ${m.berezkin ? `<span class="badge mono">Berezkin ${m.berezkin}</span>` : ''}
                ${m.atu ? `<span class="badge mono">ATU ${m.atu}</span>` : ''}
              </div>
            </div>
            <div style="font-weight:800;">${m.label_fa}</div>
            <div class="muted" style="font-size:12px; margin-bottom:6px;">${m.label_en}</div>
            <div class="muted" style="font-size:11.5px; margin-bottom:6px;">پراکندگی: <strong>${m.variant_count} روایت</strong> در <strong>${m.region_spread.length} منطقه</strong> (${m.region_spread.join(', ')})</div>
            <div class="row">
              ${m.variants.map(v => `<button class="btn-sec mono" style="font-size:11px; padding:2px 6px;" onclick="window.openDossier('${v.code}')">${v.code}</button>`).join('')}
            </div>
          </div>
        `).join('')}
      </div>
      <details class="card-subtle">
        <summary style="cursor:pointer; font-weight:700;">مرجع ۲۰ رویداد ساختاری (EVT-01..20) و ۳۱ عملکرد ولادیمیر پروپ (Propp)</summary>
        <div class="row" style="margin-top:10px;">
          ${data.events_taxonomy.map(e => `<span class="badge">${e.code}: ${e.label_fa} (${e.label_en})</span>`).join('')}
        </div>
        <div class="row" style="margin-top:10px; padding-top:8px; border-top:1px solid var(--border);">
          ${data.propp_31_functions.map(p => `<span class="badge mono">${p.code} [${p.symbol}] ${p.label}</span>`).join('')}
        </div>
      </details>
    `;
  } else if (sub === 'sources') {
    const data = await (await fetch(API + '/encyclopedia/sources', { headers: window.atlasHeaders() })).json();
    window._sourcesData = data;
    renderSourcesEnc('ALL');
  }
}

function renderCharactersEnc(catFilter) {
  const data = window._charsData;
  const items = catFilter === 'ALL' ? data.items : data.items.filter(c => c.category === catFilter);
  document.getElementById('enc-content').innerHTML = `
    <div class="banner-warn" style="margin-bottom:10px;"><strong>اصل حفظ هویت مستقل فرهنگی:</strong> ${data.policy}</div>
    <div class="row" style="margin-bottom:12px;">
      <button class="btn-sec ${catFilter === 'ALL' ? 'badge-primary' : ''}" onclick="renderCharactersEnc('ALL')">همه ۷ رده (${data.count})</button>
      ${data.categories.map(c => `
        <button class="btn-sec ${catFilter === c.code ? 'badge-primary' : ''}" onclick="renderCharactersEnc('${c.code}')">${c.code}: ${c.label_fa}</button>
      `).join('')}
    </div>
    <div class="grid-3">
      ${items.map(ch => `
        <div class="card-subtle">
          <div class="row-between" style="margin-bottom:4px;">
            <span class="mono badge badge-lapis">${ch.code}</span>
            <span class="badge">${ch.category_fa}</span>
          </div>
          <div style="font-weight:800; font-size:14px;">${ch.name_en}</div>
          <div style="color:var(--primary); font-size:12px;">${ch.native_name || ''}</div>
          <div class="muted" style="font-size:11.5px; margin:4px 0;">${ch.subtype || ''} • ${ch.community_name || '—'} (${ch.region_fa || ch.region_code || ''})</div>
          <div class="row" style="margin-top:6px;">
            ${ch.appearances.map(a => `<button class="btn-sec mono" style="font-size:11px; padding:2px 6px;" onclick="window.openDossier('${a.code}')">${a.code}</button>`).join('')}
          </div>
        </div>
      `).join('')}
    </div>
  `;
}

function renderSourcesEnc(tierFilter) {
  const data = window._sourcesData;
  const items = tierFilter === 'ALL' ? data.items : data.items.filter(s => s.priority_tier === tierFilter);
  document.getElementById('enc-content').innerHTML = `
    <div class="row" style="margin-bottom:12px;">
      <button class="btn-sec ${tierFilter === 'ALL' ? 'badge-primary' : ''}" onclick="renderSourcesEnc('ALL')">همه منابع (${data.count})</button>
      ${data.tiers.map(t => `
        <button class="btn-sec ${tierFilter === t.code ? 'badge-primary' : ''}" onclick="renderSourcesEnc('${t.code}')">رده ${t.tier}: ${t.label_fa}</button>
      `).join('')}
    </div>
    <div style="overflow-x:auto;">
      <table>
        <tr><th>شناسه / رده</th><th>عنوان و مخزن</th><th>کپی‌رایت ۴لایه و رضایت</th><th>روایت‌های مستندشده</th></tr>
        ${items.map(s => `
          <tr>
            <td><strong class="mono">${s.source_code}</strong><br/><span class="badge badge-gold">Grade ${s.evidence_grade}</span><br/><span class="muted" style="font-size:10.5px;">${s.region_code}</span></td>
            <td>
              <strong>${s.title_en}</strong>
              ${s.original_title ? `<div class="muted">${s.original_title}</div>` : ''}
              <div class="muted" style="font-size:11px;">مخزن: ${s.repository_name || '—'} • <span class="mono">${s.shelfmark_archive_id || '—'}</span></div>
              ${s.priority_tier === 'ORAL_ETHNOGRAPHIC_ARCHIVE' ? `<span class="badge" style="border-color:var(--violet); color:var(--violet); margin-top:4px;">🎙 آرشیو شفاهی / صوتی</span>` : ''}
            </td>
            <td style="font-size:11px;">
              <div>متن: <span class="mono">${s.original_text_copyright}</span></div>
              <div>ترجمه: <span class="mono">${s.translation_copyright}</span></div>
              <div>دسترسی: <span class="badge">${s.access_level}</span></div>
            </td>
            <td>
              <div class="row">
                ${s.attested_variants.map(v => `<button class="btn-sec mono" style="font-size:11px; padding:2px 6px;" onclick="window.openDossier('${v.code}')" title="${v.citation}">${v.code}</button>`).join('') || '<span class="muted">منبع مرجع پایه</span>'}
              </div>
            </td>
          </tr>
        `).join('')}
      </table>
    </div>
  `;
}

// ============================================================================
// 4. COVERAGE DASHBOARD, 9-STATE WORKFLOW QUEUE & COMMUNITY DESK
// ============================================================================
function showGovSub(sub, btn) {
  _currentGovSub = sub;
  document.querySelectorAll('#tab-governance .sub-btn').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active');
  ['coverage', 'queue', 'intake'].forEach(s => {
    document.getElementById('gov-' + s).classList.toggle('hidden', s !== sub);
  });
  refreshGovSub();
}

function refreshGovSub() {
  if (_currentGovSub === 'coverage') loadCoverage();
  if (_currentGovSub === 'queue') loadWorkflowQueue();
  if (_currentGovSub === 'intake') loadAuditLogs();
}

async function loadCoverage() {
  const cov = await (await fetch(API + '/coverage')).json();
  const labels = {
    cultures_identified: 'فرهنگ‌های شناسایی‌شده', sources_catalogued: 'منابع ثبت‌شده',
    narratives_collected: 'خانواده‌های روایی', variants_documented: 'نسخه‌های مستند',
    motifs_indexed: 'موتیف‌های نمایه‌شده', languages_covered: 'زبان‌های پوشش‌داده‌شده',
    primary_sources: 'منابع اولیه', open_research_gaps: 'شکاف‌های باز', verified_records: 'رکوردهای تاییدشده'
  };
  document.getElementById('kpi-box').innerHTML = Object.entries(cov.kpis).map(([k, v]) => `
    <div class="kpi"><div class="kpi-val">${v}</div><div class="kpi-lbl">${labels[k] || k}</div></div>
  `).join('');

  const maxVar = Math.max(...cov.regional_matrix.map(r => r.variants), 1);
  document.getElementById('region-table').innerHTML = `
    <tr><th>منطقه</th><th>توزیع نسبی نسخه‌ها</th><th>جوامع</th><th>منابع</th><th>شفاهی</th><th>شکاف</th></tr>
    ${cov.regional_matrix.map(r => `
      <tr>
        <td><strong>${r.region_code}</strong> ${r.name_fa || r.name_en}</td>
        <td style="min-width:140px;">
          <div class="row-between" style="font-size:11px; margin-bottom:2px;"><span>${r.variants} نسخه</span><span class="muted">${Math.round((r.variants / cov.kpis.variants_documented) * 100)}%</span></div>
          <div class="bar-bg"><div class="bar-fill" style="width:${(r.variants / maxVar) * 100}%; background:${r.variants <= 1 ? 'var(--gold)' : 'var(--primary)'};"></div></div>
        </td>
        <td>${r.communities}</td><td>${r.sources}</td><td>${r.oral_sources}</td>
        <td style="color:${r.open_gaps ? 'var(--ruby)' : 'var(--muted)'}; font-weight:700;">${r.open_gaps}</td>
      </tr>
    `).join('')}
  `;

  document.getElementById('gaps-list').innerHTML = cov.open_gaps.map(g => `
    <div class="card" style="margin-bottom:8px; padding:10px;">
      <div class="row" style="margin-bottom:4px;">
        <span class="badge badge-ruby">${g.severity}</span>
        <span class="badge mono">${g.region_code}</span>
        <strong>${g.category}</strong>
      </div>
      <div class="muted" style="font-size:12px;">${g.description}</div>
    </div>
  `).join('');
}

async function loadWorkflowQueue() {
  const fb = document.getElementById('queue-feedback');
  const tbl = document.getElementById('queue-table');
  const resp = await fetch(API + '/workflow/queue', { headers: window.atlasHeaders() });
  const data = await resp.json();
  if (!resp.ok) {
    fb.innerHTML = `<div class="banner-danger">${data.detail}</div>`;
    tbl.innerHTML = '';
    return;
  }
  fb.innerHTML = `<div class="muted">نقش فعال: <strong>${data.role}</strong> • تعداد کل رکوردها در صف و آرشیو: <strong>${data.count}</strong></div>`;
  tbl.innerHTML = `
    <tr><th>کد</th><th>عنوان</th><th>وضعیت فعلی</th><th>منابع / AI</th><th>تاییدکننده انسانی</th><th>عملیات ارتقای وضعیت</th></tr>
    ${data.items.slice(0, 25).map(r => `
      <tr>
        <td class="mono" style="cursor:pointer; color:var(--primary);" onclick="window.openDossier('${r.code}')">${r.code}</td>
        <td>${r.title_en}</td>
        <td><span class="badge ${r.research_status === 'PUBLISHED' ? 'badge-primary' : 'badge-gold'}">${r.research_status}</span></td>
        <td>منابع: ${r.source_count} ${r.ai_assisted ? '<span class="badge badge-lapis">AI Draft</span>' : ''}</td>
        <td>${r.verified_by || '<span style="color:var(--ruby)">بدون تایید انسانی</span>'}</td>
        <td>
          <div class="row" style="gap:4px;">
            ${r.allowed_next.map(ns => `
              <button class="btn-sec" style="font-size:11px; padding:3px 7px;" onclick="promoteRecord('${r.code}', '${ns}')">→ ${ns}</button>
            `).join('')}
          </div>
        </td>
      </tr>
    `).join('')}
  `;
}

async function promoteRecord(code, newStatus) {
  let verifier = null;
  if (newStatus === 'PUBLISHED' || newStatus === 'SOURCE_VERIFIED') {
    verifier = prompt(`نام پژوهشگر انسانی تاییدکننده برای ارتقای ${code} به ${newStatus} (خالی بگذارید تا گاردریل ضدتوهم AI تست شود):`, 'Dr. Human Reviewer');
  }
  const resp = await fetch(`${API}/variants/${encodeURIComponent(code)}/status`, {
    method: 'PATCH',
    headers: window.atlasHeaders(),
    body: JSON.stringify({ new_status: newStatus, verified_by: verifier || null, reason: 'CMS 9-state workflow action' })
  });
  const data = await resp.json();
  const fb = document.getElementById('queue-feedback');
  if (resp.ok) {
    fb.innerHTML = `<div class="banner-warn" style="border-color:var(--success);">✓ رکورد ${code} با موفقیت به ${newStatus} منتقل شد.</div>`;
    loadWorkflowQueue();
  } else {
    fb.innerHTML = `<div class="banner-danger">✕ گاردریل حاکمیت (${resp.status}): ${data.detail}</div>`;
  }
}

async function submitDraft() {
  const payload = {
    family_code: document.getElementById('cms-family').value,
    title_en: document.getElementById('cms-title').value,
    local_title: document.getElementById('cms-local').value || null,
    text_completeness: document.getElementById('cms-completeness').value,
    summary_en: document.getElementById('cms-summary').value,
    documentation_status_note: document.getElementById('cms-docnote').value || null,
    ai_assisted: document.getElementById('cms-ai').checked
  };
  const resp = await fetch(API + '/variants/draft', { method: 'POST', headers: window.atlasHeaders(), body: JSON.stringify(payload) });
  const data = await resp.json();
  document.getElementById('cms-result').innerHTML = resp.ok
    ? `<div class="banner-warn" style="border-color:var(--success);">✓ پیش‌نویس ثبت شد: <strong class="mono">${data.code}</strong> (قرنطینه در ${data.research_status})</div>`
    : `<div class="banner-danger">✕ خطای حاکمیت (${resp.status}): ${data.detail}</div>`;
  loadAuditLogs();
}

async function submitAccessRequest() {
  const payload = {
    target_variant_code: document.getElementById('req-code').value,
    requester_name: document.getElementById('req-name').value || 'Community Custodian',
    request_type: document.getElementById('req-type').value,
    request_details: document.getElementById('req-details').value || 'Review requested.'
  };
  const resp = await fetch(API + '/access-requests', { method: 'POST', headers: window.atlasHeaders(), body: JSON.stringify(payload) });
  const data = await resp.json();
  document.getElementById('req-result').innerHTML = resp.ok
    ? `<div class="banner-warn">✓ درخواست ${data.request_id} ثبت شد (محدودسازی حفاظتی فوری: ${data.protective_restriction_applied ? 'اعمال شد' : 'خیر'})</div>`
    : `<div class="banner-danger">✕ خطا: ${data.detail}</div>`;
  loadAuditLogs();
}

async function loadAuditLogs() {
  const res = await (await fetch(API + '/catalog/audit_logs')).json();
  document.getElementById('audit-list').innerHTML = (res.items || []).slice(0, 18).map(l => `
    <div style="border-bottom:1px solid var(--border); padding:5px 0;">
      <span class="mono">${l.record_code}</span> • <strong>${l.action_type}</strong> (${l.old_status || '—'} → ${l.new_status || '—'}) توسط ${l.changed_by}
      <div class="muted">${l.reason || ''}</div>
    </div>
  `).join('');
}

document.addEventListener('keydown', e => { if (e.key === 'Escape') closeDossier(); });
initApp();
