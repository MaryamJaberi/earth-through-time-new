/* ============================================================================
   Subsystem 08.2 — Force-Directed Interactive Myth & Motif Network (Canvas)
   Draggable nodes, distinct shapes (Circle=Variant, Diamond=Motif, Triangle=Char),
   and clickable Hypothesis Edges inspecting Supporting vs. Contradicting Evidence!
   ============================================================================ */

let _graphSim = {
  nodes: [],
  edges: [],
  center: null,
  rafId: null,
  dragNode: null,
  hoverNode: null,
  selectedId: null,
  width: 800,
  height: 460
};

function jumpGraph(code) {
  document.getElementById('graph-center').value = code;
  loadForceGraph();
}

async function loadForceGraph() {
  const center = document.getElementById('graph-center').value.trim();
  const incChars = document.getElementById('graph-chars').checked;
  const qs = new URLSearchParams();
  if (center) qs.set('center', center);
  qs.set('include_characters', incChars ? 'true' : 'false');

  const data = await (await fetch('/api/v1/graph?' + qs.toString(), { headers: window.atlasHeaders() })).json();
  initGraphSimulation(data);
}

function initGraphSimulation(data) {
  const canvas = document.getElementById('graph-canvas');
  const rect = canvas.getBoundingClientRect();
  const w = Math.max(rect.width || 720, 480);
  const h = 460;
  const dpr = window.devicePixelRatio || 1;
  canvas.width = w * dpr;
  canvas.height = h * dpr;
  canvas.style.height = h + 'px';

  _graphSim.width = w;
  _graphSim.height = h;
  _graphSim.center = data.center;

  const cx = w / 2, cy = h / 2;
  const nodes = data.nodes.map((n, i) => {
    const angle = (i / Math.max(data.nodes.length, 1)) * Math.PI * 2;
    const rad = n.id === data.center ? 0 : (n.type === 'MOTIF' ? 110 : 175);
    return {
      ...n,
      x: cx + Math.cos(angle) * rad + (Math.random() - 0.5) * 18,
      y: cy + Math.sin(angle) * rad + (Math.random() - 0.5) * 18,
      vx: 0, vy: 0,
      r: n.id === data.center ? 13 : (n.type === 'VARIANT' ? 9.5 : (n.type === 'MOTIF' ? 10 : 8))
    };
  });

  const nodeMap = {};
  nodes.forEach(n => { nodeMap[n.id] = n; });
  const edges = data.edges
    .filter(e => nodeMap[e.source] && nodeMap[e.target])
    .map(e => ({ ...e, sNode: nodeMap[e.source], tNode: nodeMap[e.target] }));

  _graphSim.nodes = nodes;
  _graphSim.edges = edges;

  if (_graphSim.rafId) cancelAnimationFrame(_graphSim.rafId);

  let ticks = 0;
  function step() {
    const kRepulse = nodes.length > 45 ? 1100 : 2100;
    const springLen = nodes.length > 45 ? 62 : 95;

    for (let i = 0; i < nodes.length; i++) {
      const a = nodes[i];
      // Gentle gravity toward center
      a.vx += (cx - a.x) * 0.0028;
      a.vy += (cy - a.y) * 0.0028;
      for (let j = i + 1; j < nodes.length; j++) {
        const b = nodes[j];
        let dx = a.x - b.x, dy = a.y - b.y;
        let dist2 = dx * dx + dy * dy + 0.01;
        let dist = Math.sqrt(dist2);
        let force = kRepulse / dist2;
        let fx = (dx / dist) * force, fy = (dy / dist) * force;
        a.vx += fx; a.vy += fy;
        b.vx -= fx; b.vy -= fy;
      }
    }

    edges.forEach(e => {
      const a = e.sNode, b = e.tNode;
      let dx = b.x - a.x, dy = b.y - a.y;
      let dist = Math.sqrt(dx * dx + dy * dy) || 1;
      let diff = (dist - springLen) * 0.026;
      let fx = (dx / dist) * diff, fy = (dy / dist) * diff;
      a.vx += fx; a.vy += fy;
      b.vx -= fx; b.vy -= fy;
    });

    nodes.forEach(n => {
      if (n === _graphSim.dragNode) { n.vx = 0; n.vy = 0; return; }
      n.vx *= 0.84; n.vy *= 0.84;
      n.x = Math.max(24, Math.min(w - 24, n.x + n.vx));
      n.y = Math.max(24, Math.min(h - 24, n.y + n.vy));
    });

    drawGraphCanvas();
    ticks++;
    if (ticks < 240 || _graphSim.dragNode) {
      _graphSim.rafId = requestAnimationFrame(step);
    }
  }

  bindGraphEvents(canvas);
  step();

  // Default inspector summary
  const hypCount = edges.filter(e => e.statement).length;
  document.getElementById('graph-inspector').innerHTML = `
    <div class="card-subtle" style="margin-bottom:10px;">
      <div><strong>مرکز کاوش:</strong> <span class="mono">${data.center || 'کل شبکه پایلوت'}</span></div>
      <div class="muted" style="margin-top:4px;">گره‌ها: <strong>${data.node_count}</strong> • یال‌ها: <strong>${data.edge_count}</strong> • فرضیه‌های تطبیقی: <strong>${hypCount}</strong></div>
    </div>
    <div class="muted" style="font-size:12px;">
      روی هر گره کلیک کنید تا مشخصات و پیوندهایش باز شود، یا روی هر <strong>خط‌چین فرضیه تطبیقی</strong> کلیک کنید تا شواهد مؤید و مخالف آن نمایش داده شود.
    </div>
    ${hypCount ? `
      <h4 style="margin:12px 0 6px;">فرضیه‌های حاضر در این زیرگراف (کلیک کنید):</h4>
      <div style="display:grid; gap:6px;">
        ${edges.filter(e => e.statement).map((e, idx) => `
          <div class="card-subtle card-clickable" style="padding:8px;" onclick="inspectHypothesisEdge('${e.id}')">
            <div class="row-between">
              <span class="mono badge badge-ruby">${e.id}</span>
              <span class="badge badge-gold">${e.origin_model}</span>
            </div>
            <div style="font-size:11.5px; margin-top:4px;">${e.source} ↔ ${e.target} (${e.type})</div>
          </div>
        `).join('')}
      </div>
    ` : ''}
  `;
}

