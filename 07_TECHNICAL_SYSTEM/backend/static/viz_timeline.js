/* ============================================================================
   Subsystem 08.3 — Dual Historical Timeline (Origin/Oral vs. Written/Manuscript)
   Explicitly prevents conflating estimated narrative origin with earliest writing!
   ============================================================================ */

const TL_MIN_YEAR = -3200;
const TL_MAX_YEAR = 2026;

function yearToPct(y) {
  const clamped = Math.max(TL_MIN_YEAR, Math.min(TL_MAX_YEAR, y));
  return ((clamped - TL_MIN_YEAR) / (TL_MAX_YEAR - TL_MIN_YEAR)) * 100;
}

function fmtYear(y) {
  if (y === null || y === undefined) return '?';
  return y < 0 ? `${Math.abs(y)} BCE` : `${y} CE`;
}

async function loadDualTimeline() {
  const fam = document.getElementById('tl-family').value;
  const reg = document.getElementById('tl-region').value;
  const qs = new URLSearchParams();
  if (fam) qs.set('family', fam);
  if (reg) qs.set('region', reg);

  const data = await (await fetch('/api/v1/timeline?' + qs.toString(), { headers: window.atlasHeaders() })).json();
  const container = document.getElementById('timeline-container');

  const eras = data.era_bands || [];
  const eraHeader = eras.map(e => {
    const l = yearToPct(e.start);
    const w = Math.max(yearToPct(e.end) - l, 2);
    return `<div style="position:absolute; left:${l.toFixed(2)}%; width:${w.toFixed(2)}%; top:0; bottom:0; border-right:1px solid var(--border); padding:4px 6px; font-size:11px; overflow:hidden; white-space:nowrap;" title="${e.label_en} (${fmtYear(e.start)} – ${fmtYear(e.end)})">
      <strong>${e.label_fa}</strong>
      <div class="muted mono" style="font-size:10px;">${fmtYear(e.start)}</div>
    </div>`;
  }).join('');

  const eraGuides = eras.map(e =>
    `<div style="position:absolute; left:${yearToPct(e.start).toFixed(2)}%; top:0; bottom:0; border-left:1px dashed var(--border); opacity:0.45; pointer-events:none;"></div>`
  ).join('');

  const rowsHtml = (data.items || []).map(v => {
    // Track 1: Origin or Ancient Oral Composition (e.g., Rigveda 1500-1000 BCE!)
    const oLo = v.oral_comp_lo ?? v.origin_lo;
    const oHi = v.oral_comp_hi ?? v.origin_hi;
    let originBar = '';
    if (oLo !== null && oHi !== null) {
      const l = yearToPct(oLo);
      const w = Math.max(yearToPct(oHi) - l, 1.1);
      originBar = `<div class="tl-bar-origin" style="left:${l.toFixed(2)}%; width:${w.toFixed(2)}%;"></div>`;
    }

    // Track 2: Written Attestation OR Modern Oral Fieldwork Documentation
    let attestBar = '';
    if (v.written_lo !== null && v.written_hi !== null) {
      const l = yearToPct(v.written_lo);
      const w = Math.max(yearToPct(v.written_hi) - l, 1.1);
      attestBar = `<div class="tl-bar-written" style="left:${l.toFixed(2)}%; width:${w.toFixed(2)}%;"></div>`;
    } else if (v.oral_doc_lo !== null && v.oral_doc_hi !== null) {
      const l = yearToPct(v.oral_doc_lo);
      const w = Math.max(yearToPct(v.oral_doc_hi) - l, 1.1);
      attestBar = `<div class="tl-bar-oral" style="left:${l.toFixed(2)}%; width:${w.toFixed(2)}%;"></div>`;
    }

    // Manuscript Pin
    let msPin = '';
    if (v.ms_lo !== null) {
      const mid = v.ms_hi !== null ? (v.ms_lo + v.ms_hi) / 2 : v.ms_lo;
      msPin = `<div class="tl-ms-pin" style="left:calc(${yearToPct(mid).toFixed(2)}% - 4px);"></div>`;
    }

    const tipHtml = `
      <strong class="mono" style="color:var(--primary)">${v.code}</strong> • ${v.title_en}<br/>
      <span class="muted">${v.community_name || '—'} (${v.region_fa || v.region_code})</span><br/>
      • پیدایش احتمالی: <span class="mono">${fmtYear(v.origin_lo)} – ${fmtYear(v.origin_hi)}</span><br/>
      ${v.oral_comp_lo !== null ? `• سرایش شفاهی کهن (v1.1): <span class="mono">${fmtYear(v.oral_comp_lo)} – ${fmtYear(v.oral_comp_hi)}</span><br/>` : ''}
      • نخستین ثبت مکتوب: <span class="mono">${fmtYear(v.written_lo)} – ${fmtYear(v.written_hi)}</span><br/>
      ${v.oral_doc_lo !== null ? `• ثبت میدانی شفاهی: <span class="mono">${fmtYear(v.oral_doc_lo)} – ${fmtYear(v.oral_doc_hi)}</span><br/>` : ''}
      • نسخه خطی موجود: <span class="mono">${fmtYear(v.ms_lo)} – ${fmtYear(v.ms_hi)}</span><br/>
      • اطمینان تاریخ‌گذاری: <strong>${v.chronological_confidence}</strong>
    `.replace(/'/g, '&#39;').replace(/\n/g, '');

    return `
      <div class="tl-row" onclick="window.openDossier('${v.code}')"
           onmouseenter="window.showTooltip(event, '${tipHtml}')"
           onmousemove="window.moveTooltip(event)"
           onmouseleave="window.hideTooltip()">
        <div class="tl-label">
          <div class="row-between">
            <span class="mono" style="font-weight:700; color:var(--primary);">${v.code}</span>
            <span class="badge" style="font-size:10px;">${v.chronological_confidence}</span>
          </div>
          <div style="font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;" title="${v.title_en}">${v.title_en}</div>
        </div>
        <div class="tl-track" dir="ltr">
          ${eraGuides}
          ${originBar}
          ${attestBar}
          ${msPin}
        </div>
      </div>
    `;
  }).join('');

  container.innerHTML = `
    <div class="timeline-inner">
      <div class="tl-row" style="background:var(--surface); cursor:default; min-height:44px;">
        <div class="tl-label" style="font-weight:700;">روایت / اطمینان زمانی (${data.count})</div>
        <div class="tl-track" dir="ltr" style="height:44px;">${eraHeader}</div>
      </div>
      ${rowsHtml || '<div style="padding:16px;" class="muted">روایتی با این فیلتر یافت نشد.</div>'}
    </div>
  `;
}
