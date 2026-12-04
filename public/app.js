// Global Myth Atlas v1.0 — Interactive Frontend consuming live SQLite REST API

let DATA = null;
let activeStoryId = 'MYTH-0001'; // or 'ALL'
let activeTab = 'map';
let activeMech = 'all';
let selectedVariantId = null;

const MECH_META = {
  common_origin: { label: 'ریشه مشترک (ارثی)', color: 'var(--origin)', dash: 'none', marker: 'url(#arr-orig)' },
  diffusion:     { label: 'انتقال فرهنگی (تماس)', color: 'var(--diffusion)', dash: '6,4', marker: 'url(#arr-diff)' },
  independent:   { label: 'پیدایش مستقل / همگرایی', color: 'var(--independent)', dash: '2,4', marker: 'none' }
};

const CONF_LABEL = {
  A: 'A — مستند',
  B: 'B — قوی',
  C: 'C — محتمل',
  D: 'D — فرضی'
};

function project(lat, lon) {
  return {
    x: ((lon + 180) / 360) * 1000,
    y: ((90 - lat) / 180) * 500
  };
}

function showToast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.classList.remove('hidden');
  setTimeout(() => el.classList.add('hidden'), 3000);
}

async function loadBootstrap() {
  const res = await fetch('/api/bootstrap');
  DATA = await res.json();

  document.getElementById('kpi-stories').textContent = DATA.kpis.stories.toLocaleString('fa-IR');
  document.getElementById('kpi-variants').textContent = DATA.kpis.variants.toLocaleString('fa-IR');
  document.getElementById('kpi-cultures').textContent = DATA.kpis.cultures.toLocaleString('fa-IR');
  document.getElementById('kpi-connections').textContent = DATA.kpis.connections.toLocaleString('fa-IR');

  populateFormSelects();
  renderAll();
}

function getFilteredVariants() {
  if (activeStoryId === 'ALL') return DATA.variants;
  return DATA.variants.filter(v => v.story_id === activeStoryId);
}

function getFilteredConnections() {
  const base = activeStoryId === 'ALL'
    ? DATA.connections
    : DATA.connections.filter(c => c.story_id === activeStoryId);
  return base.filter(c => activeMech === 'all' || c.relationship_type === activeMech);
}

function renderStoryPills() {
  const wrap = document.getElementById('story-pills');
  const allBtn = `<button class="${activeStoryId === 'ALL' ? 'active' : ''}" onclick="selectStory('ALL')">همه ۱۰ پرونده (نمای کلان جهان)</button>`;
  const btns = DATA.stories.map(s => `
    <button class="${activeStoryId === s.story_id ? 'active' : ''}" onclick="selectStory('${s.story_id}')">
      <span style="opacity:0.75; font-size:11px; margin-left:4px;">${s.story_id}</span>
      ${s.canonical_title}
    </button>
  `).join('');
  wrap.innerHTML = allBtn + btns;
}