function drawGraphCanvas() {
  const canvas = document.getElementById('graph-canvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const dpr = window.devicePixelRatio || 1;
  const w = _graphSim.width, h = _graphSim.height;
  const styles = getComputedStyle(document.body);
  const bg = styles.getPropertyValue('--map-ocean').trim() || '#070d19';
  const textCol = styles.getPropertyValue('--text').trim() || '#f1f5f9';
  const borderCol = styles.getPropertyValue('--border').trim() || '#334155';

  ctx.save();
  ctx.scale(dpr, dpr);
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, w, h);

  // Draw edges
  _graphSim.edges.forEach(e => {
    const a = e.sNode, b = e.tNode;
    ctx.beginPath();
    ctx.moveTo(a.x, a.y);
    ctx.lineTo(b.x, b.y);
    if (e.statement) {
      ctx.setLineDash([5, 3]);
      ctx.lineWidth = e.id === _graphSim.selectedId ? 3.2 : 2.1;
      ctx.strokeStyle = e.type === 'DISPUTED_RELATIONSHIP' ? '#f43f5e' : (e.type === 'INDEPENDENT_PARALLEL' ? '#38bdf8' : '#eab308');
    } else if (e.type === 'FEATURES_CHARACTER') {
      ctx.setLineDash([2, 2]);
      ctx.lineWidth = 1;
      ctx.strokeStyle = 'rgba(56, 189, 248, 0.35)';
    } else {
      ctx.setLineDash([]);
      ctx.lineWidth = 1.1;
      ctx.strokeStyle = borderCol;
    }
    ctx.stroke();
    ctx.setLineDash([]);
  });

  // Draw nodes
  _graphSim.nodes.forEach(n => {
    const isCenter = n.id === _graphSim.center;
    const isSel = n.id === _graphSim.selectedId || n === _graphSim.hoverNode;
    ctx.save();
    ctx.translate(n.x, n.y);

    if (n.type === 'VARIANT') {
      ctx.beginPath();
      ctx.arc(0, 0, n.r, 0, Math.PI * 2);
      ctx.fillStyle = FAMILY_COLORS[n.family] || '#14b8a6';
      ctx.fill();
      ctx.lineWidth = isCenter || isSel ? 2.6 : 1.2;
      ctx.strokeStyle = isCenter ? '#eab308' : '#0b1120';
      ctx.stroke();
    } else if (n.type === 'MOTIF') {
      ctx.rotate(Math.PI / 4);
      const s = n.r * 1.3;
      ctx.fillStyle = '#eab308';
      ctx.fillRect(-s / 2, -s / 2, s, s);
      ctx.lineWidth = isSel ? 2.2 : 1;
      ctx.strokeStyle = '#0b1120';
      ctx.strokeRect(-s / 2, -s / 2, s, s);
    } else {
      // CHARACTER = Triangle
      ctx.beginPath();
      ctx.moveTo(0, -n.r * 1.1);
      ctx.lineTo(n.r, n.r * 0.9);
      ctx.lineTo(-n.r, n.r * 0.9);
      ctx.closePath();
      ctx.fillStyle = '#38bdf8';
      ctx.fill();
    }
    ctx.restore();

    // Label
    if (_graphSim.nodes.length <= 32 || isCenter || isSel || n.type === 'MOTIF') {
      ctx.font = (isCenter ? 'bold 11.5px ' : '10.5px ') + 'system-ui, sans-serif';
      ctx.fillStyle = textCol;
      ctx.textAlign = 'center';
      const shortLbl = n.type === 'VARIANT' ? n.id : (n.label.length > 22 ? n.label.slice(0, 20) + '…' : n.label);
      ctx.fillText(shortLbl, n.x, n.y + n.r + 12);
    }
  });
  ctx.restore();
}

