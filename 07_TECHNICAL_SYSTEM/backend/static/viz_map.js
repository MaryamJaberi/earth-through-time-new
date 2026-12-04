/* ============================================================================
   Subsystem 02 & 08.1 — Interactive World Narrative Map (Offline SVG + GeoJSON)
   Renders simplified continental outlines, 12 cultural spheres, and interactive
   variant pins with deterministic spiral de-overlapping and rich tooltips.
   ============================================================================ */

const FAMILY_COLORS = {
  'NAR-000001': '#14b8a6', // Creation (Turquoise)
  'NAR-000002': '#38bdf8', // Flood (Lapis)
  'NAR-000003': '#a78bfa', // Underworld (Violet)
  'NAR-000004': '#f97316', // Fire (Amber/Flame)
  'NAR-000005': '#eab308', // Extraordinary Birth (Gold)
  'NAR-000006': '#f43f5e'  // Order vs Chaos (Ruby)
};

const GRADE_COLORS = { A: '#22c55e', B: '#38bdf8', C: '#eab308', D: '#f97316', U: '#94a3b8' };

// Simplified Natural-Earth continental polygons in equirectangular lon, -lat SVG space
const CONTINENT_PATHS = [
  // North & Central America
  'M -168 -66 L -140 -70 L -115 -68 L -90 -70 L -62 -60 L -55 -48 L -75 -38 L -82 -25 L -98 -22 L -88 -14 L -80 -8 L -84 -10 L -105 -20 L -117 -32 L -125 -48 L -138 -58 L -162 -58 Z',
  // Greenland
  'M -52 -60 L -42 -82 L -18 -81 L -22 -68 L -44 -60 Z',
  // South America
  'M -78 -9 L -60 -10 L -35 5 L -40 22 L -56 36 L -67 54 L -74 52 L -71 22 L -81 5 Z',
  // Europe + Scandinavia
  'M -9 -37 L -9 -43 L 2 -51 L 6 -58 L 16 -69 L 30 -70 L 42 -66 L 40 -45 L 28 -41 L 24 -36 L 14 -38 L 6 -43 L -5 -36 Z',
  // Africa
  'M -17 -15 L -6 -35 L 11 -37 L 32 -31 L 43 -12 L 51 -11 L 41 4 L 35 25 L 20 35 L 14 22 L 9 -4 L -8 -5 L -17 -15 Z',
  // Asia + Middle East + India + SE Asia
  'M 27 -41 L 42 -42 L 42 -66 L 75 -73 L 135 -72 L 175 -66 L 162 -56 L 140 -52 L 132 -40 L 122 -30 L 108 -15 L 103 -1 L 98 -16 L 88 -22 L 77 -8 L 68 -24 L 58 -25 L 48 -30 L 58 -22 L 45 -13 L 35 -29 Z',
  // Japan & Maritime SE Asia islands
  'M 130 -32 L 142 -36 L 145 -44 L 139 -43 L 130 -34 Z M 96 -5 L 106 6 L 118 8 L 115 2 L 104 -2 Z M 120 -18 L 126 -14 L 124 -8 L 120 -12 Z',
  // Australia & New Zealand
  'M 114 22 L 130 12 L 143 11 L 153 27 L 147 38 L 134 33 L 115 34 Z M 166 46 L 178 36 L 176 42 L 168 47 Z'
];

let _cachedGeoJson = null;

async function ensureMapData() {
  const res = await fetch('/api/v1/map/geojson', { headers: window.atlasHeaders() });
  _cachedGeoJson = await res.json();
  return _cachedGeoJson;
}

