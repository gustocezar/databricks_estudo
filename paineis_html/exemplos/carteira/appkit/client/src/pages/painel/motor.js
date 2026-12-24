/* eslint-disable */
// Gerado por paineis_html/painel_html.py appkit a partir do painel.yml: não edite, gere de novo.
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
  const UNI = { 1: '', 1e3: ' mil', 1e6: ' mi', 1e9: ' bi', 1e12: ' tri' };
  /** Rótulo com a unidade e as casas que o original escolheu; sem escolha, a abreviação automática. */
  function fmtRot(v, f, d) {
    const n = num(v), casas = d && Number.isFinite(d.casas) && d.casas >= 0 && d.casas <= 10 ? d.casas : null;
    if (n === null || !d || (!d.unidade && casas === null) || f.t === 'texto' || f.t === 'data' || f.t === 'ano') return fmt(v, f, true);
    if (f.t === 'percentual') return fmt(v, { ...f, casas: casas ?? f.casas });
    const a = Math.abs(n), u = d.unidade || (a >= 1e9 ? 1e9 : a >= 1e6 ? 1e6 : a >= 1e3 ? 1e3 : 1);
    return (f.pre || '') + br(n / u, casas ?? (u === 1 ? f.casas ?? 0 : 2)) + UNI[u] + (f.suf || '');
  }
  const pinta = (e, d) => {      // letra do original; setProperty recusa sozinho o que não é CSS válido
    if (!e || !d) return e;
    const s = e.style, svgE = e.namespaceURI === NS;
    if (d.cor) s.setProperty(svgE ? 'fill' : 'color', d.cor);
    if (d.tam) { s.setProperty('font-size', d.tam + 'px'); if (!svgE) s.setProperty('line-height', Math.round(d.tam * 1.35) + 'px'); }
    if (d.fonte) s.setProperty('font-family', d.fonte + ',"Segoe UI",system-ui,sans-serif');
    if (d.negrito !== undefined) s.setProperty('font-weight', d.negrito ? 700 : 400);
    if (d.italico) s.setProperty('font-style', 'italic');
    if (d.alinha && !svgE) s.setProperty('text-align', d.alinha);
    if (d.fundo && !svgE) s.setProperty('background-color', d.fundo);
    if (d.quebra && !svgE) s.setProperty('white-space', 'normal');
    return e;
  };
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
    const cm = (v.estilo && v.estilo.cores) || {}, med = Object.entries(cm.medida || {}), soUma = ss.length === 1;
    ss.forEach((s, i) => {      // cor escolhida à mão no original: por valor da legenda, por medida ou a padrão do visual
      const m = med.find(([k]) => k.endsWith('.' + s.nome) || k.endsWith('.' + s.nome + ')'));
      s.cor = (cm.dado || {})[s.nome] || (m && m[1]) || (soUma && cm.padrao) || cores[i % cores.length];
    });
    cats.forEach((c) => { c.cor = (soUma && (cm.dado || {})[c.nome]) || null; });
    ss.forEach((s) => { for (let k = 0; k < cats.length; k++) s.ys[k] ??= null; });
    return { cats, ss, eixo: eixos[0] };
  }

  /** Põe a legenda onde o original põe e devolve o que sobra para o gráfico: {corpo, W, H}. */
  function legenda(pai, itens, v, W, H) {
    const g = (v.estilo && v.estilo.legenda) || {}, pos = g.pos || 'Top', lado = /^(Left|Right)/.test(pos), alt = Math.max(20, Math.round((g.tam || 11.5) * 1.6));
    if (g.mostra === false) return { corpo: pai, W, H };
    const caixa = el('div', { class: 'pm-comleg', style: `flex-direction:${lado ? (pos.startsWith('Left') ? 'row' : 'row-reverse') : pos.startsWith('Bottom') ? 'column-reverse' : 'column'}` }, pai);
    const d = pinta(el('div', { class: 'pm-legenda' + (lado ? ' pm-lado' : ''), 'data-pos': pos }, caixa), g), corpo = el('div', { class: 'pm-area' }, caixa);
    if (!lado) d.style.height = alt + 'px';
    if (/Center$/.test(pos)) d.style[lado ? 'alignContent' : 'justifyContent'] = 'center';
    if (/(Top|Bottom)Right$/.test(pos)) d.style.justifyContent = 'flex-end';
    for (const s of itens) { const x = el('span', {}, d); el('i', { style: `background:${s.cor}` }, x); x.appendChild(document.createTextNode(s.nome)); }
    if (!lado) return { corpo, W, H: H - alt - 2 };
    const larg = Math.min(W * 0.35, Math.max(...itens.map((s) => s.nome.length)) * (g.tam || 11.5) * 0.58 + 26); d.style.width = larg + 'px';
    return { corpo, W: W - larg - 8, H };
  }

  function cartesiano(corpo, v, linhas, cores, W, H) {
    const { cats, ss, eixo } = series(v, linhas, cores), hor = v.tipo === 'barra_h', empilha = v.empilhada, pct = v.pct100;
    const est = v.estilo || {}, fiel = !!v.estilo, ex = est.eixo || {}, em = est.medida || {}, dd = est.dados || {}, tr = est.linha || {}, cabeCat = ex.mostra !== false, cabeVal = em.mostra !== false;
    if (ss.length > 1) ({ corpo, W, H } = legenda(corpo, ss, v, W, H));
    const linhaPura = v.tipo === 'linha' || v.tipo === 'area', barras = ss.filter((s) => !linhaPura && !s.linha), tracos = ss.filter((s) => linhaPura || s.linha);
    const pilha = (grupo) => cats.map((_, k) => { let p = 0, n = 0; const t = grupo.reduce((a, s) => a + Math.abs(s.ys[k] ?? 0), 0) || 1; return grupo.map((s) => { if (s.ys[k] === null) return null; const y = pct ? s.ys[k] / t : s.ys[k]; if (y >= 0) { p += y; return [p - y, p]; } n += y; return [n - y, n]; }); });
    const grupoPilha = linhaPura ? (v.tipo === 'area' && empilha ? tracos : null) : empilha ? barras : null, pz = grupoPilha && pilha(grupoPilha);
    const faixaDe = (grupo, p) => { const ys = p ? p.flat().filter(Boolean).flat() : grupo.flatMap((s) => s.ys).filter((y) => y !== null); return ys.length ? [Math.min(...ys), Math.max(...ys)] : [0, 1]; };
    const sec = tracos.length && barras.length ? tracos : null;       // combo: linha no eixo da direita
    let [mi, ma] = faixaDe(sec ? barras : ss, pz);
    if (!linhaPura || v.tipo === 'area' || mi >= 0 && mi < ma * 0.6) mi = Math.min(0, mi);
    if (!linhaPura) ma = Math.max(0, ma);
    if (!hor && em.titulo) pinta(el('p', { class: 'pm-sub' }, corpo, em.titulo), { cor: em.cor }), H -= 17;
    if (Number.isFinite(em.min)) mi = em.min;
    if (Number.isFinite(em.max) && em.max > mi) ma = em.max;
    const e1 = escala(mi, ma), e2 = sec && escala(...faixaDe(sec)), f1 = pct ? { t: 'percentual', casas: 0 } : (barras[0] || ss[0]).f;
    const g = svg('svg', { viewBox: `0 0 ${W} ${H}`, width: '100%', height: H, role: 'img', 'aria-label': v.titulo || 'gráfico' }, corpo);
    const casasEixo = (f, e) => (f.t === 'percentual' ? { ...f, casas: Math.abs((e.marcas[1] - e.marcas[0]) * 100 % 1) > 1e-6 ? 1 : 0 } : f);
    const tx = (x, f, e) => (em.unidade && f.t === 'numero' ? fmtRot(x, f, { unidade: em.unidade }) : fmt(x, casasEixo(f, e), true));
    const letraC = (ex.tam || 11) / 11, letraV = (em.tam || 11) / 11;
    const larg = (xs, z = 1) => Math.max(...xs.map((s) => s.length)) * 6.6 * z + 12;
    const maxCat = hor && cabeCat ? Math.min(W * 0.35, larg(cats.map((c) => c.nome), letraC)) : 0;
    const L = hor ? maxCat || 4 : cabeVal ? larg(e1.marcas.map((m) => tx(m, f1, e1)), letraV) : 6, R = e2 ? larg(e2.marcas.map((m) => tx(m, sec[0].f, e2))) : hor && cabeVal ? Math.max(18, larg([tx(e1.marcas[e1.marcas.length - 1], f1, e1)], letraV) / 2) : 18, T = barras.length === 1 && !empilha && !sec && !hor && (!fiel || dd.mostra) ? 18 : 8, B = (hor ? cabeVal : cabeCat) ? Math.round(22 * (hor ? letraV : letraC)) : 6;
    const pw = W - L - R, ph = H - T - B, Y = (y, e = e1) => T + ph - ((y - e.a) / (e.b - e.a)) * ph, Xv = (x) => L + ((x - e1.a) / (e1.b - e1.a)) * pw;
    for (const m of e1.marcas) {
      const l = em.grade === false && m !== 0 ? null : svg('line', { ...(hor ? { x1: Xv(m), x2: Xv(m), y1: T, y2: T + ph } : { x1: L, x2: W - R, y1: Y(m), y2: Y(m) }), class: m === 0 ? 'pm-zero' : 'pm-grade' }, g);
      if (l && em.corgrade) l.style.setProperty('stroke', em.corgrade);
      if (cabeVal) pinta(svg('text', hor ? { x: Xv(m), y: H - 6, 'text-anchor': 'middle', class: 'pm-eixo' } : { x: L - 6, y: Y(m) + 4, 'text-anchor': 'end', class: 'pm-eixo' }, g, tx(m, f1, e1)), em);
    }
    if (e2) for (const m of e2.marcas) svg('text', { x: W - R + 6, y: Y(m, e2) + 4, class: 'pm-eixo' }, g, tx(m, sec[0].f, e2));
    const tempo = linhaPura && !sec && eixo && eixo.f.t === 'data' && cats.every((c) => c.v), t0 = tempo && Date.parse(cats[0].v), t1 = tempo && Date.parse(cats[cats.length - 1].v);
    const n = cats.length, passo = (hor ? ph : pw) / n;
    const C = (k) => (tempo && t1 > t0 ? L + 6 + ((Date.parse(cats[k].v) - t0) / (t1 - t0)) * (pw - 12) : (hor ? T : L) + passo * (k + 0.5));
    const cada = hor ? Math.ceil(13 / passo) : Math.max(1, Math.ceil((Math.max(...cats.map((c) => Math.min(c.nome.length, 22))) * 6 * letraC + 10) / passo));
    cats.forEach((c, k) => {
      if (k % cada || !cabeCat) return;
      if (hor) pinta(svg('text', { x: L - 6, y: C(k) + 4, 'text-anchor': 'end', class: 'pm-eixo' }, g, corta(c.nome, Math.floor(maxCat / 6.2 / letraC))), ex);
      else pinta(svg('text', { x: Math.min(Math.max(C(k), Math.min(c.nome.length, 22) * 3.1), W - R), y: H - 6, 'text-anchor': 'middle', class: 'pm-eixo' }, g, corta(c.nome, 22)), ex);
    });
    const nb = empilha ? 1 : barras.length, gr = Math.min(passo * 0.72, 64 * nb), bw = Math.max(1, gr / nb);
    barras.forEach((s, i) => s.ys.forEach((y, k) => {
      if (y === null) return;
      const [a, b] = empilha ? pz[k][i] : [0, y], ini = C(k) - gr / 2 + (empilha ? 0 : i * bw), esp = Math.max(1, bw - (nb > 1 ? 1 : 0));
      const r = hor ? { x: Math.min(Xv(a), Xv(b)), width: Math.max(0.5, Math.abs(Xv(b) - Xv(a))), y: ini, height: esp } : { x: ini, width: esp, y: Math.min(Y(a), Y(b)), height: Math.max(0.5, Math.abs(Y(b) - Y(a))) };
      svg('rect', { ...r, fill: cats[k].cor || s.cor, rx: empilha || fiel ? 0 : Math.min(2, esp / 3), class: 'pm-barra' }, g);
      if (fiel ? dd.mostra && !empilha : !empilha && barras.length === 1 && !sec) {
        const t = fmtRot(y, s.f, dd), meio = ini + esp / 2, texto = (a) => pinta(svg('text', { ...a, class: 'pm-valor' }, g, t), dd);
        if (hor) { if (Xv(b) + t.length * 6.2 + 6 < W) texto({ x: Xv(Math.max(0, b)) + 4, y: meio + 4 }); }
        else if (passo / nb > t.length * 6.4 && Y(Math.max(b, 0)) - 4 > 8) texto({ x: meio, y: Y(Math.max(b, 0)) - 4, 'text-anchor': 'middle' });
      }
    }));
    tracos.forEach((s, i) => {
      const e = sec ? e2 : e1, topo = (k) => (pz && linhaPura ? pz[k][i] && pz[k][i][1] : s.ys[k]);
      const trechos = []; let at = null;
      cats.forEach((_, k) => { if (topo(k) === null || topo(k) === undefined) { at = null; return; } if (!at) trechos.push((at = [])); at.push(k); });
      for (const t of trechos) {
        const d = t.map((k, j) => `${j ? 'L' : 'M'}${C(k).toFixed(1)},${Y(topo(k), e).toFixed(1)}`).join('');
        if (v.tipo === 'area') svg('path', { d: d + [...t].reverse().map((k) => `L${C(k).toFixed(1)},${Y(pz ? pz[k][i][0] : Math.max(0, e.a), e).toFixed(1)}`).join('') + 'Z', fill: s.cor, 'fill-opacity': pz ? 0.75 : 0.18 }, g);
        svg('path', { d, fill: 'none', stroke: s.cor, 'stroke-width': tr.larg > 0 && tr.larg < 20 ? tr.larg : 2, 'stroke-linejoin': 'round' }, g);
        if (fiel && dd.mostra) for (const k of t) if (!(k % cada)) pinta(svg('text', { x: C(k), y: Y(topo(k), e) - 7, 'text-anchor': 'middle', class: 'pm-valor' }, g, fmtRot(s.ys[k], s.f, dd)), dd);
        if (t.length === 1 || (fiel ? tr.marca : cats.length <= 14)) for (const k of t) svg('circle', { cx: C(k), cy: Y(topo(k), e), r: 3, fill: s.cor }, g);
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
    const fat = (um ? cats.map((c, k) => ({ nome: c.nome, y: ss[0].ys[k] })) : ss.map((s) => ({ nome: s.nome, y: s.ys[0] }))).filter((x) => x.y > 0).map((x, i) => ({ ...x, cor: (((v.estilo || {}).cores || {}).dado || {})[x.nome] || cores[i % cores.length] })), dd = (v.estilo || {}).dados || {};
    ({ corpo, W, H } = legenda(corpo, fat, v, W, H));
    const t = fat.reduce((a, x) => a + x.y, 0), g = svg('svg', { viewBox: `0 0 ${W} ${H}`, width: '100%', height: H, role: 'img', 'aria-label': v.titulo || 'gráfico' }, corpo);
    const cx = W / 2, cy = H / 2, r = Math.min(W, H) / 2 - 8, ri = v.rosca ? r * 0.6 : 0; let a = -Math.PI / 2;
    for (const x of fat) {
      const b = a + (x.y / t) * Math.PI * 2 * 0.99999, P = (q, w) => `${cx + q * Math.cos(w)},${cy + q * Math.sin(w)}`, g1 = b - a > Math.PI ? 1 : 0;
      const p = svg('path', { d: `M${P(r, a)}A${r},${r} 0 ${g1} 1 ${P(r, b)}L${P(ri, b)}${ri ? `A${ri},${ri} 0 ${g1} 0 ${P(ri, a)}` : ''}Z`, fill: x.cor, class: 'pm-fatia' }, g), m = (a + b) / 2, part = x.y / t;
      p.addEventListener('pointermove', (ev) => dica(ev, x.nome, [[x.cor, fmt(x.y, ss[0].f), br(part * 100, 1) + '%']]));
      p.addEventListener('pointerleave', () => dica(null));
      if (part > 0.06 && dd.mostra !== false) svg('text', { x: cx + (r + ri) / 2 * Math.cos(m) * (ri ? 1 : 1.2), y: cy + (r + ri) / 2 * Math.sin(m) * (ri ? 1 : 1.2) + 4, 'text-anchor': 'middle', class: 'pm-fat' }, g, br(part * 100, 0) + '%');
      a = b;
    }
  }

  function dispersao(corpo, v, linhas, cores, W, H) {
    const de = (p) => v.colunas.find((c) => c.papel === p), cx = de('x'), cy = de('valor'), ct = de('tamanho'), cs = de('serie'), ce = v.colunas.filter((c) => c.papel === 'eixo');
    const ps = linhas.map((l) => ({ l, x: num(l[cx.nome]), y: num(l[cy.nome]), t: ct ? num(l[ct.nome]) : null })).filter((p) => p.x !== null && p.y !== null);
    const nomes = cs ? [...new Set(ps.map((p) => rot(p.l[cs.nome], cs.f)))] : [], cor = (p) => cores[cs ? nomes.indexOf(rot(p.l[cs.nome], cs.f)) % cores.length : 0];
    if (nomes.length) ({ corpo, W, H } = legenda(corpo, nomes.map((n, i) => ({ nome: n, cor: cores[i % cores.length] })), v, W, H));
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

  const quadro = (corpo, v, W, H) => svg('svg', { viewBox: `0 0 ${W} ${H}`, width: '100%', height: H, role: 'img', 'aria-label': v.titulo || 'gráfico' }, corpo);
  const aoPassar = (e, titulo, itens) => { e.addEventListener('pointermove', (ev) => dica(ev, titulo, itens)); e.addEventListener('pointerleave', () => dica(null)); };
  const larguraTexto = (xs) => Math.max(0, ...xs.map((s) => s.length)) * 6.6 + 12;

  /** Cascata: cada item começa onde o anterior parou; no fim, o total. Percentual não se soma: sai sem o total. */
  const TOTAL = 'color-mix(in srgb,var(--pm-texto) 60%,var(--pm-cartao))';      // cor cheia: a grade não aparece por baixo
  function cascata(corpo, v, linhas, cores, W, H) {
    const { cats, ss } = series(v, linhas, cores), f = ss[0].f, itens = []; let ac = 0;
    cats.forEach((c, k) => { const y = ss[0].ys[k]; if (y === null) return; itens.push({ nome: c.nome, de: ac, ate: ac + y, y, cor: cores[y < 0 ? 1 : 0] }); ac += y; });
    if (!itens.length) return;
    if (f.t !== 'percentual') itens.push({ nome: 'Total', de: 0, ate: ac, y: ac, cor: TOTAL });
    ({ corpo, W, H } = legenda(corpo, [{ nome: 'Aumenta', cor: cores[0] }, { nome: 'Reduz', cor: cores[1] }, ...(f.t === 'percentual' ? [] : [{ nome: 'Total', cor: TOTAL }])], v, W, H));
    const xs = itens.flatMap((i) => [i.de, i.ate]), e = escala(Math.min(0, ...xs), Math.max(0, ...xs)), tx = e.marcas.map((m) => fmt(m, f, true));
    const L = larguraTexto(tx), T = 16, B = 22, pw = W - L - 12, ph = H - T - B, Y = (y) => T + ph - ((y - e.a) / (e.b - e.a)) * ph, g = quadro(corpo, v, W, H), passo = pw / itens.length, bw = Math.min(passo * 0.72, 64);
    e.marcas.forEach((m, i) => { svg('line', { x1: L, x2: W - 12, y1: Y(m), y2: Y(m), class: m === 0 ? 'pm-zero' : 'pm-grade' }, g); svg('text', { x: L - 6, y: Y(m) + 4, 'text-anchor': 'end', class: 'pm-eixo' }, g, tx[i]); });
    const cada = Math.max(1, Math.ceil((Math.max(...itens.map((i) => Math.min(i.nome.length, 22))) * 6 + 10) / passo));
    itens.forEach((i, k) => {
      const c = L + passo * (k + 0.5), t = fmt(i.y, f, true), topo = Y(Math.max(i.de, i.ate));
      const r = svg('rect', { x: c - bw / 2, width: bw, y: topo, height: Math.max(1, Math.abs(Y(i.de) - Y(i.ate))), style: `fill:${i.cor}`, rx: 2, class: 'pm-cascata', 'data-de': i.de, 'data-ate': i.ate }, g);
      aoPassar(r, i.nome, [[i.cor, v.colunas.find((q) => q.papel === 'valor').rotulo, fmt(i.y, f)], [null, 'Acumulado', fmt(i.ate, f)]]);
      if (k < itens.length - 1) svg('line', { x1: c + bw / 2, x2: c + passo - bw / 2, y1: Y(i.ate), y2: Y(i.ate), class: 'pm-liga' }, g);
      if (passo > t.length * 6.4) svg('text', { x: c, y: topo - 4, 'text-anchor': 'middle', class: 'pm-valor' }, g, t);
      if (!(k % cada) && (k === itens.length - 1 || itens.length - 1 - k >= cada || i.nome !== 'Total')) svg('text', { x: c, y: H - 6, 'text-anchor': 'middle', class: 'pm-eixo' }, g, corta(i.nome, 22));
    });
  }

  /** Mapa de calor: uma cor só, do claro ao escuro; célula sem dado fica vazia, e não zero. */
  function calor(corpo, v, linhas, cores, W, H) {
    const { cats, ss } = series(v, linhas, cores), f = ss[0].f, ys = ss.flatMap((s) => s.ys).filter((y) => y !== null), mi = Math.min(...ys), ma = Math.max(...ys);
    if (!ys.length) return;
    const L = Math.min(W * 0.35, larguraTexto(cats.map((c) => c.nome))), T = 20, B = 22, cw = (W - L) / ss.length, ch = (H - T - B) / cats.length, g = quadro(corpo, v, W, H);
    const forca = (y) => (ma === mi ? 60 : 8 + ((y - mi) / (ma - mi)) * 92), tom = (p) => `fill:color-mix(in srgb,${cores[0]} ${p.toFixed(1)}%,var(--pm-cartao))`;
    const pulaX = Math.max(1, Math.ceil((Math.max(...ss.map((s) => Math.min(s.nome.length, 14))) * 6 + 8) / cw)), pulaY = Math.max(1, Math.ceil(13 / ch));
    ss.forEach((s, j) => { if (!(j % pulaX)) svg('text', { x: L + cw * (j + 0.5), y: 13, 'text-anchor': 'middle', class: 'pm-eixo' }, g, corta(s.nome, 14)); });
    cats.forEach((c, i) => {
      if (!(i % pulaY)) svg('text', { x: L - 6, y: T + ch * (i + 0.5) + 4, 'text-anchor': 'end', class: 'pm-eixo' }, g, corta(c.nome, Math.floor(L / 6.2)));
      ss.forEach((s, j) => {
        const y = s.ys[i]; if (y === null) return;
        const p = forca(y), t = fmt(y, f, true), r = svg('rect', { x: L + cw * j + 1, y: T + ch * i + 1, width: Math.max(1, cw - 2), height: Math.max(1, ch - 2), rx: 2, style: tom(p), class: 'pm-celula', 'data-v': y }, g);
        aoPassar(r, `${c.nome} · ${s.nome}`, [[null, v.colunas.find((q) => q.papel === 'valor').rotulo, fmt(y, f)]]);
        if (ch >= 15 && cw > t.length * 6.4 + 4) svg('text', { x: L + cw * (j + 0.5), y: T + ch * (i + 0.5) + 4, 'text-anchor': 'middle', class: 'pm-valor pm-dentro', ...(p > 92 ? { style: 'fill:#fff' } : {}) }, g, t);
      });
    });
    [0, 1, 2, 3, 4].forEach((k) => svg('rect', { x: L + k * 18, y: H - 14, width: 18, height: 8, style: tom(8 + k * 23) }, g));
    svg('text', { x: L + 96, y: H - 6, class: 'pm-eixo' }, g, `${fmt(mi, f, true)} a ${fmt(ma, f, true)}`);
  }

  /** Barra com meta: a barra é o valor, o traço é a meta, os dois na mesma escala. */
  function barraMeta(corpo, v, linhas, cores, W, H) {
    const de = (p) => v.colunas.find((c) => c.papel === p), cv = de('valor'), cm = de('meta'), eixos = v.colunas.filter((c) => c.papel === 'eixo');
    const ps = linhas.map((l) => ({ nome: eixos.map((c) => rot(l[c.nome], c.f)).join(' · '), y: num(l[cv.nome]), m: num(l[cm.nome]) })), xs = ps.flatMap((p) => [p.y, p.m]).filter((x) => x !== null);
    if (!xs.length) return;
    ({ corpo, W, H } = legenda(corpo, [{ nome: cv.rotulo, cor: cores[0] }, { nome: cm.rotulo + ' (traço)', cor: 'var(--pm-texto)' }], v, W, H));
    const e = escala(Math.min(0, ...xs), Math.max(0, ...xs)), L = Math.min(W * 0.35, larguraTexto(ps.map((p) => p.nome))), R = 64, B = 22, ph = H - B - 4, passo = ph / ps.length, h = Math.min(passo * 0.6, 26), X = (x) => L + ((x - e.a) / (e.b - e.a)) * (W - L - R), g = quadro(corpo, v, W, H);
    for (const m of e.marcas) { svg('line', { x1: X(m), x2: X(m), y1: 4, y2: 4 + ph, class: m === 0 ? 'pm-zero' : 'pm-grade' }, g); svg('text', { x: X(m), y: H - 6, 'text-anchor': 'middle', class: 'pm-eixo' }, g, fmt(m, cv.f, true)); }
    const cada = Math.ceil(13 / passo);
    ps.forEach((p, k) => {
      const c = 4 + passo * (k + 0.5);
      if (!(k % cada)) svg('text', { x: L - 6, y: c + 4, 'text-anchor': 'end', class: 'pm-eixo' }, g, corta(p.nome, Math.floor(L / 6.2)));
      if (p.y !== null) svg('rect', { x: Math.min(X(0), X(p.y)), width: Math.max(0.5, Math.abs(X(p.y) - X(0))), y: c - h / 2, height: h, fill: cores[0], rx: 2, class: 'pm-barra' }, g);
      if (p.m !== null) svg('rect', { x: X(p.m) - 1.5, width: 3, y: c - h / 2 - 3, height: h + 6, class: 'pm-meta' }, g);
      if (p.y !== null && !(k % cada)) {      // o número fica colado na barra; só passa do traço quando não cabe antes dele
        const t = fmt(p.y, cv.f, true), fim = X(Math.max(0, p.y)), aperta = p.m !== null && X(p.m) > fim - 4 && X(p.m) < fim + t.length * 6.4 + 10;
        svg('text', { x: (aperta ? X(p.m) : fim) + 7, y: c + 4, class: 'pm-valor' }, g, t);
      }
      aoPassar(svg('rect', { x: 0, width: W, y: c - passo / 2, height: passo, fill: 'transparent' }, g), p.nome, [[cores[0], cv.rotulo, fmt(p.y, cv.f)], [null, cm.rotulo, fmt(p.m, cm.f)], ...(p.y !== null && p.m ? [[null, 'Parte da meta', br((p.y / p.m) * 100, 1) + '%']] : [])]);
    });
  }

  const traco = (g, pts, cor) => {
    let d = '', solto = true;
    for (const p of pts) { if (!p) { solto = true; continue; } d += `${solto ? 'M' : 'L'}${p[0].toFixed(1)},${p[1].toFixed(1)}`; solto = false; }
    svg('path', { d, fill: 'none', stroke: cor, 'stroke-width': 2, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }, g);
  };

  /** Gráficos pequenos lado a lado, todos na mesma escala: a altura se compara de um para o outro. */
  function multiplos(corpo, v, linhas, cores, W, H) {
    const { cats, ss } = series(v, linhas, cores), MAX = 12, mostra = ss.slice(0, MAX), ys = mostra.flatMap((s) => s.ys).filter((y) => y !== null), f = ss[0].f;
    if (!ys.length) return;
    if (ss.length > MAX) { el('p', { class: 'pm-sub' }, corpo, `Mostra ${MAX} de ${ss.length}. Filtre para ver os outros.`); H -= 18; }
    const nc = Math.min(mostra.length, Math.max(1, Math.round(Math.sqrt((mostra.length * W) / (H * 1.8))))), nl = Math.ceil(mostra.length / nc), w = W / nc, h = H / nl, e = escala(Math.min(0, ...ys), Math.max(0, ...ys)), g = quadro(corpo, v, W, H);
    mostra.forEach((s, i) => {
      const x0 = (i % nc) * w + 4, y0 = Math.floor(i / nc) * h, pw = w - 16, T = 20, ph = Math.max(8, h - T - 18), X = (k) => x0 + (cats.length > 1 ? (k / (cats.length - 1)) * pw : pw / 2), Y = (y) => y0 + T + ph - ((y - e.a) / (e.b - e.a)) * ph;
      const ult = s.ys.reduce((a, y, k) => (y === null ? a : k), -1), val = ult < 0 ? '' : fmt(s.ys[ult], f, true);
      svg('text', { x: x0, y: y0 + 13, class: 'pm-valor pm-nome' }, g, corta(s.nome, Math.max(4, Math.floor((pw - val.length * 6.4 - 8) / 6.4))));
      svg('text', { x: x0 + pw, y: y0 + 13, 'text-anchor': 'end', class: 'pm-valor' }, g, val);
      svg('line', { x1: x0, x2: x0 + pw, y1: Y(0), y2: Y(0), class: 'pm-zero' }, g);
      traco(g, s.ys.map((y, k) => (y === null ? null : [X(k), Y(y)])), cores[0]);
      if (ult >= 0) svg('circle', { cx: X(ult), cy: Y(s.ys[ult]), r: 3, fill: cores[0] }, g);
      if (nl === 1 || i >= mostra.length - nc) { svg('text', { x: x0, y: y0 + h - 4, class: 'pm-eixo' }, g, corta(cats[0].nome, 10)); if (cats.length > 1 && pw > 130) svg('text', { x: x0 + pw, y: y0 + h - 4, 'text-anchor': 'end', class: 'pm-eixo' }, g, corta(cats[cats.length - 1].nome, 10)); }
      const a = svg('rect', { x: x0, y: y0, width: pw, height: h, fill: 'transparent' }, g);
      a.addEventListener('pointermove', (ev) => { const r = a.getBoundingClientRect(), k = Math.max(0, Math.min(cats.length - 1, Math.round(((ev.clientX - r.left) / r.width) * (cats.length - 1)))); dica(ev, `${s.nome} · ${cats[k].nome}`, [[cores[0], v.colunas.find((q) => q.papel === 'valor').rotulo, s.ys[k] === null ? VAZIO : fmt(s.ys[k], f)]]); });
      a.addEventListener('pointerleave', () => dica(null));
    });
  }

  /** Cartão com tendência: o último valor, a diferença para o ponto anterior, a meta e o minigráfico. */
  function tendencia(corpo, v, linhas, cores, W, H) {
    const { cats, ss } = series(v, linhas, cores), s = ss[0], cm = v.colunas.find((c) => c.papel === 'meta'), ks = cats.map((_, k) => k).filter((k) => s.ys[k] !== null);
    if (!ks.length) { el('div', { class: 'pm-kpi' }, corpo, VAZIO); return; }
    const u = ks[ks.length - 1], y = s.ys[u], ant = u > 0 ? s.ys[u - 1] : null, topo = el('div', { class: 'pm-tend' }, corpo), b = el('div', { class: 'pm-kpi' }, topo, fmt(y, s.f, true)), txt = [cats[u].nome];
    b.title = fmt(y, s.f);
    if (ant !== null) { const d = y - ant, sinal = d > 0 ? '▲ +' : d < 0 ? '▼ −' : '= '; txt.push(s.f.t === 'percentual' ? `${sinal}${br(Math.abs(d) * 100, 1)} p.p.` : ant !== 0 ? `${sinal}${br(Math.abs(d / ant) * 100, 1)}%` : `${sinal}${fmt(Math.abs(d), s.f, true)}`); }
    if (cm) { const ex = v.colunas.find((c) => c.papel === 'eixo'), l = linhas.find((q) => rot(q[ex.nome], ex.f) === cats[u].nome), m = l ? num(l[cm.nome]) : null; if (m !== null) txt.push(`${cm.rotulo}: ${fmt(m, cm.f, true)}`); }
    el('p', { class: 'pm-sub' }, topo, txt.join(' · '));
    const h = H - 58; if (h < 16 || ks.length < 2) return;
    const ys = ks.map((k) => s.ys[k]), mi = Math.min(...ys), ma = Math.max(...ys), g = quadro(corpo, v, W, h), X = (k) => 4 + (k / (cats.length - 1)) * (W - 8), Y = (q) => (ma === mi ? h / 2 : h - 4 - ((q - mi) / (ma - mi)) * (h - 8));
    traco(g, s.ys.map((q, k) => (q === null ? null : [X(k), Y(q)])), cores[0]);
    svg('circle', { cx: X(u), cy: Y(y), r: 3, fill: cores[0] }, g);
    const a = svg('rect', { x: 0, y: 0, width: W, height: h, fill: 'transparent' }, g);
    a.addEventListener('pointermove', (ev) => { const r = a.getBoundingClientRect(), k = Math.max(0, Math.min(cats.length - 1, Math.round(((ev.clientX - r.left) / r.width) * (cats.length - 1)))); dica(ev, cats[k].nome, [[cores[0], s.nome, s.ys[k] === null ? VAZIO : fmt(s.ys[k], s.f)]]); });
    a.addEventListener('pointerleave', () => dica(null));
  }

  function tabela(corpo, v, linhas, total) {
    const est = v.estilo || {};
    if ((est.total || {}).mostra === false) total = null;
    tabelaCrua(corpo, v, linhas, total);
    if (!v.estilo) return;
    const t = corpo.querySelector('table'), ln = est.linhas || {}, z = est.celula || {};
    t.classList.add('pm-fiel');
    t.querySelectorAll('thead th').forEach((e) => pinta(e, { negrito: false, ...est.cab }));
    t.querySelectorAll('tbody tr').forEach((r, i) => [...r.children].forEach((e) => pinta(e, { ...z, fundo: i % 2 && z.fundo2 ? z.fundo2 : z.fundo })));
    t.querySelectorAll('tfoot td').forEach((e) => pinta(e, { ...z, ...est.total }));
    t.querySelectorAll('th,td').forEach((e) => {
      if (ln.h === false) e.style.borderBottom = 'none'; else if (ln.cor) e.style.borderBottomColor = ln.cor;
      if (ln.v === true) e.style.borderRight = `1px solid ${ln.cor || 'var(--pm-linha)'}`;
      if (Number.isFinite(ln.pad)) { e.style.paddingTop = ln.pad + 'px'; e.style.paddingBottom = ln.pad + 'px'; }
    });
  }

  function tabelaCrua(corpo, v, linhas, total) {
    const cols = v.colunas.filter((c) => c.papel !== 'coluna'), cc = v.colunas.filter((c) => c.papel === 'coluna'), wrap = el('div', { class: 'pm-rolagem', tabindex: '0' }, corpo), t = el('table', {}, wrap);
    const cab = el('thead', {}, t), cor = el('tbody', {}, t), n = (c) => (c.papel === 'valor' ? 'n' : '');
    const cel = (l, c) => (c.papel === 'valor' ? fmt(l[c.nome], c.f) : rot(l[c.nome], c.f));
    if (!cc.length) {
      const h = el('tr', {}, cab); cols.forEach((c) => el('th', { class: n(c), scope: 'col', ...(c.descricao ? { title: c.descricao } : {}) }, h, c.rotulo));
      let ordem = null;
      const encher = (ls) => { cor.textContent = ''; for (const l of ls) { const r = el('tr', {}, cor); cols.forEach((c) => el('td', { class: n(c) }, r, cel(l, c))); } };
      [...h.children].forEach((th, i) => { th.tabIndex = 0; const ir = () => { const c = cols[i].nome; ordem = ordem && ordem[0] === c ? [c, -ordem[1]] : [c, cols[i].papel === 'valor' ? -1 : 1]; encher([...linhas].sort((a, b) => { const x = a[c], y = b[c]; if (x === null || y === null) return x === y ? 0 : x === null ? 1 : -1; const p = num(x), q = num(y); return (p !== null && q !== null ? p - q : String(x).localeCompare(String(y), 'pt-BR')) * ordem[1]; })); }; th.onclick = ir; th.onkeydown = (e) => { if (e.key === 'Enter') ir(); }; });
      encher(linhas);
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

  const FORMAS = { cascata, calor, meta: barraMeta, multiplos, tendencia };

  /** Fundo, borda, cantos e margem do quadro, como no original. Devolve a margem usada. */
  function quadroDe(alvo, v) {
    const c = v.estilo && v.estilo.caixa; if (!v.estilo) return null;
    const q = alvo.classList.contains('pm-v') ? alvo : alvo.closest('.pm-v') || alvo, s = q.style, pad = [5, 5, 5, 5].map((x, i) => (c && c.pad && Number.isFinite(c.pad[i]) ? c.pad[i] : x));
    s.setProperty('background-color', (c && c.fundo) || 'transparent'); s.setProperty('border-radius', ((c && c.raio) || 0) + 'px'); s.setProperty('padding', pad.map((x) => x + 'px').join(' '));
    s.setProperty('border', c && c.borda ? `${c.largura || 1}px solid ${c.borda}` : 'none');
    if (c && c.sombra) s.setProperty('box-shadow', '0 2px 8px rgba(0,0,0,.22)');
    return pad;
  }

  /** Imagem, forma ou botão: o que o original tem na página e não mostra dado. */
  function enfeite(alvo, v, recursos, ir) {
    alvo.textContent = ''; const e = v.estilo || {};
    quadroDe(alvo, v); alvo.style.setProperty('padding', '0');
    if (v.tipo === 'imagem') { const i = el('img', { src: recursos[e.imagem.recurso], alt: v.titulo || '' }, alvo); i.style.cssText = `width:100%;height:100%;display:block;object-fit:${e.imagem.ajuste}`; return; }
    const f = e.forma, b = f.borda ? f.largura || 1 : 0, w = v.w, h = v.h, g = svg('svg', { viewBox: `0 0 ${w} ${h}`, width: w, height: h, 'aria-hidden': 'true' }, alvo);
    const at = { fill: f.fundo || 'none', stroke: b ? f.borda : 'none', 'stroke-width': b, ...(f.giro ? { transform: `rotate(${f.giro} ${w / 2} ${h / 2})` } : {}) };
    if (f.tipo === 'linha') { const l = f.largura || 1, dt = h > w; svg('line', { ...(dt ? { x1: w / 2, x2: w / 2, y1: 0, y2: h } : { x1: 0, x2: w, y1: h / 2, y2: h / 2 }), stroke: f.borda || f.fundo || '#000', 'stroke-width': l, class: 'pm-forma', ...(f.giro ? { transform: at.transform } : {}) }, g); }
    else if (f.tipo === 'oval') svg('ellipse', { cx: w / 2, cy: h / 2, rx: (w - b) / 2, ry: (h - b) / 2, ...at, class: 'pm-forma' }, g);
    else svg('rect', { x: b / 2, y: b / 2, width: Math.max(0, w - b), height: Math.max(0, h - b), rx: (Math.min(w, h) * Math.min(100, f.raio || 0)) / 200, ...at, class: 'pm-forma' }, g);
    if (f.texto) { const t = pinta(el('div', { class: 'pm-rotulo' }, alvo, f.texto), { tam: 13, ...f.letra, alinha: undefined }); t.style.justifyContent = { left: 'flex-start', right: 'flex-end' }[(f.letra || {}).alinha] || 'center'; }
    if (f.vai && ir) { alvo.setAttribute('role', 'button'); alvo.tabIndex = 0; alvo.style.cursor = 'pointer'; alvo.onclick = () => ir(f.vai); alvo.onkeydown = (x) => { if (x.key === 'Enter') ir(f.vai); }; }
  }

  /** O período de um filtro de datas, como se lê. */
  function periodo(e) {
    const br = (d) => d.split('-').reverse().join('/');
    return e.de && e.ate ? `${br(e.de)} a ${br(e.ate)}` : e.de ? `a partir de ${br(e.de)}` : e.ate ? `até ${br(e.ate)}` : 'período inteiro';
  }

  /** O filtro no lugar em que o original o põe: lista suspensa, lista ou botões lado a lado. opcoes null = período. */
  function filtro(alvo, v, escolha, opcoes, atual, mudar) {
    alvo.textContent = ''; quadroDe(alvo, v);
    const f = (v.estilo && v.estilo.filtro) || {}, cab = f.cab || {}, it = f.item || {};
    if (cab.mostra !== false) pinta(el('div', { class: 'pm-fcab' }, alvo, cab.texto || v.titulo || escolha.rotulo), cab);
    if (!opcoes) { pinta(el('div', { class: 'pm-sub pm-periodo' }, alvo, periodo(escolha)), it); return; }
    if (f.modo === 'Dropdown' || (!f.deitado && v.h < 90) || opcoes.length > 200) {
      const s = pinta(el('select', { 'data-k': v.parametro, 'aria-label': escolha.rotulo, class: 'pm-fsel' }, alvo), it);
      for (const o of opcoes) el('option', { value: o }, s, o);
      s.value = atual; s.onchange = () => mudar(s.value); return;
    }
    const d = el('div', { class: 'pm-flista' + (f.deitado ? ' pm-deitado' : ''), role: 'radiogroup', 'aria-label': escolha.rotulo }, alvo);
    for (const o of opcoes) { const b = pinta(el('button', { type: 'button', role: 'radio', 'aria-checked': o === atual }, d, o), it); b.onclick = () => mudar(o); }
  }

  /** Fundo e imagem da página. */
  function pagina(tela, p, recursos) {
    const e = p.estilo || {};
    if (e.fundo) tela.style.setProperty('background-color', e.fundo);
    if (e.imagem && recursos[e.imagem]) { const i = el('img', { src: recursos[e.imagem], alt: '' }, tela); i.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;object-fit:cover'; }
  }

  /** O que a tela mostra de verdade, medido no navegador: é a segunda prova do layout, e não lê o plano. */
  function medir(tela) {
    const T = tela.getBoundingClientRect(), cs = (e) => getComputedStyle(e), caixa = (e) => { const r = e.getBoundingClientRect(); return [r.left - T.left, r.top - T.top, r.width, r.height].map((x) => Math.round(x * 10) / 10); };
    const corta = (e) => cs(e).overflow !== 'visible' && e.scrollWidth > e.clientWidth + 1;
    return { largura: Math.round(T.width), altura: Math.round(T.height), fundo: cs(tela).backgroundColor, visuais: [...tela.querySelectorAll(':scope > section')].map((s) => {
      const h = s.querySelector('h3'), k = [...s.querySelectorAll('.pm-kpi')], c = cs(s), img = s.querySelector('img');
      const dentro = k.map((e) => { const r = document.createRange(); r.selectNodeContents(e); const a = r.getBoundingClientRect(), b = s.getBoundingClientRect(); return a.left >= b.left - 1 && a.right <= b.right + 1 && a.bottom <= b.bottom + 1; });
      return { id: s.dataset.id, caixa: caixa(s), z: c.zIndex === 'auto' ? 0 : Number(c.zIndex), fundo: c.backgroundColor, raio: c.borderTopLeftRadius, borda: c.borderTopStyle === 'none' ? null : c.borderTopColor,
        titulo: h ? { texto: h.textContent, cor: cs(h).color, tam: parseFloat(cs(h).fontSize), alinha: cs(h).textAlign, cortado: corta(h) } : null, kpis: k.map((e) => e.textContent), cortado: dentro.some((x) => !x),
        texto: [...s.querySelectorAll('.pm-texto')].map((e) => e.textContent), linhas: [...s.querySelectorAll('tbody tr')].slice(0, 200).map((r) => [...r.children].map((q) => q.textContent)), total: [...s.querySelectorAll('tfoot td')].map((q) => q.textContent),
        marcas: s.querySelectorAll('.pm-corpo rect,.pm-corpo path,.pm-corpo circle').length, legenda: s.querySelector('.pm-legenda') ? s.querySelector('.pm-legenda').dataset.pos : null, imagem: img ? img.naturalWidth > 0 : null, forma: !!s.querySelector('.pm-forma'), filtro: !!s.querySelector('.pm-fsel,.pm-flista,.pm-fcab'), periodo: (s.querySelector('.pm-periodo') || {}).textContent || null };
    }) };
  }

  function visual(alvo, v, linhas, total, cores) {
    alvo.textContent = '';
    const est = v.estilo || {}, pad = quadroDe(alvo, v);
    if (v.tipo === 'texto' && est.paragrafos) {
      for (const p of est.paragrafos) { const e = el('p', { class: 'pm-texto' }, alvo); if (p.alinha) e.style.textAlign = p.alinha; e.style.whiteSpace = 'pre-wrap'; for (const t of p.trechos || []) pinta(el('span', {}, e, t.t || ''), { ...t, tam: t.tam || 14 }); }
      return;
    }
    if (v.tipo === 'texto') { v.texto.forEach((t, i) => el(i === 0 && v.texto.length > 1 ? 'h2' : 'p', { class: 'pm-texto' }, alvo, t)); return; }
    const sub = v.sub_coluna && linhas && linhas[0] ? linhas[0][v.sub_coluna] : v.subtitulo;
    const topo = el('div', { class: 'pm-topo' }, alvo);
    const et = est.titulo || {}, comTitulo = v.titulo && et.mostra !== false;
    if (comTitulo) pinta(el('h3', {}, topo, v.titulo), v.estilo ? { tam: 16, negrito: false, ...et } : et);
    if (sub && (v.tipo !== 'kpi' || v.estilo)) pinta(el('p', { class: 'pm-sub' }, topo, sub), est.subtitulo);
    if (v.pendente) { el('p', { class: 'pm-pendente' }, alvo, 'Não convertido: ' + v.pendente); return; }
    const corpo = el('div', { class: 'pm-corpo' }, alvo);
    if (!linhas || !linhas.length) { el('p', { class: 'pm-sub' }, corpo, linhas ? 'Sem dado para este filtro.' : 'Ainda sem números: falta consultar o Databricks.'); return; }
    if (v.tipo === 'kpi') {
      const vs = v.colunas.filter((c) => c.papel === 'valor'), d = el('div', { class: 'pm-kpis' + (v.estilo ? ' pm-fiel' : '') }, corpo), er = est.rotulo || {};
      const altoTopo = v.estilo ? (comTitulo ? Math.round((et.tam || 16) * 1.35) : 0) + (sub ? Math.round(((est.subtitulo || {}).tam || 12) * 1.35) : 0) : 0, livre = v.estilo ? Math.max(24, v.h - pad[0] - pad[2] - altoTopo) : 0;
      if (v.estilo) d.style.minHeight = (v.colunas.some((q) => q.papel === 'meta' || q.papel === 'apoio') ? 0 : livre) + 'px';
      for (const c of vs) {
        const x = el('div', {}, d), y = linhas[0][c.nome], b = el('div', { class: 'pm-kpi' }, x, y === null || y === undefined ? VAZIO : fmtRot(y, c.f, est.valor));
        b.title = fmt(y, c.f) + (c.descricao ? ' · ' + c.descricao : '');
        if (v.estilo) {      // letra do cartão original, encolhida só se o número não couber no quadro
          const comRot = er.mostra !== false, rt = er.tam || 16, teto = Math.max(12, livre - (comRot ? rt * 1.35 : 0)) / 1.35, cabe = (v.w / vs.length - pad[1] - pad[3]) / Math.max(1, b.textContent.length * 0.56);
          pinta(b, { ...est.valor, tam: Math.floor(Math.min((est.valor || {}).tam || 60, teto, cabe)) });
          if (comRot) pinta(el('div', { class: 'pm-sub' }, x, c.rotulo), { ...er, tam: rt });
        } else if (vs.length > 1 || !v.titulo) el('div', { class: 'pm-sub' }, x, c.rotulo);
      }
      const ms = v.colunas.filter((q) => q.papel === 'meta'), y = num(linhas[0][vs[0].nome]), m = ms.length === 1 && vs.length === 1 ? num(linhas[0][ms[0].nome]) : null;
      if (y !== null && m > 0 && y >= 0) {
        const t = Math.max(y, m) * 1.1, g = svg('svg', { viewBox: '0 0 100 12', width: '100%', height: 12, preserveAspectRatio: 'none', role: 'img', 'aria-label': `${br((y / m) * 100, 1)}% da meta` }, corpo);
        svg('rect', { x: 0, y: 3, width: 100, height: 6, class: 'pm-trilho' }, g); svg('rect', { x: 0, y: 3, width: (y / t) * 100, height: 6, fill: cores[0], class: 'pm-barra' }, g); svg('rect', { x: (m / t) * 100 - 0.4, y: 0, width: 0.8, height: 12, class: 'pm-meta' }, g);
      }
      for (const c of v.colunas.filter((q) => q.papel === 'meta' || q.papel === 'apoio')) el('p', { class: 'pm-sub' }, corpo, `${c.rotulo}: ${fmt(linhas[0][c.nome], c.f, true)}`);
      if (sub && !v.estilo) el('p', { class: 'pm-sub' }, corpo, sub);
      return;
    }
    // no celular a página vira uma coluna: o gráfico usa a largura que tem, e não a do original encolhida
    const largo = typeof innerWidth === 'number' && innerWidth <= 800 && alvo.clientWidth ? alvo.clientWidth : v.w;
    const mx = pad ? pad[1] + pad[3] : 28, my = pad ? pad[0] + pad[2] : 24, ht = !comTitulo ? 0 : pad ? Math.round((et.tam || 16) * 1.35) : 20;
    const W = Math.max(pad ? 60 : 160, largo - mx), H = Math.max(pad ? 40 : 90, (largo === v.w ? v.h : Math.max(220, Math.min(v.h, 320))) - my - ht - (sub ? 18 : 0));
    if (v.tipo === 'tabela' || v.tipo === 'matriz') { corpo.style.height = H + 'px'; tabela(corpo, v, linhas, total); }
    else if (v.tipo === 'pizza') pizza(corpo, v, linhas, cores, W, H);
    else if (v.tipo === 'dispersao') dispersao(corpo, v, linhas, cores, W, H);
    else (FORMAS[v.tipo] || cartesiano)(corpo, v, linhas, cores, W, H);
  }
  return { visual, enfeite, filtro, periodo, pagina, medir, fmt, num, rot, escala };
})();
export default Motor;