function inspectHypothesisEdge(edgeId) {
  const e = _graphSim.edges.find(x => x.id === edgeId);
  if (!e) return;
  _graphSim.selectedId = edgeId;
  drawGraphCanvas();
  document.getElementById('graph-inspector').innerHTML = `
    <div class="row-between" style="margin-bottom:8px;">
      <span class="mono badge badge-ruby">${e.id}</span>
      <span class="badge badge-gold">${e.origin_model} (${e.confidence})</span>
    </div>
    <div style="font-weight:700; margin-bottom:6px;">${e.type}</div>
    <div class="row" style="margin-bottom:8px;">
      <button class="btn-sec mono" onclick="window.openDossier('${e.source}')">${e.source}</button>
      <span>↔</span>
      <button class="btn-sec mono" onclick="window.openDossier('${e.target}')">${e.target}</button>
    </div>
    <div class="card-subtle" style="margin-bottom:8px;"><strong>فرضیه:</strong> ${e.statement}</div>
    <div class="card-subtle" style="margin-bottom:8px; border-color:var(--success);">
      <strong style="color:var(--success);">شواهد مؤید:</strong> ${e.supporting_evidence}
    </div>
    <div class="card-subtle" style="border-color:var(--ruby);">
      <strong style="color:var(--ruby);">شواهد و استدلال مخالف:</strong> ${e.contradicting_evidence || '—'}
    </div>
    ${e.similarity_only ? `<div class="banner-warn">⚠ پرچم Similarity-Only: شباهت روایی به‌تنهایی اثبات ارتباط تاریخی نیست.</div>` : ''}
  `;
}

