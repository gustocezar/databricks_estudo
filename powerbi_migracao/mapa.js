// Desenho e listas do mapa. Todo texto do modelo entra por textContent: nome de tabela é dado, nunca HTML.
(() => {
  const D = JSON.parse(document.getElementById('dados').textContent), $ = (x) => document.getElementById(x), T = D.tabelas, L = D.largura;
  const NS = 'http://www.w3.org/2000/svg', nomes = Object.keys(T), pos = JSON.parse(JSON.stringify(D.posicao));
  const el = (t, txt, cls) => { const e = document.createElement(t); if (txt !== undefined) e.textContent = txt; if (cls) e.className = cls; return e; };
  const sv = (t, a, txt) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); if (txt !== undefined) e.textContent = txt; return e; };
  const corta = (s, n) => (s.length > n ? s.slice(0, n - 1) + '…' : s);
  const cor = (s) => { const e = el('span', undefined, 'cor'); e.style.background = D.cores[s]; return e; };
  const fora = new Set(); let busca = '', sel = null, mexeu = false, vista = { x: 0, y: 0, k: 1 };
  $('quando').textContent = `${nomes.length} tabelas e ${D.relacoes.length} relações · ` + (D.catalogo ? `catálogo lido em ${D.catalogo}` : 'catálogo ainda não lido');
  D.avisos.forEach((a) => $('avisos').append(el('li', a)));
  const visivel = (n) => !!T[n] && !fora.has(T[n].situacao) && (!busca || [n, ...T[n].caminho.map((c) => c.objeto)].some((x) => x.toLowerCase().includes(busca)));

  for (const s in D.situacoes) {
    const q = nomes.filter((n) => T[n].situacao === s).length; if (!q) continue;
    const b = el('button'); b.title = D.situacoes[s]; b.setAttribute('aria-pressed', 'true'); b.append(cor(s), el('b', q), el('span', s));
    b.onclick = () => { fora.has(s) ? fora.delete(s) : fora.add(s); b.setAttribute('aria-pressed', String(!fora.has(s))); tudo(); };
    $('filtros').append(b);
  }

  // desenho
  const svg = $('svg'), mundo = sv('g', {}), linhas = sv('g', {}), caixas = sv('g', {}), G = {};
  const defs = sv('defs', {}), seta = sv('marker', { id: 'seta', viewBox: '0 0 10 10', refX: 9, refY: 5, markerWidth: 6, markerHeight: 6, orient: 'auto-start-reverse' });
  seta.append(sv('path', { d: 'M0 0L10 5L0 10z', fill: 'context-stroke' })); defs.append(seta); mundo.append(linhas, caixas); svg.append(defs, mundo);
  const yCol = (n, c) => { const i = T[n].chaves.slice(0, 8).indexOf(c); return pos[n][1] + (i < 0 ? 30 : 66 + 20 * i); };
  function relacao(r) {
    const [a, ca] = r.de, [b, cb] = r.para; if (!pos[a] || !pos[b]) return;
    const y1 = yCol(a, ca), y2 = yCol(b, cb), xa = pos[a][0], xb = pos[b][0]; let x1, x2, d, l1, l2;
    if (Math.abs(xa - xb) < L) { x1 = xa + L; x2 = xb + L; const f = Math.max(x1, x2) + 60; d = `M${x1} ${y1}C${f} ${y1} ${f} ${y2} ${x2} ${y2}`; l1 = l2 = 1; }
    else { const dir = xb > xa; x1 = dir ? xa + L : xa; x2 = dir ? xb : xb + L; const m = (x1 + x2) / 2; d = `M${x1} ${y1}C${m} ${y1} ${m} ${y2} ${x2} ${y2}`; l1 = dir ? 1 : -1; l2 = -l1; }
    const apaga = !visivel(a) || !visivel(b) || (sel && sel !== a && sel !== b), g = sv('g', apaga ? { class: 'apaga' } : {}), conf = r.situacao.startsWith('relação declarada') || r.situacao.startsWith('chave confere');
    const p = sv('path', { d, class: `rel${conf ? ' ok' : ''}${r.ativa ? '' : ' ina'}`, 'marker-start': 'url(#seta)' }); if (r.dois_lados) p.setAttribute('marker-end', 'url(#seta)');
    if (!r.dois_lados) { p.removeAttribute('marker-start'); }
    p.append(sv('title', {}, `${r.de.join('.')} → ${r.para.join('.')}: ${r.situacao}. ${r.motivo}`));
    g.append(p, sv('text', { x: x1 + 9 * l1, y: y1 - 6, class: 'ponta', 'text-anchor': l1 > 0 ? 'start' : 'end' }, 'N'), sv('text', { x: x2 + 9 * l2, y: y2 - 6, class: 'ponta', 'text-anchor': l2 > 0 ? 'start' : 'end' }, r.mm ? 'N' : '1'));
    linhas.append(g);
  }
  function caixa(n) {
    const t = T[n], h = D.altura[n], g = sv('g', { class: 'caixa', tabindex: 0, role: 'button', 'aria-label': `${n}: ${t.situacao}` });
    g.append(sv('rect', { class: 'f', width: L, height: h, rx: 9 }), sv('rect', { width: 7, height: h, rx: 3, fill: D.cores[t.situacao] }), sv('text', { x: 18, y: 25, class: 't' }, corta(n, 27)), sv('text', { x: 18, y: 44, class: 's' }, t.situacao));
    t.chaves.slice(0, 8).forEach((c, i) => g.append(sv('text', { x: 18, y: 70 + 20 * i, class: 'k' }, corta(i === 7 && t.chaves.length > 8 ? `e mais ${t.chaves.length - 7}` : c, 32))));
    g.append(sv('title', {}, n)); caixas.append(g); G[n] = g;
    g.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); escolher(n); } };
    g.onpointerdown = (e) => { e.stopPropagation(); const p0 = [e.clientX, e.clientY], q0 = [...pos[n]]; let andou = false; g.setPointerCapture(e.pointerId);
      g.onpointermove = (m) => { const dx = m.clientX - p0[0], dy = m.clientY - p0[1]; if (Math.abs(dx) + Math.abs(dy) > 4) andou = true; if (andou) { pos[n] = [q0[0] + dx / vista.k, q0[1] + dy / vista.k]; desenhar(); } };
      g.onpointerup = g.onpointercancel = () => { g.onpointermove = g.onpointerup = g.onpointercancel = null; if (!andou) escolher(n); }; };
  }
  function desenhar() {
    linhas.replaceChildren(); D.relacoes.forEach(relacao);
    const perto = new Set([sel]); if (sel) D.relacoes.forEach((r) => { if (r.de[0] === sel) perto.add(r.para[0]); if (r.para[0] === sel) perto.add(r.de[0]); });
    nomes.forEach((n) => { G[n].setAttribute('transform', `translate(${pos[n][0]} ${pos[n][1]})`); G[n].setAttribute('class', `caixa${sel === n ? ' sel' : ''}${!visivel(n) || (sel && !perto.has(n)) ? ' apaga' : ''}`); });
  }
  const mover = () => mundo.setAttribute('transform', `translate(${vista.x} ${vista.y}) scale(${vista.k})`);
  function caber() {
    const r = $('quadro').getBoundingClientRect(); if (!r.width || !nomes.length) return;
    const x0 = Math.min(...nomes.map((n) => pos[n][0])), y0 = Math.min(...nomes.map((n) => pos[n][1])), x1 = Math.max(...nomes.map((n) => pos[n][0] + L)) + 70, y1 = Math.max(...nomes.map((n) => pos[n][1] + D.altura[n]));
    const k = Math.min((r.width - 40) / (x1 - x0), (r.height - 40) / (y1 - y0), 1.2); vista = { k, x: (r.width - k * (x1 + x0)) / 2, y: (r.height - k * (y1 + y0)) / 2 }; mover();
  }
  function zoom(f, cx, cy) { mexeu = true; const r = $('quadro').getBoundingClientRect(), x = cx ?? r.width / 2, y = cy ?? r.height / 2, k = Math.min(3, Math.max(.08, vista.k * f)), q = k / vista.k; vista = { k, x: x - (x - vista.x) * q, y: y - (y - vista.y) * q }; mover(); }
  $('mais').onclick = () => zoom(1.25); $('menos').onclick = () => zoom(.8); $('caber').onclick = () => { mexeu = false; caber(); };
  new ResizeObserver(() => { if (!mexeu) caber(); }).observe($('quadro'));
  svg.addEventListener('wheel', (e) => { e.preventDefault(); const r = svg.getBoundingClientRect(); zoom(e.deltaY < 0 ? 1.12 : .89, e.clientX - r.left, e.clientY - r.top); }, { passive: false });
  svg.onpointerdown = (e) => { const p = [e.clientX, e.clientY], v = { ...vista }; let andou = false; svg.setPointerCapture(e.pointerId);
    svg.onpointermove = (m) => { if (Math.abs(m.clientX - p[0]) + Math.abs(m.clientY - p[1]) > 4) andou = true; mexeu = true; vista = { ...v, x: v.x + m.clientX - p[0], y: v.y + m.clientY - p[1] }; mover(); };
    svg.onpointerup = svg.onpointercancel = () => { svg.onpointermove = svg.onpointerup = svg.onpointercancel = null; if (!andou) escolher(null); }; };

  function lista(tit, xs) { const o = [el('h3', tit)], u = el('ul'); xs.forEach((x) => u.append(el('li', x))); o.push(xs.length ? u : el('p', 'nenhum', 'vazio')); return o; }
  function escolher(n) {
    sel = n; desenhar(); const d = $('detalhe'); d.replaceChildren();
    if (!n) { d.append(el('p', 'Escolha uma tabela no desenho.', 'vazio')); return; }
    const t = T[n], s = el('p'); s.append(cor(t.situacao), el('span', ` ${t.situacao}`)); d.append(el('h2', n), s, el('p', t.motivo));
    d.append(...lista('Origem', t.caminho.length ? t.caminho.map((c) => c.objeto + (c.aviso ? ` (${c.aviso})` : '')) : [t.conector + (t.vem_de.length ? `, a partir de ${t.vem_de.join(', ')}` : '')]));
    if (t.junta.length) d.append(...lista('Junta, no Power Query, com', t.junta));
    d.append(...lista('Relações', D.relacoes.filter((r) => r.de[0] === n || r.para[0] === n).map((r) => `${r.de.join('.')} → ${r.para.join('.')}: ${r.situacao}${r.ativa ? '' : ' (inativa)'}`)));
    d.append(...lista('Visuais que a usam', t.usos.length ? t.usos : t.so_filtro ? ['só em filtro'] : t.param_campo ? ['parâmetro de campo: o arquivo não diz quem o usa'] : [])); d.append(el('p', `${t.colunas} colunas · ${t.medidas} medidas`, 'vazio'));
  }

  // listas
  function tabela(alvo, cab, linhas) {
    const w = el('div', undefined, 'rola'), t = el('table'), h = el('tr'); cab.forEach((c) => h.append(el('th', c))); t.append(h);
    linhas.forEach((l) => { const r = el('tr'); l.forEach((c) => { const d = el('td'); d.append(...(Array.isArray(c) ? c : [String(c)])); r.append(d); }); t.append(r); });
    w.append(t); alvo.replaceChildren(linhas.length ? w : el('p', 'Nada com este filtro.', 'vazio'));
  }
  function listas() {
    const v = nomes.filter(visivel), ordem = Object.keys(D.situacoes); v.sort((a, b) => ordem.indexOf(T[a].situacao) - ordem.indexOf(T[b].situacao) || a.localeCompare(b));
    tabela($('tabelas'), ['Tabela do Power BI', 'Situação', 'Por quê', 'Origem', 'Visuais'], v.map((n) => [n, [cor(T[n].situacao), T[n].situacao], T[n].motivo, T[n].caminho.map((c) => c.objeto).join(', ') || T[n].conector, T[n].usos.length || (T[n].so_filtro ? 'só em filtro' : 0)]));
    tabela($('relacoes'), ['De (muitos)', 'Para (um)', 'Ativa', 'No catálogo', 'Detalhe'], D.relacoes.filter((r) => visivel(r.de[0]) || visivel(r.para[0])).map((r) => [r.de.join('.'), r.para.join('.'), r.ativa ? 'sim' : 'não', r.situacao, r.motivo]));
    const a = $('linhagem'); a.replaceChildren();
    const passo = (tit, sub, c) => { const x = el('div', tit); if (sub) x.append(el('small', sub)); if (c) x.style.borderLeftColor = c; return x; };
    v.forEach((n) => (T[n].caminho.length ? T[n].caminho : [null]).forEach((c) => {
      const f = el('div', undefined, 'fluxo'), ps = [];
      if (c) { [...c.niveis].reverse().forEach((ns) => ps.push(passo(ns.join(', '), 'origem'))); ps.push(passo(c.objeto, c.aviso || c.tipo || 'Databricks', D.cores[T[n].situacao])); } else ps.push(passo(T[n].conector, T[n].vem_de.join(', ') || 'origem', D.cores[T[n].situacao]));
      ps.push(passo(n, 'tabela do Power BI'), passo(T[n].param_campo && !T[n].usos.length ? 'uso não identificado (parâmetro de campo)' : `${T[n].usos.length} visual(is)`, corta(T[n].usos.join('; '), 120)));
      ps.forEach((p, i) => { if (i) f.append(el('i', '→')); f.append(p); }); a.append(f);
    }));
    if (!v.length) a.append(el('p', 'Nada com este filtro.', 'vazio'));
  }
  const tudo = () => { desenhar(); listas(); };
  $('busca').oninput = (e) => { busca = e.target.value.trim().toLowerCase(); tudo(); };
  document.querySelectorAll('nav button').forEach((b) => { b.onclick = () => { document.querySelectorAll('nav button').forEach((x) => { x.setAttribute('aria-selected', String(x === b)); $(x.dataset.aba).hidden = x !== b; }); if (b.dataset.aba === 'desenho') caber(); }; });
  nomes.forEach(caixa); escolher(null); listas(); caber();
})();
