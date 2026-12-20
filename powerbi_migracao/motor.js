// Desenha os visuais migrados do Power BI. O mesmo arquivo serve ao HTML e ao app React: o que muda é só de onde vêm as linhas.
// Motor.visual(el, v, linhas, total, cores): v é o visual do plano; linhas, uma lista de objetos {coluna: valor}.
const Motor = (() => {
  const NS = 'http://www.w3.org/2000/svg', MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];
  const VAZIO = '(Em branco)';
  const num = (v) => (v === null || v === undefined || v === '' || typeof v === 'boolean' || isNaN(Number(v)) ? null : Number(v));
  const br = (x, c) => x.toLocaleString('pt-BR', { minimumFractionDigits: c, maximumFractionDigits: c });
  const el = (tag, attrs = {}, pai = null, txt = null) => {
    const e = document.createElement(tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (txt !== null) e.textContent = txt;
    if (pai) pai.appendChild(e);
    return e;
  };
  const svg = (tag, attrs, pai, txt = null) => {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (txt !== null) e.textContent = txt;
    if (pai) pai.appendChild(e);
    return e;
  };

  function data(v, f) {
    const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(v));
    if (!m) return String(v);
    if (f && f.mes) return `${MESES[m[2] - 1]}/${m[1].slice(2)}`;
    return `${m[3]}/${m[2]}/${m[1]}`;
  }
  function fmt(v, f = {}, curto = false) {
    if (v === null || v === undefined) return '';
    if (f.t === 'data') return data(v, f);
    if (typeof v === 'boolean') return v ? 'Sim' : 'Não';
    const n = num(v);
    if (n === null || f.t === 'texto') return String(v);
    const pre = f.pre || '', suf = f.suf || '';
    if (f.t === 'percentual') return pre + br(n * 100, f.casas ?? 1) + '%';
    if (f.t === 'ano') return String(n);
    const a = Math.abs(n);
    if (curto && a >= 1000) {
      const [d, r] = a >= 1e9 ? [1e9, ' bi'] : a >= 1e6 ? [1e6, ' mi'] : [1e3, ' mil'];
      return pre + br(n / d, a / d >= 100 ? 0 : a / d >= 10 ? 1 : 2) + r + suf;
    }
    return pre + br(n, f.casas ?? (Number.isInteger(n) ? 0 : 2)) + suf;
  }
  const rot = (v, f) => (v === null || v === undefined || v === '' ? VAZIO : fmt(v, f));

  let caixa;
  function dica(ev, titulo, itens) {
    if (!caixa) caixa = el('div', { class: 'pm-dica', role: 'status' }, document.body);
    if (!ev) { caixa.style.display = 'none'; return; }
    caixa.textContent = '';
    el('b', {}, caixa, titulo);
    for (const [cor, n, v] of itens) {
      const d = el('div', {}, caixa), s = el('span', {}, d);
      if (cor) el('i', { style: `background:${cor}` }, s);
      s.appendChild(document.createTextNode(n));
      el('span', {}, d, v);
    }
    caixa.style.display = 'block';
    const r = caixa.getBoundingClientRect();
    caixa.style.left = Math.max(4, Math.min(ev.clientX + 14, innerWidth - r.width - 8)) + 'px';
    caixa.style.top = Math.max(4, Math.min(ev.clientY + 14, innerHeight - r.height - 8)) + 'px';
  }

  function escala(min, max, n = 4) {
    if (min === max) { max = max === 0 ? 1 : Math.max(max, 0); min = Math.min(min, 0); if (min === max) max = min + 1; }
    const bruto = (max - min) / n, p = 10 ** Math.floor(Math.log10(bruto)), passo = [1, 2, 2.5, 5, 10].find((k) => k * p >= bruto) * p;
    const a = Math.floor(min / passo + 1e-9) * passo, b = Math.ceil(max / passo - 1e-9) * passo, marcas = [];
    for (let x = a; x <= b + passo / 2; x += passo) marcas.push(Math.abs(x) < passo / 1e6 ? 0 : x);
    return { a, b, marcas };
  }
  const corta = (s, n) => (s.length > n ? s.slice(0, Math.max(1, n - 1)) + '…' : s);

  /** Linhas → categorias no eixo e uma série por medida, ou por valor da coluna de legenda. */
  function series(v, linhas, cores) {
    const eixos = v.colunas.filter((c) => c.papel === 'eixo'), leg = v.colunas.find((c) => c.papel === 'serie');
    const vals = v.colunas.filter((c) => c.papel === 'valor' || c.papel === 'linha2');
    const nomeCat = (l) => eixos.map((c) => rot(l[c.nome], c.f)).join(' · ') || '';
    const cats = [], iCat = new Map();
    for (const l of linhas) { const k = eixos.map((c) => l[c.nome]).join('¦'); if (!iCat.has(k)) { iCat.set(k, cats.length); cats.push({ nome: nomeCat(l), v: eixos.length ? l[eixos[0].nome] : null }); } }
    const ss = [], iS = new Map();
    for (const l of linhas) {
      const k = iCat.get(eixos.map((c) => l[c.nome]).join('¦'));
      for (const c of vals) {
        const id = leg && c.papel === 'valor' ? c.nome + '¦' + l[leg.nome] : c.nome;
        if (!iS.has(id)) {
          iS.set(id, ss.length);
          ss.push({ nome: leg && c.papel === 'valor' ? rot(l[leg.nome], leg.f) + (vals.filter((x) => x.papel === 'valor').length > 1 ? ' · ' + c.rotulo : '') : c.rotulo, f: c.f, linha: c.papel === 'linha2', ys: [] });
        }
        ss[iS.get(id)].ys[k] = num(l[c.nome]);
      }
    }
    ss.forEach((s, i) => { s.cor = cores[i % cores.length]; for (let k = 0; k < cats.length; k++) s.ys[k] ??= null; });
    return { cats, ss, eixo: eixos[0] };
  }

  function legenda(pai, itens) {
    const d = el('div', { class: 'pm-legenda' }, pai);
    for (const s of itens) { const x = el('span', {}, d); el('i', { style: `background:${s.cor}` }, x); x.appendChild(document.createTextNode(s.nome)); }
  }

  function cartesiano(corpo, v, linhas, cores, W, H) {
    const { cats, ss, eixo } = series(v, linhas, cores), hor = v.tipo === 'barra_h', empilha = v.empilhada, pct = v.pct100;
    if (ss.length > 1) { legenda(corpo, ss); H -= 22; }
    const linhaPura = v.tipo === 'linha' || v.tipo === 'area', barras = ss.filter((s) => !linhaPura && !s.linha), tracos = ss.filter((s) => linhaPura || s.linha);
    const pilha = (grupo) => cats.map((_, k) => { let p = 0, n = 0; const t = grupo.reduce((a, s) => a + Math.abs(s.ys[k] ?? 0), 0) || 1; return grupo.map((s) => { if (s.ys[k] === null) return null; const y = pct ? s.ys[k] / t : s.ys[k]; if (y >= 0) { p += y; return [p - y, p]; } n += y; return [n - y, n]; }); });
    const grupoPilha = linhaPura ? (v.tipo === 'area' && empilha ? tracos : null) : empilha ? barras : null, pz = grupoPilha && pilha(grupoPilha);
    const faixaDe = (grupo, p) => { const ys = p ? p.flat().filter(Boolean).flat() : grupo.flatMap((s) => s.ys).filter((y) => y !== null); return ys.length ? [Math.min(...ys), Math.max(...ys)] : [0, 1]; };
    const sec = tracos.length && barras.length ? tracos : null;       // combo: linha no eixo da direita
    let [mi, ma] = faixaDe(sec ? barras : ss, pz);
    if (!linhaPura || v.tipo === 'area' || mi >= 0 && mi < ma * 0.6) mi = Math.min(0, mi);
    if (!linhaPura) ma = Math.max(0, ma);
    const e1 = escala(mi, ma), e2 = sec && escala(...faixaDe(sec)), f1 = pct ? { t: 'percentual', casas: 0 } : (barras[0] || ss[0]).f;
    const g = svg('svg', { viewBox: `0 0 ${W} ${H}`, width: '100%', height: H, role: 'img', 'aria-label': v.titulo || 'gráfico' }, corpo);
    const casasEixo = (f, e) => (f.t === 'percentual' ? { ...f, casas: Math.abs((e.marcas[1] - e.marcas[0]) * 100 % 1) > 1e-6 ? 1 : 0 } : f);
    const tx = (x, f, e) => fmt(x, casasEixo(f, e), true);
    const larg = (xs) => Math.max(...xs.map((s) => s.length)) * 6.6 + 12;
    const maxCat = hor ? Math.min(W * 0.35, larg(cats.map((c) => c.nome))) : 0;
    const L = hor ? maxCat : larg(e1.marcas.map((m) => tx(m, f1, e1))), R = e2 ? larg(e2.marcas.map((m) => tx(m, sec[0].f, e2))) : 18, T = barras.length === 1 && !empilha && !sec && !hor ? 18 : 8, B = 22;
    const pw = W - L - R, ph = H - T - B, Y = (y, e = e1) => T + ph - ((y - e.a) / (e.b - e.a)) * ph, Xv = (x) => L + ((x - e1.a) / (e1.b - e1.a)) * pw;
    for (const m of e1.marcas) {
      if (hor) { svg('line', { x1: Xv(m), x2: Xv(m), y1: T, y2: T + ph, class: m === 0 ? 'pm-zero' : 'pm-grade' }, g); svg('text', { x: Xv(m), y: H - 6, 'text-anchor': 'middle', class: 'pm-eixo' }, g, tx(m, f1, e1)); }
      else { svg('line', { x1: L, x2: W - R, y1: Y(m), y2: Y(m), class: m === 0 ? 'pm-zero' : 'pm-grade' }, g); svg('text', { x: L - 6, y: Y(m) + 4, 'text-anchor': 'end', class: 'pm-eixo' }, g, tx(m, f1, e1)); }
    }
    if (e2) for (const m of e2.marcas) svg('text', { x: W - R + 6, y: Y(m, e2) + 4, class: 'pm-eixo' }, g, tx(m, sec[0].f, e2));
    const tempo = linhaPura && !sec && eixo && eixo.f.t === 'data' && cats.every((c) => c.v), t0 = tempo && Date.parse(cats[0].v), t1 = tempo && Date.parse(cats[cats.length - 1].v);
    const n = cats.length, passo = (hor ? ph : pw) / n;
    const C = (k) => (tempo && t1 > t0 ? L + 6 + ((Date.parse(cats[k].v) - t0) / (t1 - t0)) * (pw - 12) : (hor ? T : L) + passo * (k + 0.5));
    const cada = hor ? Math.ceil(13 / passo) : Math.max(1, Math.ceil((Math.max(...cats.map((c) => Math.min(c.nome.length, 22))) * 6 + 10) / passo));
    cats.forEach((c, k) => {
      if (k % cada) return;
      if (hor) svg('text', { x: L - 6, y: C(k) + 4, 'text-anchor': 'end', class: 'pm-eixo' }, g, corta(c.nome, Math.floor(maxCat / 6.2)));
      else svg('text', { x: Math.min(Math.max(C(k), Math.min(c.nome.length, 22) * 3.1), W - R), y: H - 6, 'text-anchor': 'middle', class: 'pm-eixo' }, g, corta(c.nome, 22));
    });
    const nb = empilha ? 1 : barras.length, gr = Math.min(passo * 0.72, 64 * nb), bw = Math.max(1, gr / nb);
    barras.forEach((s, i) => s.ys.forEach((y, k) => {
      if (y === null) return;
      const [a, b] = empilha ? pz[k][i] : [0, y], ini = C(k) - gr / 2 + (empilha ? 0 : i * bw), esp = Math.max(1, bw - (nb > 1 ? 1 : 0));
      const r = hor ? { x: Math.min(Xv(a), Xv(b)), width: Math.max(0.5, Math.abs(Xv(b) - Xv(a))), y: ini, height: esp } : { x: ini, width: esp, y: Math.min(Y(a), Y(b)), height: Math.max(0.5, Math.abs(Y(b) - Y(a))) };
      svg('rect', { ...r, fill: s.cor, rx: empilha ? 0 : Math.min(2, esp / 3) }, g);
      if (!empilha && barras.length === 1 && !sec) {
        const t = fmt(y, s.f, true);
        if (hor) { if (Xv(b) + t.length * 6.2 + 6 < W) svg('text', { x: Xv(Math.max(0, b)) + 4, y: C(k) + 4, class: 'pm-valor' }, g, t); }
        else if (passo > t.length * 6.4 && Y(Math.max(b, 0)) - 4 > 8) svg('text', { x: C(k), y: Y(Math.max(b, 0)) - 4, 'text-anchor': 'middle', class: 'pm-valor' }, g, t);
      }
    }));
    tracos.forEach((s, i) => {
      const e = sec ? e2 : e1, topo = (k) => (pz && linhaPura ? pz[k][i] && pz[k][i][1] : s.ys[k]);
      const trechos = []; let at = null;
      cats.forEach((_, k) => { if (topo(k) === null || topo(k) === undefined) { at = null; return; } if (!at) trechos.push((at = [])); at.push(k); });
      for (const t of trechos) {
        const d = t.map((k, j) => `${j ? 'L' : 'M'}${C(k).toFixed(1)},${Y(topo(k), e).toFixed(1)}`).join('');
        if (v.tipo === 'area') svg('path', { d: d + [...t].reverse().map((k) => `L${C(k).toFixed(1)},${Y(pz ? pz[k][i][0] : Math.max(0, e.a), e).toFixed(1)}`).join('') + 'Z', fill: s.cor, 'fill-opacity': pz ? 0.75 : 0.18 }, g);
        svg('path', { d, fill: 'none', stroke: s.cor, 'stroke-width': 2, 'stroke-linejoin': 'round' }, g);
        if (t.length === 1 || cats.length <= 14) for (const k of t) svg('circle', { cx: C(k), cy: Y(topo(k), e), r: 3, fill: s.cor }, g);
      }
    });
    const mira = svg('line', { class: 'pm-mira', y1: T, y2: T + ph, x1: -9, x2: -9 }, g), alvo = svg('rect', { x: hor ? 0 : L, y: T, width: hor ? W : pw, height: ph, fill: 'transparent' }, g);
    alvo.addEventListener('pointermove', (ev) => {
      const r = g.getBoundingClientRect(), p = hor ? ((ev.clientY - r.top) / r.height) * H : ((ev.clientX - r.left) / r.width) * W;
      let k = 0; for (let j = 1; j < n; j++) if (Math.abs(C(j) - p) < Math.abs(C(k) - p)) k = j;
      if (!hor) { mira.setAttribute('x1', C(k)); mira.setAttribute('x2', C(k)); }
      dica(ev, cats[k].nome, ss.filter((s) => s.ys[k] !== null).map((s) => [s.cor, s.nome, fmt(s.ys[k], s.f)]));
    });
    alvo.addEventListener('pointerleave', () => { dica(null); mira.setAttribute('x1', -9); mira.setAttribute('x2', -9); });
  }

  function pizza(corpo, v, linhas, cores, W, H) {
    const { cats, ss } = series(v, linhas, cores), um = ss.length === 1;
    const fat = (um ? cats.map((c, k) => ({ nome: c.nome, y: ss[0].ys[k] })) : ss.map((s) => ({ nome: s.nome, y: s.ys[0] }))).filter((x) => x.y > 0).map((x, i) => ({ ...x, cor: cores[i % cores.length] }));
    legenda(corpo, fat); H -= 24;
    const t = fat.reduce((a, x) => a + x.y, 0), g = svg('svg', { viewBox: `0 0 ${W} ${H}`, width: '100%', height: H, role: 'img', 'aria-label': v.titulo || 'gráfico' }, corpo);
    const cx = W / 2, cy = H / 2, r = Math.min(W, H) / 2 - 8, ri = v.rosca ? r * 0.6 : 0; let a = -Math.PI / 2;
    for (const x of fat) {
      const b = a + (x.y / t) * Math.PI * 2 * 0.99999, P = (q, w) => `${cx + q * Math.cos(w)},${cy + q * Math.sin(w)}`, g1 = b - a > Math.PI ? 1 : 0;
      const p = svg('path', { d: `M${P(r, a)}A${r},${r} 0 ${g1} 1 ${P(r, b)}L${P(ri, b)}${ri ? `A${ri},${ri} 0 ${g1} 0 ${P(ri, a)}` : ''}Z`, fill: x.cor, class: 'pm-fatia' }, g), m = (a + b) / 2, part = x.y / t;
      p.addEventListener('pointermove', (ev) => dica(ev, x.nome, [[x.cor, fmt(x.y, ss[0].f), br(part * 100, 1) + '%']]));
      p.addEventListener('pointerleave', () => dica(null));
      if (part > 0.06) svg('text', { x: cx + (r + ri) / 2 * Math.cos(m) * (ri ? 1 : 1.2), y: cy + (r + ri) / 2 * Math.sin(m) * (ri ? 1 : 1.2) + 4, 'text-anchor': 'middle', class: 'pm-fat' }, g, br(part * 100, 0) + '%');
      a = b;
    }
  }

  function dispersao(corpo, v, linhas, cores, W, H) {
    const de = (p) => v.colunas.find((c) => c.papel === p), cx = de('x'), cy = de('valor'), ct = de('tamanho'), cs = de('serie'), ce = v.colunas.filter((c) => c.papel === 'eixo');
    const ps = linhas.map((l) => ({ l, x: num(l[cx.nome]), y: num(l[cy.nome]), t: ct ? num(l[ct.nome]) : null })).filter((p) => p.x !== null && p.y !== null);
    const nomes = cs ? [...new Set(ps.map((p) => rot(p.l[cs.nome], cs.f)))] : [], cor = (p) => cores[cs ? nomes.indexOf(rot(p.l[cs.nome], cs.f)) % cores.length : 0];
    if (nomes.length) { legenda(corpo, nomes.map((n, i) => ({ nome: n, cor: cores[i % cores.length] }))); H -= 22; }
    if (!ps.length) return;
    const lim = (k) => [Math.min(...ps.map((p) => p[k])), Math.max(...ps.map((p) => p[k]))], ex = escala(...lim('x')), ey = escala(...lim('y')), L = 60, B = 36, T = 8, R = 12, mt = Math.max(...ps.map((p) => p.t || 0)) || 1;
    const X = (x) => L + ((x - ex.a) / (ex.b - ex.a)) * (W - L - R), Y = (y) => H - B - ((y - ey.a) / (ey.b - ey.a)) * (H - B - T);
    const g = svg('svg', { viewBox: `0 0 ${W} ${H}`, width: '100%', height: H, role: 'img', 'aria-label': v.titulo || 'gráfico' }, corpo);
    for (const m of ey.marcas) { svg('line', { x1: L, x2: W - R, y1: Y(m), y2: Y(m), class: 'pm-grade' }, g); svg('text', { x: L - 6, y: Y(m) + 4, 'text-anchor': 'end', class: 'pm-eixo' }, g, fmt(m, cy.f, true)); }
    for (const m of ex.marcas) svg('text', { x: X(m), y: H - B + 16, 'text-anchor': 'middle', class: 'pm-eixo' }, g, fmt(m, cx.f, true));
    svg('text', { x: (L + W) / 2, y: H - 4, 'text-anchor': 'middle', class: 'pm-eixo' }, g, cx.rotulo);
    for (const p of ps) {
      const c = svg('circle', { cx: X(p.x), cy: Y(p.y), r: ct ? 4 + 16 * Math.sqrt(Math.max(0, p.t) / mt) : 5, fill: cor(p), 'fill-opacity': 0.7, class: 'pm-ponto' }, g);
      c.addEventListener('pointermove', (ev) => dica(ev, ce.map((q) => rot(p.l[q.nome], q.f)).join(' · ') || v.titulo, [cx, cy, ct].filter(Boolean).map((q) => [null, q.rotulo, fmt(p.l[q.nome], q.f)])));
      c.addEventListener('pointerleave', () => dica(null));
    }
  }

  function tabela(corpo, v, linhas, total) {
    const cols = v.colunas.filter((c) => c.papel !== 'coluna'), cc = v.colunas.filter((c) => c.papel === 'coluna'), wrap = el('div', { class: 'pm-rolagem', tabindex: '0' }, corpo), t = el('table', {}, wrap);
    const cab = el('thead', {}, t), cor = el('tbody', {}, t), n = (c) => (c.papel === 'valor' ? 'n' : '');
    const cel = (l, c) => (c.papel === 'valor' ? fmt(l[c.nome], c.f) : rot(l[c.nome], c.f));
    if (!cc.length) {
      const h = el('tr', {}, cab); cols.forEach((c) => el('th', { class: n(c), scope: 'col', ...(c.descricao ? { title: c.descricao } : {}) }, h, c.rotulo));
      let ordem = null;
      const pinta = (ls) => { cor.textContent = ''; for (const l of ls) { const r = el('tr', {}, cor); cols.forEach((c) => el('td', { class: n(c) }, r, cel(l, c))); } };
      [...h.children].forEach((th, i) => { th.tabIndex = 0; const ir = () => { const c = cols[i].nome; ordem = ordem && ordem[0] === c ? [c, -ordem[1]] : [c, cols[i].papel === 'valor' ? -1 : 1]; pinta([...linhas].sort((a, b) => { const x = a[c], y = b[c]; if (x === null || y === null) return x === y ? 0 : x === null ? 1 : -1; const p = num(x), q = num(y); return (p !== null && q !== null ? p - q : String(x).localeCompare(String(y), 'pt-BR')) * ordem[1]; })); }; th.onclick = ir; th.onkeydown = (e) => { if (e.key === 'Enter') ir(); }; });
      pinta(linhas);
      if (total && total.length) { const r = el('tr', {}, el('tfoot', {}, t)); cols.forEach((c, i) => el('td', { class: n(c) }, r, c.papel === 'valor' ? fmt(total[0][c.nome], c.f) : i === 0 ? 'Total' : '')); }
      return;
    }
    const lin = cols.filter((c) => c.papel === 'linha'), val = cols.filter((c) => c.papel === 'valor'), ch = (l, q) => q.map((c) => rot(l[c.nome], c.f)).join(' · ');
    const ks = [...new Map([...linhas].sort((a, b) => { for (const c of cc) { const x = a[c.nome], y = b[c.nome]; if (x !== y) return num(x) !== null && num(y) !== null ? num(x) - num(y) : String(x).localeCompare(String(y), 'pt-BR'); } return 0; }).map((l) => [ch(l, cc), 1])).keys()];
    const m = new Map(); for (const l of linhas) { const k = ch(l, lin); if (!m.has(k)) m.set(k, { l, c: {} }); m.get(k).c[ch(l, cc)] = l; }
    const h = el('tr', {}, cab); lin.forEach((c) => el('th', { scope: 'col' }, h, c.rotulo)); ks.forEach((k) => val.forEach((c) => el('th', { class: 'n', scope: 'col' }, h, val.length > 1 ? `${k} · ${c.rotulo}` : k)));
    for (const { l, c } of m.values()) { const r = el('tr', {}, cor); lin.forEach((q) => el('td', {}, r, rot(l[q.nome], q.f))); ks.forEach((k) => val.forEach((q) => el('td', { class: 'n' }, r, c[k] ? fmt(c[k][q.nome], q.f) : ''))); }
    if (total && total.length) { const tt = {}; total.forEach((l) => { tt[ch(l, cc)] = l; }); const r = el('tr', {}, el('tfoot', {}, t)); lin.forEach((_, i) => el('td', {}, r, i ? '' : 'Total')); ks.forEach((k) => val.forEach((q) => el('td', { class: 'n' }, r, tt[k] ? fmt(tt[k][q.nome], q.f) : ''))); }
  }

  function visual(alvo, v, linhas, total, cores) {
    alvo.textContent = '';
    if (v.tipo === 'texto') { v.texto.forEach((t, i) => el(i === 0 && v.texto.length > 1 ? 'h2' : 'p', { class: 'pm-texto' }, alvo, t)); return; }
    const sub = v.sub_coluna && linhas && linhas[0] ? linhas[0][v.sub_coluna] : v.subtitulo;
    const topo = el('div', { class: 'pm-topo' }, alvo);
    if (v.titulo) el('h3', {}, topo, v.titulo);
    if (sub && v.tipo !== 'kpi') el('p', { class: 'pm-sub' }, topo, sub);
    if (v.pendente) { el('p', { class: 'pm-pendente' }, alvo, 'Não convertido: ' + v.pendente); return; }
    const corpo = el('div', { class: 'pm-corpo' }, alvo);
    if (!linhas || !linhas.length) { el('p', { class: 'pm-sub' }, corpo, linhas ? 'Sem dado para este filtro.' : 'Ainda sem números: falta consultar o Databricks.'); return; }
    if (v.tipo === 'kpi') {
      const vs = v.colunas.filter((c) => c.papel === 'valor'), d = el('div', { class: 'pm-kpis' }, corpo);
      for (const c of vs) {
        const x = el('div', {}, d), y = linhas[0][c.nome], b = el('div', { class: 'pm-kpi' }, x, y === null || y === undefined ? VAZIO : fmt(y, c.f, true));
        b.title = fmt(y, c.f) + (c.descricao ? ' · ' + c.descricao : '');
        if (vs.length > 1 || !v.titulo) el('div', { class: 'pm-sub' }, x, c.rotulo);
      }
      for (const c of v.colunas.filter((q) => q.papel === 'meta' || q.papel === 'apoio')) el('p', { class: 'pm-sub' }, corpo, `${c.rotulo}: ${fmt(linhas[0][c.nome], c.f, true)}`);
      if (sub) el('p', { class: 'pm-sub' }, corpo, sub);
      return;
    }
    // no celular a página vira uma coluna: o gráfico usa a largura que tem, e não a do original encolhida
    const largo = typeof innerWidth === 'number' && innerWidth <= 800 && alvo.clientWidth ? alvo.clientWidth : v.w;
    const W = Math.max(160, largo - 28), H = Math.max(90, (largo === v.w ? v.h : Math.max(220, Math.min(v.h, 320))) - 24 - (v.titulo ? 20 : 0) - (sub ? 18 : 0));
    if (v.tipo === 'tabela' || v.tipo === 'matriz') { corpo.style.height = H + 'px'; tabela(corpo, v, linhas, total); }
    else if (v.tipo === 'pizza') pizza(corpo, v, linhas, cores, W, H);
    else if (v.tipo === 'dispersao') dispersao(corpo, v, linhas, cores, W, H);
    else cartesiano(corpo, v, linhas, cores, W, H);
  }
  return { visual, fmt, num, rot, escala };
})();