async function renderWorldMap(forceReload = false) {
  if (!_cachedGeoJson || forceReload) await ensureMapData();
  const famFilter = document.getElementById('map-family').value;
  const regFilter = document.getElementById('map-region').value;
  const colorBy = document.getElementById('map-color-by').value;

  const features = (_cachedGeoJson.features || []).filter(f => {
    const p = f.properties;
    if (famFilter && p.family_code !== famFilter) return false;
    if (regFilter && p.region_code !== regFilter) return false;
    return true;
  });

  // De-overlap points sharing the same coordinates using a golden-angle spiral
  const coordCounts = {};
  const plotted = features.map(f => {
    const [lon, lat] = f.geometry.coordinates;
    const key = `${lon.toFixed(1)},${lat.toFixed(1)}`;
    const idx = coordCounts[key] || 0;
    coordCounts[key] = idx + 1;
    const angle = idx * 2.39996;
    const radius = idx === 0 ? 0 : 2.8 + Math.sqrt(idx) * 2.2;
    return {
      ...f,
      px: lon + Math.cos(angle) * radius,
      py: -lat + Math.sin(angle) * radius
    };
  });

  const svg = document.getElementById('world-map-svg');
  let grid = '';
  for (let x = -180; x <= 180; x += 30) {
    grid += `<line x1="${x}" y1="-85" x2="${x}" y2="85" stroke="var(--map-stroke)" stroke-opacity="0.28" stroke-width="0.35"/>`;
  }
  for (let y = -60; y <= 60; y += 30) {
    grid += `<line x1="-180" y1="${y}" x2="180" y2="${y}" stroke="var(--map-stroke)" stroke-opacity="0.28" stroke-width="0.35"/>`;
  }
  const land = CONTINENT_PATHS.map(d =>
    `<path d="${d}" fill="var(--map-land)" stroke="var(--map-stroke)" stroke-width="0.6"/>`
  ).join('');

  const pins = plotted.map(f => {
    const p = f.properties;
    let fill = FAMILY_COLORS[p.family_code] || '#14b8a6';
    if (colorBy === 'grade') fill = GRADE_COLORS[p.evidence_grade] || '#94a3b8';
    if (colorBy === 'precision') fill = p.spatial_precision === 'EXACT_POINT' ? '#14b8a6' : '#eab308';
    const r = p.spatial_precision === 'EXACT_POINT' ? 3.5 : 3.0;
    const strokeDash = p.spatial_precision === 'EXACT_POINT' ? '' : 'stroke-dasharray="1.4 0.8"';
    return `
      <g class="map-pin" style="cursor:pointer"
         onclick="window.openDossier('${p.code}')"
         onmouseenter="window.showMapTooltip(event, '${p.code}')"
         onmousemove="window.moveTooltip(event)"
         onmouseleave="window.hideTooltip()">
        <circle cx="${f.px.toFixed(2)}" cy="${f.py.toFixed(2)}" r="${r + 2.2}" fill="${fill}" fill-opacity="0.20"/>
        <circle cx="${f.px.toFixed(2)}" cy="${f.py.toFixed(2)}" r="${r}" fill="${fill}" stroke="#0b1120" stroke-width="0.65" ${strokeDash}/>
      </g>
    `;
  }).join('');

  svg.innerHTML = grid + land + pins;

  // Legend
  const legendEl = document.getElementById('map-legend');
  if (colorBy === 'family') {
    const famNames = {
      'NAR-000001': 'آفرینش', 'NAR-000002': 'سیل بزرگ', 'NAR-000003': 'جهان مردگان',
      'NAR-000004': 'آتش و دانش', 'NAR-000005': 'تولد قهرمان', 'NAR-000006': 'نظم و آشوب'
    };
    legendEl.innerHTML = Object.entries(famNames).map(([k, lbl]) =>
      `<span class="badge"><span style="width:8px;height:8px;border-radius:50%;background:${FAMILY_COLORS[k]};display:inline-block;"></span>${lbl}</span>`
    ).join('') + `<span class="muted">(${plotted.length} روایت روی نقشه)</span>`;
  } else if (colorBy === 'grade') {
    legendEl.innerHTML = ['A','B','C','D','U'].map(g =>
      `<span class="badge"><span style="width:8px;height:8px;border-radius:50%;background:${GRADE_COLORS[g]};display:inline-block;"></span>Grade ${g}</span>`
    ).join('');
  } else {
    legendEl.innerHTML = `
      <span class="badge"><span style="width:8px;height:8px;border-radius:50%;background:#14b8a6;display:inline-block;"></span>مختصات مکانی دقیق</span>
      <span class="badge"><span style="width:8px;height:8px;border-radius:50%;background:#eab308;display:inline-block;"></span>تقریب منطقه فرهنگی</span>
    `;
  }

  // Sidebar list
  const listEl = document.getElementById('map-sidebar-list');
  listEl.innerHTML = plotted.map(f => {
    const p = f.properties;
    const col = FAMILY_COLORS[p.family_code] || '#14b8a6';
    return `
      <div class="card-subtle card-clickable" style="padding:8px 10px;" onclick="window.openDossier('${p.code}')">
        <div class="row-between">
          <span class="mono" style="font-weight:700; color:${col}; font-size:11px;">${p.code}</span>
          <span class="badge">${p.region_code} • Grade ${p.evidence_grade}</span>
        </div>
        <div style="font-weight:700; font-size:12px; margin-top:2px;">${p.title_en}</div>
        <div class="muted" style="font-size:11px;">${p.community || '—'} ${p.location_name ? '• ' + p.location_name : ''}</div>
      </div>
    `;
  }).join('') || '<div class="muted">روایتی با این فیلتر یافت نشد.</div>';
}

window.showMapTooltip = function(e, code) {
  if (!_cachedGeoJson) return;
  const f = _cachedGeoJson.features.find(x => x.properties.code === code);
  if (!f) return;
  const p = f.properties;
  window.showTooltip(e, `
    <div class="row-between" style="margin-bottom:4px;">
      <strong class="mono" style="color:var(--primary)">${p.code}</strong>
      <span class="badge badge-gold">Grade ${p.evidence_grade}</span>
    </div>
    <div style="font-weight:700;">${p.title_en}</div>
    <div class="muted" style="font-size:11px; margin-top:2px;">${p.community || '—'} • ${p.region_code}</div>
    <div class="muted" style="font-size:11px;">وضعیت متن: ${p.text_completeness} • دقت مکانی: ${p.spatial_precision === 'EXACT_POINT' ? 'نقطه دقیق' : 'منطقه‌ای'}</div>
    <div style="color:var(--primary); font-size:11px; margin-top:4px;">برای باز کردن پرونده کامل کلیک کنید ◂</div>
  `);
};