function renderMap() {
  const variants = getFilteredVariants();
  const conns = getFilteredConnections();

  if (activeStoryId === 'ALL') {
    document.getElementById('map-heading').textContent = 'نمای کلان جهانی — همه ۱۰ پرونده و ۵۴+ روایت';
    document.getElementById('map-desc').textContent = 'مقایسه هم‌زمان تمام مسیرهای ریشه مشترک، انتقال فرهنگی و پیدایش مستقل در سراسر جهان';
  } else {
    const st = DATA.stories.find(s => s.story_id === activeStoryId);
    document.getElementById('map-heading').textContent = `${st.canonical_title} (${st.en_title || ''})`;
    document.getElementById('map-desc').textContent = st.short_description;
  }

  if (!selectedVariantId || !variants.some(v => v.variant_id === selectedVariantId)) {
    selectedVariantId = variants[0] ? variants[0].variant_id : null;
  }

  const vMap = new Map(DATA.variants.map(v => [v.variant_id, v]));

  // Draw Arcs
  document.getElementById('map-arcs').innerHTML = conns.map(c => {
    const v1 = vMap.get(c.source_variant_id);
    const v2 = vMap.get(c.target_variant_id);
    if (!v1 || !v2 || v1.latitude == null || v2.latitude == null) return '';
    const p1 = project(v1.latitude, v1.longitude);
    const p2 = project(v2.latitude, v2.longitude);
    const mx = (p1.x + p2.x) / 2;
    const my = (p1.y + p2.y) / 2;
    const lift = Math.min(95, Math.hypot(p2.x - p1.x, p2.y - p1.y) * 0.24);
    const meta = MECH_META[c.relationship_type];
    const isHi = selectedVariantId && (c.source_variant_id === selectedVariantId || c.target_variant_id === selectedVariantId);
    const opacity = activeStoryId === 'ALL' ? (isHi ? 0.95 : 0.25) : (isHi ? 0.95 : 0.38);

    return `<path d="M ${p1.x} ${p1.y} Q ${mx} ${Math.max(12, my - lift)} ${p2.x} ${p2.y}"
      fill="none" stroke="${meta.color}" stroke-width="${isHi ? 2.7 : 1.7}"
      stroke-dasharray="${meta.dash}" opacity="${opacity}" marker-end="${meta.marker}">
      <title>${meta.label} (${c.confidence_level}): ${c.connection_description}</title>
    </path>`;
  }).join('');

  // Draw Nodes (with tiny deterministic jitter when coordinates collide in ALL mode)
  const coordCount = {};
  document.getElementById('map-nodes').innerHTML = variants.map(v => {
    if (v.latitude == null || v.longitude == null) return '';
    const key = `${v.latitude.toFixed(1)},${v.longitude.toFixed(1)}`;
    const idx = coordCount[key] || 0;
    coordCount[key] = idx + 1;
    const angle = idx * 1.4;
    const jitter = idx === 0 ? 0 : 7;
    const base = project(v.latitude, v.longitude);
    const x = base.x + Math.cos(angle) * jitter;
    const y = base.y + Math.sin(angle) * jitter;
    const isSel = v.variant_id === selectedVariantId;
    const r = isSel ? 8.5 : (activeStoryId === 'ALL' ? 4.8 : 6.5);

    return `
      <g class="map-node" onclick="selectVariant('${v.variant_id}')">
        ${isSel ? `<circle cx="${x}" cy="${y}" r="14" fill="var(--primary)" opacity="0.25"/>` : ''}
        <circle cx="${x}" cy="${y}" r="${r}" fill="${isSel ? 'var(--primary)' : 'var(--origin)'}" stroke="var(--bg)" stroke-width="1.8">
          <title>${v.translated_title} (${v.culture_name}) — ${v.estimated_composition_date || ''}</title>
        </circle>
        ${(activeStoryId !== 'ALL' || isSel) ? `
          <text x="${x}" y="${y - 10}" text-anchor="middle" fill="var(--text)" font-size="10.5" font-weight="${isSel ? '700' : '500'}"
            style="paint-order:stroke; stroke:var(--bg); stroke-width:3px; stroke-linejoin:round;">
            ${v.culture_name || ''}
          </text>` : ''}
      </g>
    `;
  }).join('');

  renderInspector();
}