function inspectGraphNode(n) {
  _graphSim.selectedId = n.id;
  drawGraphCanvas();
  const connected = _graphSim.edges.filter(e => e.source === n.id || e.target === n.id);
  document.getElementById('graph-inspector').innerHTML = `
    <div class="row-between" style="margin-bottom:8px;">
      <span class="mono badge badge-primary">${n.id}</span>
      <span class="badge">${n.type}</span>
    </div>
    <h4 style="margin:0 0 6px;">${n.label}</h4>
    ${n.community ? `<div class="muted" style="margin-bottom:8px;">${n.community} • ${n.region || ''} • Grade ${n.grade || '—'}</div>` : ''}
    ${n.thompson ? `<div class="muted" style="margin-bottom:8px;">Thompson: <span class="mono">${n.thompson}</span> ${n.berezkin ? '• Berezkin: <span class="mono">' + n.berezkin + '</span>' : ''}</div>` : ''}
    ${n.native ? `<div class="muted" style="margin-bottom:8px;">نام بومی: ${n.native} (${n.subtype || n.category})</div>` : ''}
    <div class="row" style="margin-bottom:10px;">
      ${n.type === 'VARIANT' ? `<button class="btn" onclick="window.openDossier('${n.id}')">بازکردن پرونده کامل</button>` : ''}
      <button class="btn-sec" onclick="jumpGraph('${n.id}')">تمرکز گراف روی این گره</button>
    </div>
    <div class="muted" style="font-size:11.5px; margin-bottom:6px;">اتصالات مستقیم (${connected.length}):</div>
    <div style="display:grid; gap:5px; max-height:210px; overflow-y:auto;">
      ${connected.map(e => {
        const other = e.source === n.id ? e.target : e.source;
        return `<div class="card-subtle" style="padding:6px 8px; font-size:11.5px;">
          <span class="badge">${e.type}</span> ← <span class="mono" style="cursor:pointer; color:var(--primary);" onclick="jumpGraph('${other}')">${other}</span>
          ${e.id ? `<button class="btn-sec" style="padding:2px 6px; font-size:10.5px; margin-right:6px;" onclick="inspectHypothesisEdge('${e.id}')">شواهد</button>` : ''}
        </div>`;
      }).join('')}
    </div>
  `;
}

function bindGraphEvents(canvas) {
  if (canvas.dataset.bound === '1') return;
  canvas.dataset.bound = '1';

  const getPos = (e) => {
    const r = canvas.getBoundingClientRect();
    return { x: (e.clientX - r.left) * (_graphSim.width / r.width), y: (e.clientY - r.top) * (_graphSim.height / r.height) };
  };

  const hitNode = (x, y) => _graphSim.nodes.find(n => Math.hypot(n.x - x, n.y - y) <= n.r + 5);

  const hitHypEdge = (x, y) => {
    for (const e of _graphSim.edges) {
      if (!e.statement) continue;
      const a = e.sNode, b = e.tNode;
      const len2 = (b.x - a.x) ** 2 + (b.y - a.y) ** 2;
      if (!len2) continue;
      const t = Math.max(0, Math.min(1, ((x - a.x) * (b.x - a.x) + (y - a.y) * (b.y - a.y)) / len2));
      const px = a.x + t * (b.x - a.x), py = a.y + t * (b.y - a.y);
      if (Math.hypot(x - px, y - py) <= 8) return e;
    }
    return null;
  };

  canvas.addEventListener('mousedown', (e) => {
    const p = getPos(e);
    const n = hitNode(p.x, p.y);
    if (n) {
      _graphSim.dragNode = n;
      inspectGraphNode(n);
    } else {
      const he = hitHypEdge(p.x, p.y);
      if (he) inspectHypothesisEdge(he.id);
    }
  });

  canvas.addEventListener('mousemove', (e) => {
    const p = getPos(e);
    if (_graphSim.dragNode) {
      _graphSim.dragNode.x = p.x;
      _graphSim.dragNode.y = p.y;
      drawGraphCanvas();
      return;
    }
    const n = hitNode(p.x, p.y);
    _graphSim.hoverNode = n || null;
    canvas.style.cursor = n || hitHypEdge(p.x, p.y) ? 'pointer' : 'grab';
    if (n) {
      window.showTooltip(e, `<strong class="mono">${n.id}</strong> (${n.type})<br/>${n.label}`);
    } else {
      const he = hitHypEdge(p.x, p.y);
      if (he) {
        window.showTooltip(e, `<strong class="mono">${he.id}</strong> • ${he.origin_model}<br/>${he.source} ↔ ${he.target}<br/><span style="color:var(--primary)">کلیک برای شواهد مؤید و مخالف</span>`);
      } else {
        window.hideTooltip();
      }
    }
    drawGraphCanvas();
  });

  window.addEventListener('mouseup', () => { _graphSim.dragNode = null; });
}