function renderInspector() {
  const panel = document.getElementById('inspector');
  const v = DATA.variants.find(item => item.variant_id === selectedVariantId);
  if (!v) {
    panel.innerHTML = `<div class="muted text-xs">روی یکی از نقاط نقشه کلیک کنید تا پرونده سه‌سطحی آن نمایش داده شود.</div>`;
    return;
  }

  const conns = DATA.connections.filter(c => c.source_variant_id === v.variant_id || c.target_variant_id === v.variant_id);
  const vMap = new Map(DATA.variants.map(item => [item.variant_id, item]));
  const mMap = new Map(DATA.motifs.map(m => [m.motif_id, m]));

  panel.innerHTML = `
    <div style="border-bottom:1px solid var(--border); padding-bottom:10px;">
      <div style="display:flex; justify-content:space-between; align-items:center; gap:6px; flex-wrap:wrap;">
        <span class="text-xs muted">${v.variant_id} · ${v.story_id}</span>
        <span class="badge">${CONF_LABEL[v.confidence_level] || v.confidence_level}</span>
      </div>
      <h2 style="margin-top:6px;">${v.translated_title}</h2>
      <div class="text-xs muted">
        <strong>تمدن:</strong> ${v.culture_name || '—'} · <strong>زبان:</strong> ${v.language_name || '—'} (${v.language_family || ''})
      </div>
      <div class="text-xs muted"><strong>مکان:</strong> ${v.place_name || '—'} (${v.geographic_region || ''})</div>
    </div>

    <div class="subcard text-xs">
      <div><strong>کهن‌ترین گواه مکتوب:</strong> ${v.estimated_composition_date || 'نامشخص'}</div>
      ${v.oral_tradition_note ? `<div class="muted">${v.oral_tradition_note}</div>` : ''}
      <div style="margin-top:6px; padding-top:6px; border-top:1px solid var(--border);">
        <strong>منبع اولیه:</strong> ${v.source_title || 'ثبت‌نشده'}
      </div>
    </div>

    <div class="subcard text-xs">
      <div style="font-weight:700; color:var(--origin); margin-bottom:4px;">سطح ۱: داده مستند (در متن اصلی)</div>
      <div>${v.documented_level_1}</div>
    </div>

    ${v.interpretation_level_2 ? `
      <div class="subcard text-xs">
        <div style="font-weight:700; color:var(--primary); margin-bottom:4px;">سطح ۲: تفسیر علمی</div>
        <div>${v.interpretation_level_2}</div>
      </div>` : ''}

    ${v.hypothesis_level_3 ? `
      <div class="subcard text-xs">
        <div style="font-weight:700; color:var(--diffusion); margin-bottom:4px;">سطح ۳: فرضیه ریشه‌شناسی</div>
        <div>${v.hypothesis_level_3}</div>
      </div>` : ''}

    ${v.motif_ids && v.motif_ids.length ? `
      <div>
        <div class="text-xs" style="font-weight:700; margin-bottom:6px;">موتیف‌های ثبت‌شده:</div>
        <div style="display:flex; flex-wrap:wrap; gap:6px;">
          ${v.motif_ids.map(mid => `<span class="badge">${mMap.get(mid)?.canonical_label || mid}</span>`).join('')}
        </div>
      </div>` : ''}

    <div>
      <div class="text-xs" style="font-weight:700; margin-bottom:6px;">ارتباطات ثبت‌شده (${conns.length.toLocaleString('fa-IR')}):</div>
      <div style="display:flex; flex-direction:column; gap:6px;">
        ${conns.length === 0 ? `<div class="text-xs muted">ارتباطی ثبت نشده است.</div>` : conns.map(c => {
          const otherId = c.source_variant_id === v.variant_id ? c.target_variant_id : c.source_variant_id;
          const other = vMap.get(otherId);
          const meta = MECH_META[c.relationship_type];
          return `
            <button onclick="jumpToVariant('${other.variant_id}', '${other.story_id}')" style="text-align:right; width:100%;">
              <div style="display:flex; justify-content:space-between; gap:6px; align-items:center;">
                <strong>${other.translated_title} (${other.culture_name})</strong>
                <span style="color:${meta.color}; font-size:11px;">${meta.label} · ${c.confidence_level}</span>
              </div>
              <div class="text-xs muted" style="margin-top:2px;">${c.connection_description}</div>
            </button>
          `;
        }).join('')}
      </div>
    </div>
  `;
}

function renderTimeline() {
  const variants = [...getFilteredVariants()].sort((a, b) => (a.estimated_composition_year || 0) - (b.estimated_composition_year || 0));
  const minY = -4200, maxY = 1950, span = maxY - minY;

  document.getElementById('timeline-list').innerHTML = variants.map(v => {
    const yr = v.estimated_composition_year ?? 0;
    const pct = Math.max(2, Math.min(96, ((yr - minY) / span) * 100));
    return `
      <div class="subcard" style="cursor:pointer;" onclick="jumpToVariant('${v.variant_id}', '${v.story_id}')">
        <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:6px; margin-bottom:6px;">
          <div>
            <strong>${v.translated_title}</strong>
            <span class="badge" style="margin-right:6px;">${v.culture_name}</span>
            <span class="text-xs muted" style="margin-right:6px;">${v.story_title}</span>
          </div>
          <div class="text-xs"><strong>${v.estimated_composition_date || 'نامشخص'}</strong> · اطمینان ${v.confidence_level}</div>
        </div>
        <div class="ltr" style="position:relative; height:10px; background:var(--surface); border:1px solid var(--border); border-radius:99px; overflow:hidden;">
          <div style="position:absolute; top:0; bottom:0; left:${Math.max(0, pct - 7)}%; width:7%; background:var(--diffusion); opacity:0.35;"></div>
          <div style="position:absolute; top:0; bottom:0; left:${pct}%; width:10px; border-radius:99px; background:var(--primary);"></div>
        </div>
        <div class="text-xs muted" style="margin-top:6px;">منبع: ${v.source_title || '—'} ${v.oral_tradition_note ? ' | ' + v.oral_tradition_note : ''}</div>
      </div>
    `;
  }).join('');
}

function renderSearch() {
  const q = (document.getElementById('search-q').value || '').trim().toLowerCase();
  const cul = document.getElementById('search-culture').value;
  const mot = document.getElementById('search-motif').value;

  const filtered = DATA.variants.filter(v => {
    if (cul && v.culture_id !== cul) return false;
    if (mot && !(v.motif_ids || []).includes(mot)) return false;
    if (q) {
      const hay = `${v.translated_title} ${v.original_title || ''} ${v.culture_name || ''} ${v.story_title || ''} ${v.documented_level_1 || ''} ${v.source_title || ''} ${v.hero_role || ''} ${v.antagonist_role || ''}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  document.getElementById('search-count').textContent = `${filtered.length.toLocaleString('fa-IR')} روایت یافت شد`;
  document.getElementById('search-results').innerHTML = filtered.map(v => `
    <tr style="cursor:pointer;" onclick="jumpToVariant('${v.variant_id}', '${v.story_id}')">
      <td><strong>${v.translated_title}</strong></td>
      <td class="text-xs muted">${v.story_title}</td>
      <td class="text-xs">${v.culture_name} <span class="muted">(${v.language_name || ''})</span></td>
      <td class="text-xs">${v.estimated_composition_date || '—'}</td>
      <td class="text-xs muted">${v.source_title || '—'}</td>
      <td><span class="badge">${v.confidence_level}</span></td>
    </tr>
  `).join('');
}

function renderCompare() {
  const variants = getFilteredVariants();
  const usedMotifIds = [...new Set(variants.flatMap(v => v.motif_ids || []))];
  const mMap = new Map(DATA.motifs.map(m => [m.motif_id, m]));

  const table = document.getElementById('motif-matrix');
  if (usedMotifIds.length === 0) {
    table.innerHTML = `<tr><td class="muted">برای این پرونده هنوز موتیفی ثبت نشده است.</td></tr>`;
  } else {
    table.innerHTML = `
      <thead>
        <tr>
          <th>نسخه روایت</th>
          ${usedMotifIds.map(id => `<th class="center">${mMap.get(id)?.canonical_label || id}</th>`).join('')}
        </tr>
      </thead>
      <tbody>
        ${variants.map(v => `
          <tr>
            <td><strong>${v.translated_title}</strong> <span class="muted text-xs">(${v.culture_name})</span></td>
            ${usedMotifIds.map(id => `
              <td class="center">
                ${(v.motif_ids || []).includes(id)
                  ? `<span style="display:inline-block; width:22px; height:22px; line-height:22px; border-radius:50%; background:var(--origin); color:var(--primary-fg); font-weight:700;">✓</span>`
                  : `<span class="muted" style="opacity:0.35;">—</span>`}
              </td>
            `).join('')}
          </tr>
        `).join('')}
      </tbody>
    `;
  }

  const selA = document.getElementById('cmp-a');
  const selB = document.getElementById('cmp-b');
  const opts = variants.map(v => `<option value="${v.variant_id}">${v.translated_title} (${v.culture_name})</option>`).join('');
  selA.innerHTML = opts;
  selB.innerHTML = opts;
  if (variants.length > 1) {
    selA.value = variants[0].variant_id;
    selB.value = variants[1].variant_id;
  }
  renderSideBySide();
}

function renderSideBySide() {
  const idA = document.getElementById('cmp-a').value;
  const idB = document.getElementById('cmp-b').value;
  const vA = DATA.variants.find(v => v.variant_id === idA);
  const vB = DATA.variants.find(v => v.variant_id === idB);
  const body = document.getElementById('cmp-body');
  if (!vA || !vB) { body.innerHTML = ''; return; }

  const conn = DATA.connections.find(c =>
    (c.source_variant_id === vA.variant_id && c.target_variant_id === vB.variant_id) ||
    (c.source_variant_id === vB.variant_id && c.target_variant_id === vA.variant_id)
  );

  const card = (v) => `
    <div class="subcard text-xs" style="display:flex; flex-direction:column; gap:6px;">
      <div style="display:flex; justify-content:space-between; border-bottom:1px solid var(--border); padding-bottom:6px;">
        <strong>${v.translated_title} (${v.culture_name})</strong>
        <span>${v.estimated_composition_date || ''}</span>
      </div>
      <div><strong>زبان:</strong> ${v.language_name || '—'} (${v.language_family || ''})</div>
      <div><strong>قهرمان / کنشگر:</strong> ${v.hero_role || '—'}</div>
      <div><strong>رقیب / هیولا:</strong> ${v.antagonist_role || '—'}</div>
      <div><strong>ابزار / روش:</strong> ${v.weapon_or_method || '—'}</div>
      <div><strong>پیامد:</strong> ${v.outcome_summary || '—'}</div>
      <div><strong>منبع اولیه:</strong> ${v.source_title || '—'}</div>
    </div>
  `;

  const banner = conn
    ? `<div class="subcard text-xs" style="grid-column:1 / -1; display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px;">
         <div><strong>رابطه ثبت‌شده:</strong> ${conn.connection_description}</div>
         <span style="color:${MECH_META[conn.relationship_type].color}; font-weight:700;">${MECH_META[conn.relationship_type].label} (اطمینان ${conn.confidence_level})</span>
       </div>`
    : `<div class="subcard text-xs muted" style="grid-column:1 / -1;">ارتباط مستقیمی میان این دو نسخه ثبت نشده است؛ شباهت ظاهری به تنهایی نشانه ریشه مشترک نیست.</div>`;

  body.innerHTML = banner + card(vA) + card(vB);
}

function renderHypotheses() {
  const list = activeStoryId === 'ALL'
    ? DATA.hypotheses
    : DATA.hypotheses.filter(h => h.story_id === activeStoryId);

  const wrap = document.getElementById('hypotheses-grid');
  if (list.length === 0) {
    wrap.innerHTML = `<div class="card muted text-xs">برای این پرونده هنوز فرضیه رسمی ثبت نشده است (نمای «همه ۱۰ پرونده» را برای دیدن کل فرضیه‌ها انتخاب کنید).</div>`;
    return;
  }

  wrap.innerHTML = list.map(h => {
    const sup = (h.evidences || []).filter(e => e.supports_or_challenges === 'supports');
    const opp = (h.evidences || []).filter(e => e.supports_or_challenges === 'challenges');
    return `
      <article class="card" style="display:flex; flex-direction:column; gap:10px;">
        <div style="display:flex; justify-content:space-between; gap:8px; flex-wrap:wrap; border-bottom:1px solid var(--border); padding-bottom:8px;">
          <h3>${h.title}</h3>
          <div style="display:flex; gap:6px;">
            <span class="badge">${h.hypothesis_type}</span>
            <span class="badge badge-primary">${CONF_LABEL[h.confidence_level] || h.confidence_level}</span>
          </div>
        </div>
        <p class="text-xs" style="margin:0;">${h.claim}</p>
        <div class="grid-2 text-xs">
          <div class="subcard">
            <div style="font-weight:700; color:var(--origin); margin-bottom:4px;">شواهد موافق</div>
            <ul style="margin:0; padding-right:18px;">
              ${sup.length ? sup.map(e => `<li>${e.observation}</li>`).join('') : '<li class="muted">—</li>'}
            </ul>
          </div>
          <div class="subcard">
            <div style="font-weight:700; color:var(--diffusion); margin-bottom:4px;">شواهد مخالف و محدودیت‌ها</div>
            <ul style="margin:0; padding-right:18px;">
              ${opp.length ? opp.map(e => `<li>${e.observation}</li>`).join('') : '<li class="muted">—</li>'}
            </ul>
          </div>
        </div>
      </article>
    `;
  }).join('');
}

function populateFormSelects() {
  const storyOpts = DATA.stories.map(s => `<option value="${s.story_id}">${s.story_id} — ${s.canonical_title}</option>`).join('');
  document.getElementById('f-story').innerHTML = storyOpts;
  document.getElementById('fc-story').innerHTML = storyOpts;

  const culOpts = DATA.cultures.map(c => `<option value="${c.culture_id}">${c.name}</option>`).join('');
  document.getElementById('f-culture').innerHTML = culOpts;
  document.getElementById('search-culture').innerHTML = `<option value="">همه فرهنگ‌ها</option>` + culOpts;

  document.getElementById('f-location').innerHTML = DATA.locations.map(l => `<option value="${l.location_id}">${l.place_name} (${l.geographic_region})</option>`).join('');
  document.getElementById('f-language').innerHTML = DATA.languages.map(l => `<option value="${l.language_id}">${l.language_name} (${l.language_family})</option>`).join('');

  const motOpts = DATA.motifs.map(m => `<option value="${m.motif_id}">${m.canonical_label}</option>`).join('');
  document.getElementById('search-motif').innerHTML = `<option value="">همه موتیف‌ها</option>` + motOpts;

  const varOpts = DATA.variants.map(v => `<option value="${v.variant_id}">${v.translated_title} (${v.culture_name})</option>`).join('');
  document.getElementById('fc-src').innerHTML = varOpts;
  document.getElementById('fc-tgt').innerHTML = varOpts;
}

function selectStory(id) {
  activeStoryId = id;
  selectedVariantId = null;
  renderAll();
}

function selectVariant(id) {
  selectedVariantId = id;
  renderMap();
}

function jumpToVariant(vid, sid) {
  if (sid && activeStoryId !== 'ALL') activeStoryId = sid;
  selectedVariantId = vid;
  switchTab('map');
  renderAll();
}

function switchTab(tab) {
  activeTab = tab;
  ['map', 'timeline', 'search', 'compare', 'hypotheses', 'add'].forEach(t => {
    document.getElementById(`view-${t}`).classList.toggle('hidden', t !== tab);
  });
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
}

function renderAll() {
  renderStoryPills();
  renderMap();
  renderTimeline();
  renderSearch();
  renderCompare();
  renderHypotheses();
}

// Event Listeners
document.querySelectorAll('.tab-btn').forEach(b => b.addEventListener('click', () => switchTab(b.dataset.tab)));
document.querySelectorAll('.mech-btn').forEach(b => b.addEventListener('click', () => {
  activeMech = b.dataset.mech;
  document.querySelectorAll('.mech-btn').forEach(x => x.classList.toggle('active', x.dataset.mech === activeMech));
  renderMap();
}));
document.getElementById('theme-toggle').addEventListener('click', () => document.body.classList.toggle('light'));
document.getElementById('search-q').addEventListener('input', renderSearch);
document.getElementById('search-culture').addEventListener('change', renderSearch);
document.getElementById('search-motif').addEventListener('change', renderSearch);
document.getElementById('cmp-a').addEventListener('change', renderSideBySide);
document.getElementById('cmp-b').addEventListener('change', renderSideBySide);

document.getElementById('form-variant').addEventListener('submit', async (e) => {
  e.preventDefault();
  const payload = Object.fromEntries(new FormData(e.target).entries());
  const res = await fetch('/api/variants', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  const data = await res.json();
  if (data.ok) {
    showToast(`روایت جدید با شناسه ${data.variant_id} در پایگاه داده ثبت شد!`);
    e.target.reset();
    activeStoryId = payload.story_id;
    selectedVariantId = data.variant_id;
    await loadBootstrap();
    switchTab('map');
  } else {
    showToast('خطا در ثبت: ' + data.error);
  }
});

document.getElementById('form-connection').addEventListener('submit', async (e) => {
  e.preventDefault();
  const payload = Object.fromEntries(new FormData(e.target).entries());
  const res = await fetch('/api/connections', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  const data = await res.json();
  if (data.ok) {
    showToast(`ارتباط جدید با شناسه ${data.connection_id} روی نقشه ثبت شد!`);
    e.target.reset();
    activeStoryId = payload.story_id;
    await loadBootstrap();
    switchTab('map');
  } else {
    showToast('خطا در ثبت ارتباط: ' + data.error);
  }
});

loadBootstrap();
