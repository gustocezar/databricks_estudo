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
    if (f.t === 'percentual') return pre + br(n * 100, f.dec ?? f.casas ?? 1) + '%';
    if (f.t === 'ano') return String(n);
    const a = Math.abs(n), u = f.unidade;
    if (u >= 1000) return pre + br(n / u, f.dec ?? 2) + ({ 1000: ' mil', 1000000: ' mi', 1000000000: ' bi', 1000000000000: ' tri' }[u] || '') + suf;
    if (u === 1) curto = false;
    if (curto && a >= 1000) {
      const [d, r] = a >= 1e9 ? [1e9, ' bi'] : a >= 1e6 ? [1e6, ' mi'] : [1e3, ' mil'];
      return pre + br(n / d, f.dec ?? (a / d >= 100 ? 0 : a / d >= 10 ? 1 : 2)) + r + suf;
    }
    return pre + br(n, f.dec ?? f.casas ?? (Number.isInteger(n) ? 0 : 2)) + suf;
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
    caixa.style.left = Math.max(4, Math.min(ev.clientX + 14, innerWidth - r.width - 24)) + 'px';
    caixa.style.top = Math.max(4, Math.min(ev.clientY + 14, innerHeight - r.height - 8)) + 'px';
  }

  function escala(min, max, n = 4) {
    if (min === max) { max = max === 0 ? 1 : Math.max(max, 0); min = Math.min(min, 0); if (min === max) max = min + 1; }
    const bruto = (max - min) / n, p = 10 ** Math.floor(Math.log10(bruto)), passo = [1, 2, 2.5, 5, 10].find((k) => k * p >= bruto) * p;
    const a = Math.floor(min / passo + 1e-9) * passo, b = Math.ceil(max / passo - 1e-9) * passo, marcas = [];
    for (let x = a; x <= b + passo / 2; x += passo) marcas.push(Math.abs(x) < passo / 1e6 ? 0 : x);
    return { a, b, marcas };
  }
  // ---------- o clique num item filtra os outros visuais ----------
  let TOQUE = null, VOLTA = null, TOQUE_IR = () => 0;
  /** O clique só vale enquanto o visual clicado está na tela: filtro que ninguém vê engana. */
  const clique = (p, c) => (c && p.visuais.some((v) => v.id === c.de) ? c : null);
  /** Se o clique filtra este visual: não o próprio, nem o que no original ignorava aquele. */
  const cruza = (v, c) => !!c && c.de !== v.id && !(v.imune || []).includes(c.de);
  /** O filtro que este item representa, se a página tem os números dele. */
  function item(v, l, papeis) {
    if (TOQUE && l) for (const c of v.colunas || []) if (c.clica && papeis.includes(c.papel) && l[c.nome] !== null && l[c.nome] !== undefined && l[c.nome] !== 'Todos' && TOQUE.pode(c.clica, String(l[c.nome]))) return { de: v.id, k: c.clica, v: String(l[c.nome]) };
    return null;
  }
  const aqui = (v) => (TOQUE && TOQUE.agora && TOQUE.agora.de === v.id ? TOQUE.agora : null);
  const igual = (a, b) => !!a && !!b && a.k === b.k && a.v === b.v;
  function vai(v, a, e, tecla) { dica(null); const r = e && e.closest && e.closest('.pm-rolagem'); VOLTA = { id: v.id, c: a.k + '=' + a.v, tecla, topo: r ? r.scrollTop : 0 }; TOQUE_IR(igual(a, aqui(v)) ? null : a); }
  /** Deixa um elemento clicável, também pelo teclado; os outros ficam apagados quando há um escolhido. */
  function toca(e, v, a, nome, foco = true) {
    const c = aqui(v), on = igual(a, c), ir = TOQUE && TOQUE.ir;
    if (c && !on) e.setAttribute('data-fora', '1');
    if (!a) return e;
    e.setAttribute('class', ((e.getAttribute && e.getAttribute('class')) || '') + ' pm-toca'); e.setAttribute('data-c', a.k + '=' + a.v);
    const manda = (tecla) => { TOQUE_IR = ir; vai(v, a, e, tecla); };
    e.addEventListener('click', () => manda(false));
    if (foco) { e.setAttribute('tabindex', '0'); e.setAttribute('aria-label', `Filtrar por ${nome}${on ? ', escolhido' : ''}`); e.addEventListener('keydown', (ev) => { if (ev.target === e && (ev.key === 'Enter' || ev.key === ' ')) { ev.preventDefault(); manda(true); } }); }
    return e;
  }

  const corta = (s, n) => (s.length > n ? s.slice(0, Math.max(1, n - 1)) + '…' : s);

  // aparência do original (v.estilo): cada parte só muda o que o arquivo ou o tema disse
  const est = (v, g) => (v.estilo && v.estilo[g]) || {};
  const letra = (e, s, fator = 1.35) => {
    if (s.cor) e.style.color = s.cor;
    if (s.tam) { e.style.fontSize = s.tam + 'px'; e.style.lineHeight = Math.round(s.tam * fator) + 'px'; }
    if (s.fonte) e.style.fontFamily = s.fonte;
    if (s.negrito !== undefined) e.style.fontWeight = s.negrito ? '700' : '400';
    if (s.italico) e.style.fontStyle = 'italic';
    if (s.alinha) e.style.textAlign = s.alinha;
    if (s.fundo) e.style.background = s.fundo;
    if (s.quebra) e.style.whiteSpace = 'normal';
  };
  /** Tira a roupa que este motor pôs antes: no React o elemento é o mesmo quando o estilo muda. */
  const limpa = (e) => { if (!e.pmVestido) return; for (const k of ['background', 'border', 'borderRadius', 'boxShadow', 'padding']) e.style[k] = ''; for (const n of ['ec', 'ev', 'er', 'ft', 'fi']) for (const k of ['cor', 'tam', 'fonte']) e.style.setProperty(`--pm-${n}-${k}`, ''); e.style.setProperty('--pm-linha', ''); };
  const moldura = (e, c = {}) => {
    limpa(e); e.pmVestido = true;
    if (c.fundo) e.style.background = c.fundo;
    if (c.borda) e.style.border = c.borda;
    if (c.raio !== undefined) e.style.borderRadius = c.raio + 'px';
    if (c.sombra) e.style.boxShadow = c.sombra;
    if (c.margem) e.style.padding = c.margem.map((x) => x + 'px').join(' ');
  };
  const posto = (e, g) => { Object.assign(e.style, { left: g.x + 'px', top: g.y + 'px', width: g.w + 'px', height: g.h + 'px', zIndex: g.z || 0 }); };
  function lugar(e, g) {
    posto(e, g); moldura(e, est(g, 'caixa')); if (e.classList) e.classList.toggle('pm-chato', !!g.chato);
    const t = est(g, 'filtro_titulo'), i = est(g, 'filtro_itens');
    for (const [n, x] of [['t', t], ['i', i]]) { if (x.cor) e.style.setProperty(`--pm-f${n}-cor`, x.cor); if (x.tam) e.style.setProperty(`--pm-f${n}-tam`, x.tam + 'px'); }
  }
  /** Fundo da página, formas e imagens: não têm dado, só desenho. */
  function pagina(tela, p, apertar) {
    tela.style.background = p.fundo || ''; tela.style.backgroundImage = '';
    if (p.imagem) { tela.style.backgroundImage = `url("${p.imagem}")`; tela.style.backgroundSize = 'cover'; }
    for (const g of p.enfeites || []) {
      const d = el('div', { class: 'pm-enfeite' + (g.cartao ? ' pm-base' : '') }, tela); posto(d, g); moldura(d, g.caixa);
      if (g.fundo) d.style.background = g.fundo;
      if (g.borda) d.style.border = g.borda;
      if (g.raio) d.style.borderRadius = g.raio;
      if (g.giro) d.style.transform = `rotate(${g.giro}deg)`;
      if (g.linha) el('i', { class: 'pm-linha' }, d).style.borderTop = g.linha;
      if (g.imagem) { const m = el('img', { alt: '' }, d); m.src = g.imagem; }
      if (g.texto) letra(el('span', {}, d, g.texto), g.letra || {});
      const b = apertar && g.marca && (p.botoes || []).find((x) => x.id === g.marca);
      if (b) { d.className += ' pm-clica'; d.setAttribute('role', 'button'); d.setAttribute('tabindex', '0'); d.setAttribute('aria-label', g.texto || b.nome); d.title = b.nome; d.onclick = () => apertar(b.id, g.o); d.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); apertar(b.id, g.o); } }; }
    }
    for (const n of (apertar && p.botoes && p.navegadores) || []) {
      const d = el('div', { class: 'pm-botoes pm-navega', role: 'group' }, tela); posto(d, n);
      n.botoes.forEach((id) => { const b = p.botoes.find((x) => x.id === id); if (b) botao(d, b, (p.ultimo[n.o] || n.aberto) === id, () => apertar(id, n.o)); });
    }
  }

  // Botões que trocam o que a página mostra (bookmarks). O estado é {v: {visual: escondido}, g: {grupo: escondido}, u: {navegador: último botão}}
  function botao(pai, b, ligado, clicar, classe = '') { const x = el('button', { type: 'button', class: classe, 'aria-pressed': String(!!ligado), ...(b.nao ? { title: 'No original, este botão também guarda um filtro que não é aplicado aqui' } : {}) }, pai, b.nome + (b.nao ? ' *' : '')); x.onclick = clicar; }
  const PARADO = { v: {}, g: {}, u: {} };
  /** As páginas criadas por um botão voltam para dentro da página de origem. */
  function juntar(paginas) {
    const um = (xs) => { const m = new Map(); xs.forEach((x) => { const k = x.o || x.id; if (!m.has(k)) m.set(k, x); }); return [...m.values()]; };
    return paginas.filter((p) => !p.mae || !paginas.some((q) => q.id === p.mae && q.botoes)).map((p) => {
      if (!p.botoes) return p;
      const f = [p, ...paginas.filter((q) => q.mae === p.id)], de = (k) => um(f.flatMap((q) => q[k] || [])), postos = {};
      for (const q of f) for (const [k, g] of Object.entries(q.lugares || {})) if (!(postos[k] = postos[k] || []).some((x) => x.o === g.o)) postos[k].push(g);
      return { ...p, visuais: de('visuais'), enfeites: de('enfeites'), navegadores: de('navegadores'), postos, filtros: [...new Set(f.flatMap((q) => q.filtros))] };
    });
  }
  /** A página como ela está depois dos cliques. */
  function vista(p, est = PARADO) {
    if (!p.botoes) return p;
    const ve = (o) => { const e = p.esconde.v[o]; return !e || (!(est.v[o] ?? e[0]) && !e.slice(1).some((g) => est.g[g] ?? p.esconde.g[g])); }, so = (xs) => (xs || []).filter((x) => ve(x.o)), lugares = {};
    for (const [k, gs] of Object.entries(p.postos || {})) { const g = gs.find((x) => ve(x.o)); if (g) lugares[k] = g; }
    return { ...p, visuais: so(p.visuais), enfeites: so(p.enfeites), navegadores: so(p.navegadores), lugares, filtros: p.filtros.filter((k) => !(p.postos || {})[k] || lugares[k]), ultimo: est.u };
  }
  function apertar(p, est = PARADO, id, dono = 'barra') { const b = p.botoes.find((x) => x.id === id); return { v: { ...est.v, ...b.vis }, g: { ...est.g, ...b.gru }, u: { ...est.u, ...Object.fromEntries((p.navegadores || []).filter((n) => n.botoes.includes(id)).map((n) => [n.o, id])), [dono]: id } }; }
  /** Os botões sem lugar na página ficam em cima dela, com o "Voltar"; no celular, onde as formas somem, todos ficam. */
  function botoes(alvo, p, est, clicar, ligados = []) {
    alvo.textContent = ''; if (!p.botoes) return;
    for (const b of p.botoes) botao(alvo, b, est && est.u.barra === b.id, () => clicar(b.id), p.barra.includes(b.id) ? '' : 'pm-celular');
    const v = el('button', { type: 'button', class: p.barra.length ? '' : 'pm-celular' }, alvo, 'Como a página abre'); v.onclick = () => clicar(null);
    if (ligados.length) { v.className = ''; el('span', { class: 'pm-sub', role: 'status' }, alvo, 'Filtro valendo com o painel fechado: ' + ligados.join('; ')); }
  }

  /** Linhas → categorias no eixo e uma série por medida, ou por valor da coluna de legenda. */
  function series(v, linhas, cores) {
    const eixos = v.colunas.filter((c) => c.papel === 'eixo'), leg = v.colunas.find((c) => c.papel === 'serie');
    const vals = v.colunas.filter((c) => c.papel === 'valor' || c.papel === 'linha2');
    const nomeCat = (l) => eixos.map((c) => rot(l[c.nome], c.f)).join(' · ') || '';
    const cats = [], iCat = new Map();
    for (const l of linhas) { const k = eixos.map((c) => l[c.nome]).join('¦'); if (!iCat.has(k)) { iCat.set(k, cats.length); cats.push({ nome: nomeCat(l), v: eixos.length ? l[eixos[0].nome] : null, l }); } }
    const ss = [], iS = new Map();
    for (const l of linhas) {
      const k = iCat.get(eixos.map((c) => l[c.nome]).join('¦'));
      for (const c of vals) {
        const id = leg && c.papel === 'valor' ? c.nome + '¦' + l[leg.nome] : c.nome;
        if (!iS.has(id)) {
          iS.set(id, ss.length);
          ss.push({ nome: leg && c.papel === 'valor' ? rot(l[leg.nome], leg.f) + (vals.filter((x) => x.papel === 'valor').length > 1 ? ' · ' + c.rotulo : '') : c.rotulo, f: c.f, linha: c.papel === 'linha2', leg: leg && c.papel === 'valor' ? l[leg.nome] : undefined, ys: [] });
        }
        ss[iS.get(id)].ys[k] = num(l[c.nome]);
      }
    }
    const proprias = est(v, 'cores');
    ss.forEach((s, i) => { s.cor = proprias[s.nome] || (ss.length === 1 && proprias['*']) || cores[i % cores.length]; for (let k = 0; k < cats.length; k++) s.ys[k] ??= null; });
    // os campos extras da dica: um por categoria ou, com legenda, um por categoria e item da legenda
    const dc = v.colunas.filter((c) => c.papel === 'dica'), fila = new Map(), pos = (k, s) => k + '¦' + (leg ? s.leg : '');
    if (dc.length) for (const l of linhas) fila.set(pos(iCat.get(eixos.map((c) => l[c.nome]).join('¦')), { leg: leg && l[leg.nome] }), l);
    const extra = (k, quais = ss) => { const ja = new Set(); return (leg ? quais.filter((s) => s.leg !== undefined && !ja.has(s.leg) && ja.add(s.leg)) : [{}]).flatMap((s) => { const l = fila.get(pos(k, s)); return l ? dc.map((c) => [null, (leg && quais.length > 1 ? rot(s.leg, leg.f) + ' · ' : '') + c.rotulo, rot(l[c.nome], c.f)]) : []; }); };
    return { cats, ss, eixo: eixos[0], extra };
  }

  /** Desenha a legenda onde o original a põe e devolve o espaço que sobra: [largura, altura]. */
  function legenda(pai, itens, v = {}, W = 0, H = 0, liga = null) {
    const s0 = est(v, 'legenda'), pos = String(s0.pos || 'Top'), alto = Math.max(20, Math.round((s0.tam || 11.5) * 1.4)), lado = /^(Left|Right)/.test(pos);
    if (s0.mostra === false) return [W, H];
    const d = el('div', { class: 'pm-legenda' + (lado ? ' pm-lado' : '') }, pai); letra(d, s0, 1.4); d.style.height = lado ? H + 'px' : alto + 'px';
    if (/Center$/.test(pos)) d.style.justifyContent = 'center';
    if (lado) { const w = Math.min(W * 0.35, Math.max(...itens.map((s) => s.nome.length)) * (s0.tam || 11.5) * 0.56 + 28); d.style.width = w + 'px'; pai.classList.add('pm-deitado'); if (/^Right/.test(pos)) d.style.order = 2; W -= w + 8; }
    else { H -= alto + 2; if (/^Bottom/.test(pos)) { pai.classList.add('pm-em-pe'); d.style.order = 2; } }
    for (const s of itens) { const x = liga ? el('button', { type: 'button', 'data-s': s.nome, 'aria-pressed': String(!liga.fora.has(s.nome)), title: 'Mostrar ou esconder' }, d) : el('span', {}, d); if (liga) x.onclick = () => liga.trocar(s.nome); el('i', { style: `background:${s.cor}` }, x); x.appendChild(document.createTextNode(s.nome)); }
    return [W, H];
  }

  // ---------- estilo moderno: outra roupa para os mesmos números ----------
  let MODO = {}, FILA = [], DENOVO = null;
  const ANTES = new Map(), VISTO = new Map();      // por visual: onde cada forma estava, e o que a pessoa desligou ou aproximou
  /** {moderno, escuro}. Sem isto, vale o desenho fiel ao original, sem animação. */
  function modo(m) { MODO = m || {}; }
  const luz = (h) => { const m = /^#([\da-f]{2})([\da-f]{2})([\da-f]{2})/i.exec(h || ''); return m && m.slice(1).map((x) => parseInt(x, 16) / 255).map((x) => (x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4)).reduce((a, x, i) => a + x * [0.2126, 0.7152, 0.0722][i], 0); };
  /** No moderno, o número dentro da barra ou da fatia fica branco ou preto, o que se ler melhor sobre a cor dela. */
  const sobreCor = (cor) => { const l = MODO.moderno ? luz(cor) : null; return l === null ? {} : { style: `fill:${1.05 / (l + 0.05) >= (l + 0.05) / 0.05 ? '#ffffff' : '#11171c'}` }; };
  /** A mesma cor, clareada só até se destacar do cartão escuro (contraste de 3 para 1). */
  function legivel(cor, fundo) {
    const b = luz(fundo); if (luz(cor) === null || b === null) return cor;
    let c = cor.slice(0, 7); const contraste = (x) => (Math.max(luz(x), b) + 0.05) / (Math.min(luz(x), b) + 0.05);
    for (let i = 0; i < 20 && contraste(c) < 3; i++) c = '#' + [1, 3, 5].map((k) => Math.round(parseInt(c.slice(k, k + 2), 16) * 0.88 + 255 * 0.12).toString(16).padStart(2, '0')).join('');
    return c;
  }
  const ROUPA = ['cor', 'cor2', 'fundo', 'fundo2', 'fonte', 'italico', 'cor_grade', 'borda', 'larg', 'raio', 'sombra'];
  const despe = (x) => Object.fromEntries(Object.entries(x).filter(([k]) => !ROUPA.includes(k)));
  /** A página sem as cores, letras e caixas do original. Posição, tamanho, casas, unidade e o que ele esconde continuam. */
  function moderno(p, escuro) {
    const es = p.enfeites || [], conteudo = [...p.visuais, ...es.filter((g) => g.imagem || g.texto), ...Object.values(p.lugares || {}), ...(p.navegadores || [])];
    const dentro = (a, b) => a !== b && a.x + a.w / 2 >= b.x && a.x + a.w / 2 <= b.x + b.w && a.y + a.h / 2 >= b.y && a.y + a.h / 2 <= b.y + b.h;
    const tinta = (g) => [g.fundo, (g.estilo ? est(g, 'caixa') : g.caixa || {}).fundo].find((c) => /^#[\da-f]{6}$/i.test(c || '')), traco0 = (g) => g.borda || (g.caixa || {}).borda;
    // o que o original escondia continua escondido: texto atrás de uma forma cheia, ou da mesma cor do cartão
    const atras = (x) => [...es, ...p.visuais].some((g) => (g.z || 0) > (x.z || 0) && tinta(g) && x.x >= g.x - 2 && x.y >= g.y - 2 && x.x + x.w <= g.x + g.w + 2 && x.y + x.h <= g.y + g.h + 2);
    const some = (v, g) => { const c = est(v, g).cor, f = tinta(v); return c && f && c.slice(0, 7).toLowerCase() === f.toLowerCase(); };
    // cada forma vira uma de quatro coisas: faixa com imagem (fica como é: um logo branco precisa do fundo dele), cartão, traço de destaque ou nada
    const papel = new Map(es.map((g) => {
      const tela = g.w * g.h > p.largura * p.altura * 0.7;
      if (g.imagem) return [g, 'fica'];
      if (tinta(g) && !tela && conteudo.some((c) => c.imagem && dentro(c, g))) return [g, 'fica'];
      if ((tinta(g) || traco0(g)) && !tela && (g.texto || conteudo.some((c) => dentro(c, g)))) return [g, 'cartao'];
      if (g.texto || g.marca) return [g, 'solto'];
      return [g, tinta(g) && !tela && Math.min(g.w, g.h) <= 24 && Math.min(g.w, g.h) >= 4 ? 'traco' : 'sai'];
    }));
    const sobre = (x, o) => es.some((g) => papel.get(g) === o && !g.imagem && dentro(x, g));
    const nu = (v) => {
      if (sobre(v, 'fica') && v.tipo === 'texto') return v;
      const chato = sobre(v, 'cartao'); if (!v.estilo) return chato ? { ...v, chato } : v;
      const e = {};
      for (const [g, x] of Object.entries(v.estilo)) {
        if (g === 'cores') e.cores = escuro ? Object.fromEntries(Object.entries(x).map(([k, c]) => [k, legivel(c, escuro)])) : x;
        else if (Array.isArray(x)) e[g] = x.map((y) => (y && typeof y === 'object' ? despe(y) : y));
        else e[g] = x && typeof x === 'object' ? despe(x) : x;
      }
      for (const g of ['titulo', 'sub', 'nome', 'valor', 'rotulos']) if (some(v, g)) e[g] = { ...e[g], cor: 'transparent' };      // o lugar dele continua reservado
      return { ...v, estilo: e, chato };
    };
    const forma = (g) => {
      const o = papel.get(g); if (o === 'fica') return g;
      const { fundo, borda, linha, raio, ...x } = g, letra = g.letra && (sobre(g, 'fica') ? g.letra : despe(g.letra));
      if (o === 'cartao') return { ...x, letra, caixa: undefined, fundo: 'var(--pm-cartao)', raio: '14px', cartao: true };
      if (o === 'traco') return { ...x, letra, caixa: undefined, fundo: 'var(--pm-sel)', raio: '3px' };
      return { ...x, letra, caixa: undefined };
    };
    return { ...p, fundo: undefined, imagem: undefined, visuais: p.visuais.filter((v) => v.tipo !== 'texto' || !atras(v)).map(nu), lugares: p.lugares && Object.fromEntries(Object.entries(p.lugares).map(([k, g]) => [k, nu(g)])),
      enfeites: es.filter((g) => papel.get(g) !== 'sai' && !(g.texto && !g.marca && atras(g))).map(forma) };
  }
  /** Os botões de estilo. O claro e o escuro só mudam o moderno: o fiel tem as cores do original. */
  function estilos(alvo, atual, mudar) {
    alvo.textContent = '';
    for (const [k, n] of [['fiel', 'Fiel ao original'], ['claro', 'Moderno'], ['escuro', 'Moderno escuro']]) { const b = el('button', { type: 'button', 'data-e': k, 'aria-pressed': String(atual === k) }, alvo, n); b.onclick = () => { mudar(k); try { localStorage.setItem('pm-estilo', k); } catch { /* sem guardar */ } const x = alvo.querySelector && alvo.querySelector(`[data-e="${k}"]`); if (x) x.focus(); }; }
  }
  const lembrado = () => { try { const k = localStorage.getItem('pm-estilo'); return ['fiel', 'claro', 'escuro'].includes(k) ? k : 'fiel'; } catch { return 'fiel'; } };
  /** Guarda uma forma para animar: de onde ela sai na primeira vez, e onde ela tem de terminar. */
  const mexe = (e, chave, de, ate, poe = (x) => { for (const k in x) e.setAttribute(k, x[k]); }) => { if (MODO.moderno) FILA.push({ e, chave, de, ate, poe }); return e; };
  const NUM = /-?\d+(?:\.\d+)?/g;
  const meio = (a, b, t) => {
    if (typeof b === 'number') return a + (b - a) * t;
    const x = String(a).match(NUM) || [], y = String(b).match(NUM) || []; if (x.length !== y.length || String(a).replace(NUM, '') !== String(b).replace(NUM, '')) return b;
    let i = 0; return String(b).replace(NUM, () => { const k = i++; return (+x[k] + (y[k] - x[k]) * t).toFixed(1); });
  };
  /** Leva cada forma ao lugar. O fim é sempre o valor exato, também com a aba escondida, na impressão e com menos movimento pedido. */
  function solta(id, ms = 480) {
    const fila = FILA; FILA = []; if (!fila.length) return;
    const antes = ANTES.get(id) || new Map(); ANTES.set(id, new Map(fila.map((f) => [f.chave, f.ate])));
    const parado = typeof requestAnimationFrame !== 'function' || document.hidden || (typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion:reduce)').matches);
    if (parado) return;
    let fim = false, t0 = null;
    const poe = (t) => fila.forEach((f) => { const de = antes.get(f.chave) || f.de; f.poe(t >= 1 ? f.ate : Object.fromEntries(Object.keys(f.ate).map((k) => [k, meio(de[k] ?? f.ate[k], f.ate[k], t)]))); });
    const acaba = () => { if (!fim) { fim = true; poe(1); } };
    const passo = (t) => { if (fim) return; t0 ??= t; const q = Math.min(1, (t - t0) / ms); if (q >= 1) { acaba(); return; } poe(1 - (1 - q) ** 3); requestAnimationFrame(passo); };
    poe(0); requestAnimationFrame(passo); setTimeout(acaba, ms + 250); if (typeof addEventListener === 'function') addEventListener('beforeprint', acaba, { once: true });
  }

  function cartesiano(corpo, v, linhas, cores, W, H, vivo = false) {
    vivo = vivo && MODO.moderno;
    const jeito = vivo ? VISTO.get(v.id) || { fora: new Set(), corte: null } : null, denovo = DENOVO;
    if (vivo) VISTO.set(v.id, jeito);
    let { cats, ss, eixo, extra } = series(v, linhas, cores);
    const todas = ss, cheias = cats;
    if (jeito && jeito.corte) {      // aproximado: só o trecho escolhido, com os mesmos números
      const [a, b] = jeito.corte.map((x) => cats.findIndex((c) => c.nome === x));
      if (a >= 0 && b > a) { cats = cats.slice(a, b + 1); ss = ss.map((s) => ({ ...s, ys: s.ys.slice(a, b + 1) })); const e0 = extra; extra = (k, q) => e0(k + a, q); }
      else jeito.corte = null;
    }
    if (jeito && !v.pct100) { const fica = ss.filter((s) => !jeito.fora.has(s.nome)); if (fica.length) ss = fica; else jeito.fora.clear(); }
    const hor = v.tipo === 'barra_h', empilha = v.empilhada, pct = v.pct100;
    if (jeito && jeito.corte) { const b = el('button', { type: 'button', class: 'pm-tudo' }, corpo, `${cats[0].nome} a ${cats[cats.length - 1].nome} ✕`); b.title = 'Voltar a ver tudo'; b.onclick = () => { jeito.corte = null; denovo(); }; }
    if (todas.length > 1) [W, H] = legenda(corpo, todas, v, W, H, jeito && !v.pct100 && { fora: jeito.fora, trocar: (n) => { if (jeito.fora.has(n)) jeito.fora.delete(n); else if (ss.length > 1) jeito.fora.add(n); denovo(); } });
    const ec = est(v, 'eixo_cat'), ev = est(v, 'eixo_val'), er = est(v, 'rotulos'), kc = (ec.tam || 11) / 11, kv = (ev.tam || 11) / 11, kr = (er.tam || 11) / 11, semC = ec.mostra === false, semV = ev.mostra === false;
    const numero = (y, f) => fmt(y, { ...f, ...(er.unidade ? { unidade: er.unidade } : {}), ...(er.casas !== undefined ? { dec: er.casas } : {}) }, true);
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
    const casasEixo = (f, e) => (f.t === 'percentual' ? { ...f, casas: [0, 1, 2, 3, 4].find((c) => { const q = (e.marcas[1] - e.marcas[0]) * 100 * 10 ** c; return Math.abs(q - Math.round(q)) < 1e-6; }) ?? 4 } : f);
    const tx = (x, f, e) => fmt(x, casasEixo(f, e), true);
    const larg = (xs, k = 1) => Math.max(...xs.map((s) => s.length)) * 6.6 * k + 12;
    const maxCat = hor ? (semC ? 6 : Math.min(W * 0.35, larg(cats.map((c) => c.nome), kc))) : 0;
    const L = hor ? maxCat : semV ? 6 : larg(e1.marcas.map((m) => tx(m, f1, e1)), kv), R = e2 ? larg(e2.marcas.map((m) => tx(m, sec[0].f, e2))) : 18, T = barras.length === 1 && !empilha && !sec && !hor || er.mostra ? 7 + 11 * kr : 8, B = (hor ? semV : semC) ? 6 : 11 + 11 * (hor ? kv : kc);
    const pw = W - L - R, ph = H - T - B, Y = (y, e = e1) => T + ph - ((y - e.a) / (e.b - e.a)) * ph, Xv = (x) => L + ((x - e1.a) / (e1.b - e1.a)) * pw;
    for (const m of e1.marcas) {
      if (semV && m !== 0 && ev.grade !== true) continue;
      if (ev.grade === false && m !== 0) { if (hor) svg('text', { x: Xv(m), y: H - 6, 'text-anchor': 'middle', class: 'pm-eixo pm-ev' }, g, tx(m, f1, e1)); else svg('text', { x: L - 6, y: Y(m) + 4, 'text-anchor': 'end', class: 'pm-eixo pm-ev' }, g, tx(m, f1, e1)); continue; }
      if (hor) { svg('line', { x1: Xv(m), x2: Xv(m), y1: T, y2: T + ph, class: m === 0 ? 'pm-zero' : 'pm-grade' }, g); if (!semV) svg('text', { x: Xv(m), y: H - 6, 'text-anchor': 'middle', class: 'pm-eixo pm-ev' }, g, tx(m, f1, e1)); }
      else { svg('line', { x1: L, x2: W - R, y1: Y(m), y2: Y(m), class: m === 0 ? 'pm-zero' : 'pm-grade' }, g); if (!semV) svg('text', { x: L - 6, y: Y(m) + 4, 'text-anchor': 'end', class: 'pm-eixo pm-ev' }, g, tx(m, f1, e1)); }
    }
    if (e2) for (const m of e2.marcas) svg('text', { x: W - R + 6, y: Y(m, e2) + 4, class: 'pm-eixo' }, g, tx(m, sec[0].f, e2));
    const tempo = linhaPura && !sec && eixo && eixo.f.t === 'data' && cats.every((c) => c.v), t0 = tempo && Date.parse(cats[0].v), t1 = tempo && Date.parse(cats[cats.length - 1].v);
    const n = cats.length, passo = (hor ? ph : pw) / n;
    const C = (k) => (tempo && t1 > t0 ? L + 6 + ((Date.parse(cats[k].v) - t0) / (t1 - t0)) * (pw - 12) : (hor ? T : L) + passo * (k + 0.5));
    const cada = hor ? Math.ceil((13 * kc) / passo) : Math.max(1, Math.ceil((Math.max(...cats.map((c) => Math.min(c.nome.length, 22))) * 6 * kc + 10) / passo));
    cats.forEach((c, k) => {
      if (k % cada || semC) return;
      if (hor) svg('text', { x: L - 6, y: C(k) + 4, 'text-anchor': 'end', class: 'pm-eixo pm-ec' }, g, corta(c.nome, Math.floor(maxCat / (6.2 * kc))));
      else svg('text', { x: Math.min(Math.max(C(k), Math.min(c.nome.length, 22) * 3.1 * kc), W - R), y: H - 6, 'text-anchor': 'middle', class: 'pm-eixo pm-ec' }, g, corta(c.nome, 22));
    });
    const itens = cats.map((c) => item(v, c.l, ['eixo']));
    const nb = empilha ? 1 : barras.length, gr = Math.min(passo * (MODO.moderno ? 0.62 : 0.72), (MODO.moderno ? 44 : 64) * nb), bw = Math.max(1, gr / nb);
    barras.forEach((s, i) => s.ys.forEach((y, k) => {
      if (y === null) return;
      const [a, b] = empilha ? pz[k][i] : [0, y], ini = C(k) - gr / 2 + (empilha ? 0 : i * bw), esp = Math.max(1, bw - (nb > 1 ? 1 : 0));
      const r = hor ? { x: Math.min(Xv(a), Xv(b)), width: Math.max(0.5, Math.abs(Xv(b) - Xv(a))), y: ini, height: esp } : { x: ini, width: esp, y: Math.min(Y(a), Y(b)), height: Math.max(0.5, Math.abs(Y(b) - Y(a))) };
      const rx = empilha ? 0 : MODO.moderno ? Math.min(4, esp / 3) : v.estilo ? 0 : Math.min(2, esp / 3), zero = empilha ? a : 0;
      const barra = mexe(svg('rect', { ...r, fill: (barras.length === 1 && est(v, 'cores')[cats[k].nome]) || s.cor, rx, class: empilha && esp > 6 ? 'pm-pilha' : 'pm-coluna' }, g), `b¦${s.nome}¦${cats[k].nome}`, hor ? { ...r, x: Xv(zero), width: 0 } : { ...r, y: Y(zero), height: 0 }, r);
      toca(barra, v, itens[k], cats[k].nome, i === 0 && n <= 30);
      if (er.mostra && (empilha && barras.length > 1)) {      // empilhada: o número fica dentro da fatia, quando cabe
        const t = pct ? fmt(b - a, f1) : numero(y, s.f), lt = t.length * 6.4 * kr;
        if (hor ? r.width > lt + 4 && r.height > 11 * kr : r.height > 14 * kr && r.width > lt) svg('text', { x: r.x + r.width / 2, y: r.y + r.height / 2 + 4 * kr, 'text-anchor': 'middle', class: 'pm-valor pm-er', ...sobreCor(s.cor) }, g, t);
      } else if (er.mostra !== false && (barras.length === 1 && !sec || er.mostra)) {
        const t = numero(y, s.f), meio = ini + esp / 2;
        if (hor) { if ((nb === 1 || esp > 10 * kr) && Xv(b) + t.length * 6.2 * kr + 6 < W) svg('text', { x: Xv(Math.max(0, b)) + 4, y: meio + 4 * kr, class: 'pm-valor pm-er' }, g, t); }
        else if (gr / nb * (nb > 1 ? 1 : passo / gr) > t.length * 6.4 * kr && Y(Math.max(b, 0)) - 4 > 8) svg('text', { x: meio, y: Y(Math.max(b, 0)) - 4, 'text-anchor': 'middle', class: 'pm-valor pm-er' }, g, t);
      }
    }));
    tracos.forEach((s, i) => {
      const e = sec ? e2 : e1, topo = (k) => (pz && linhaPura ? pz[k][i] && pz[k][i][1] : s.ys[k]);
      const trechos = []; let at = null;
      cats.forEach((_, k) => { if (topo(k) === null || topo(k) === undefined) { at = null; return; } if (!at) trechos.push((at = [])); at.push(k); });
      for (const t of trechos) {
        const d = t.map((k, j) => `${j ? 'L' : 'M'}${C(k).toFixed(1)},${Y(topo(k), e).toFixed(1)}`).join('');
        if (v.tipo === 'area') svg('path', { d: d + [...t].reverse().map((k) => `L${C(k).toFixed(1)},${Y(pz ? pz[k][i][0] : Math.max(0, e.a), e).toFixed(1)}`).join('') + 'Z', fill: s.cor, 'fill-opacity': pz ? 0.75 : 0.18 }, g);
        if (MODO.moderno && v.tipo === 'linha' && ss.length <= 3 && e.a <= 0 && t.length > 1) {      // só com o zero no eixo: área sem o zero engana
          const n = `pm-g-${v.id}-${i}`, q = svg('linearGradient', { id: n, x1: 0, y1: 0, x2: 0, y2: 1 }, svg('defs', {}, g)); svg('stop', { offset: 0, 'stop-color': s.cor, 'stop-opacity': 0.22 }, q); svg('stop', { offset: 1, 'stop-color': s.cor, 'stop-opacity': 0 }, q);
          const z = Y(0, e).toFixed(1), fecha = `L${C(t[t.length - 1]).toFixed(1)},${z}L${C(t[0]).toFixed(1)},${z}Z`; mexe(svg('path', { d: d + fecha, fill: `url(#${n})`, class: 'pm-area' }, g), `a¦${s.nome}¦${t[0]}`, { d: d.replace(/,[-\d.]+/g, ',' + z) + fecha }, { d: d + fecha });
        }
        mexe(svg('path', { d, fill: 'none', stroke: s.cor, 'stroke-width': MODO.moderno ? 2.5 : 2, 'stroke-linejoin': 'round' }, g), `l¦${s.nome}¦${t[0]}`, { d: d.replace(/,[-\d.]+/g, ',' + Y(Math.max(0, e.a), e).toFixed(1)) }, { d });
        if (t.length === 1 || cats.length <= 14) for (const k of t) svg('circle', { cx: C(k), cy: Y(topo(k), e), r: 3, fill: s.cor }, g);
        if (er.mostra) { let fim = -1e9; for (const k of t) { const r = numero(s.ys[k], s.f), meia = r.length * 3.2 * kr; if (C(k) - meia > fim) { svg('text', { x: Math.min(Math.max(C(k), meia), W - meia), y: Math.max(10 * kr, Y(topo(k), e) - 6), 'text-anchor': 'middle', class: 'pm-valor pm-er' }, g, r); fim = C(k) + meia + 4; } } }
      }
    });
    if (tracos.length && aqui(v)) itens.forEach((a, k) => { if (igual(a, aqui(v))) svg('line', { class: 'pm-escolha', y1: T, y2: T + ph, x1: C(k), x2: C(k) }, g); });
    const mira = svg('line', { class: 'pm-mira', y1: T, y2: T + ph, x1: -9, x2: -9 }, g), alvo = svg('rect', { x: hor ? 0 : L, y: T, width: hor ? W : pw, height: ph, fill: 'transparent' }, g);
    const perto = (ev) => { const r = g.getBoundingClientRect(), p = hor ? ((ev.clientY - r.top) / r.height) * H : ((ev.clientX - r.left) / r.width) * W; let k = 0; for (let j = 1; j < n; j++) if (Math.abs(C(j) - p) < Math.abs(C(k) - p)) k = j; return k; };
    if (itens.some(Boolean)) { const ir = TOQUE.ir; alvo.setAttribute('class', 'pm-toca'); alvo.addEventListener('click', (ev) => { const a = itens[perto(ev)]; if (a) { TOQUE_IR = ir; vai(v, a, alvo, false); } }); }
    if (vivo && linhaPura && cheias.length > 6 && denovo) {      // arrastar aproxima
      let ini = null; const faixa = svg('rect', { class: 'pm-faixa', x: 0, y: T, width: 0, height: ph }, g); g.setAttribute('class', 'pm-arrasta');
      alvo.addEventListener('pointerdown', (ev) => { ini = perto(ev); if (alvo.setPointerCapture) alvo.setPointerCapture(ev.pointerId); });
      alvo.addEventListener('pointermove', (ev) => { if (ini === null) return; const k = perto(ev); faixa.setAttribute('x', Math.min(C(ini), C(k))); faixa.setAttribute('width', Math.abs(C(k) - C(ini))); });
      alvo.addEventListener('pointerup', (ev) => { if (ini === null) return; const k = perto(ev), a = Math.min(ini, k), b = Math.max(ini, k); ini = null; faixa.setAttribute('width', 0); if (b > a) { jeito.corte = [cats[a].nome, cats[b].nome]; dica(null); denovo(); } });
      alvo.addEventListener('pointercancel', () => { ini = null; faixa.setAttribute('width', 0); });
    }
    alvo.addEventListener('pointermove', (ev) => {
      const r = g.getBoundingClientRect(), p = hor ? ((ev.clientY - r.top) / r.height) * H : ((ev.clientX - r.left) / r.width) * W;
      let k = 0; for (let j = 1; j < n; j++) if (Math.abs(C(j) - p) < Math.abs(C(k) - p)) k = j;
      if (!hor) { mira.setAttribute('x1', C(k)); mira.setAttribute('x2', C(k)); }
      dica(ev, cats[k].nome, [...ss.filter((s) => s.ys[k] !== null).map((s) => [s.cor, s.nome, fmt(s.ys[k], s.f)]), ...extra(k, ss.filter((s) => s.ys[k] !== null))]);
    });
    alvo.addEventListener('pointerleave', () => { dica(null); mira.setAttribute('x1', -9); mira.setAttribute('x2', -9); });
  }

  function pizza(corpo, v, linhas, cores, W, H) {
    const { cats, ss, extra } = series(v, linhas, cores), um = ss.length === 1, leg = v.colunas.find((c) => c.papel === 'serie');
    const fat = (um ? cats.map((c, k) => ({ nome: c.nome, y: ss[0].ys[k], a: item(v, c.l, ['eixo', 'serie']), mais: extra(k, [ss[0]]) })) : ss.map((s) => ({ nome: s.nome, y: s.ys[0], a: leg ? item(v, { [leg.nome]: s.leg }, ['serie']) : null, mais: extra(0, [s]) }))).filter((x) => x.y > 0).map((x, i) => ({ ...x, cor: est(v, 'cores')[x.nome] || cores[i % cores.length] }));
    [W, H] = legenda(corpo, fat, v, W, H);
    const t = fat.reduce((a, x) => a + x.y, 0), g = svg('svg', { viewBox: `0 0 ${W} ${H}`, width: '100%', height: H, role: 'img', 'aria-label': v.titulo || 'gráfico' }, corpo);
    const cx = W / 2, cy = H / 2, r = Math.min(W, H) / 2 - 8, ri = v.rosca ? r * 0.6 : 0; let a = -Math.PI / 2;
    for (const x of fat) {
      const b = a + (x.y / t) * Math.PI * 2 * 0.99999, P = (q, w) => `${cx + q * Math.cos(w)},${cy + q * Math.sin(w)}`, g1 = b - a > Math.PI ? 1 : 0;
      const p = svg('path', { d: `M${P(r, a)}A${r},${r} 0 ${g1} 1 ${P(r, b)}L${P(ri, b)}${ri ? `A${ri},${ri} 0 ${g1} 0 ${P(ri, a)}` : ''}Z`, fill: x.cor, class: 'pm-fatia' }, g), m = (a + b) / 2, part = x.y / t;
      toca(p, v, x.a, x.nome, fat.length <= 30);
      p.addEventListener('pointermove', (ev) => dica(ev, x.nome, [[x.cor, fmt(x.y, ss[0].f), br(part * 100, 1) + '%'], ...x.mais]));
      p.addEventListener('pointerleave', () => dica(null));
      if (part > 0.06) svg('text', { x: cx + (r + ri) / 2 * Math.cos(m) * (ri ? 1 : 1.2), y: cy + (r + ri) / 2 * Math.sin(m) * (ri ? 1 : 1.2) + 4, 'text-anchor': 'middle', class: 'pm-fat', ...sobreCor(x.cor) }, g, br(part * 100, 0) + '%');
      a = b;
    }
  }

  function dispersao(corpo, v, linhas, cores, W, H) {
    const de = (p) => v.colunas.find((c) => c.papel === p), cx = de('x'), cy = de('valor'), ct = de('tamanho'), cs = de('serie'), ce = v.colunas.filter((c) => c.papel === 'eixo');
    const ps = linhas.map((l) => ({ l, x: num(l[cx.nome]), y: num(l[cy.nome]), t: ct ? num(l[ct.nome]) : null })).filter((p) => p.x !== null && p.y !== null);
    const nomes = cs ? [...new Set(ps.map((p) => rot(p.l[cs.nome], cs.f)))] : [], cor = (p) => cores[cs ? nomes.indexOf(rot(p.l[cs.nome], cs.f)) % cores.length : 0];
    if (nomes.length) { [W, H] = legenda(corpo, nomes.map((n, i) => ({ nome: n, cor: cores[i % cores.length] })), v, W, H); }
    if (!ps.length) return;
    const lim = (k) => [Math.min(...ps.map((p) => p[k])), Math.max(...ps.map((p) => p[k]))], ex = escala(...lim('x')), ey = escala(...lim('y')), L = 60, B = 36, T = 8, R = 12, mt = Math.max(...ps.map((p) => p.t || 0)) || 1;
    const X = (x) => L + ((x - ex.a) / (ex.b - ex.a)) * (W - L - R), Y = (y) => H - B - ((y - ey.a) / (ey.b - ey.a)) * (H - B - T);
    const g = svg('svg', { viewBox: `0 0 ${W} ${H}`, width: '100%', height: H, role: 'img', 'aria-label': v.titulo || 'gráfico' }, corpo);
    for (const m of ey.marcas) { svg('line', { x1: L, x2: W - R, y1: Y(m), y2: Y(m), class: 'pm-grade' }, g); svg('text', { x: L - 6, y: Y(m) + 4, 'text-anchor': 'end', class: 'pm-eixo' }, g, fmt(m, cy.f, true)); }
    for (const m of ex.marcas) svg('text', { x: X(m), y: H - B + 16, 'text-anchor': 'middle', class: 'pm-eixo' }, g, fmt(m, cx.f, true));
    svg('text', { x: (L + W) / 2, y: H - 4, 'text-anchor': 'middle', class: 'pm-eixo' }, g, cx.rotulo);
    for (const p of ps) {
      const c = svg('circle', { cx: X(p.x), cy: Y(p.y), r: ct ? 4 + 16 * Math.sqrt(Math.max(0, p.t) / mt) : 5, fill: cor(p), 'fill-opacity': 0.7, class: 'pm-ponto' }, g);
      toca(c, v, item(v, p.l, ['eixo', 'serie']), ce.map((q) => rot(p.l[q.nome], q.f)).join(' · '), ps.length <= 30);
      c.addEventListener('pointermove', (ev) => dica(ev, ce.map((q) => rot(p.l[q.nome], q.f)).join(' · ') || v.titulo, [cx, cy, ct, ...v.colunas.filter((q) => q.papel === 'dica')].filter(Boolean).map((q) => [null, q.rotulo, fmt(p.l[q.nome], q.f)])));
      c.addEventListener('pointerleave', () => dica(null));
    }
  }

  const quadro = (corpo, v, W, H) => svg('svg', { viewBox: `0 0 ${W} ${H}`, width: '100%', height: H, role: 'img', 'aria-label': v.titulo || 'gráfico' }, corpo);
  const aoPassar = (e, titulo, itens) => { e.addEventListener('pointermove', (ev) => dica(ev, titulo, itens)); e.addEventListener('pointerleave', () => dica(null)); };
  const larguraTexto = (xs) => Math.max(0, ...xs.map((s) => s.length)) * 6.6 + 12;

  /** Cascata: cada item começa onde o anterior parou; no fim, o total. Percentual não se soma: sai sem o total. */
  const TOTAL = 'color-mix(in srgb,var(--pm-texto) 60%,var(--pm-cartao))';      // cor cheia: a grade não aparece por baixo
  function cascata(corpo, v, linhas, cores, W, H) {
    const { cats, ss, extra } = series(v, linhas, cores), f = ss[0].f, itens = []; let ac = 0;
    cats.forEach((c, k) => { const y = ss[0].ys[k]; if (y === null) return; itens.push({ nome: c.nome, mais: extra(k), de: ac, ate: ac + y, y, cor: cores[y < 0 ? 1 : 0] }); ac += y; });
    if (!itens.length) return;
    if (f.t !== 'percentual') itens.push({ nome: 'Total', de: 0, ate: ac, y: ac, cor: TOTAL });
    [W, H] = legenda(corpo, [{ nome: 'Aumenta', cor: cores[0] }, { nome: 'Reduz', cor: cores[1] }, ...(f.t === 'percentual' ? [] : [{ nome: 'Total', cor: TOTAL }])], v, W, H);
    const xs = itens.flatMap((i) => [i.de, i.ate]), e = escala(Math.min(0, ...xs), Math.max(0, ...xs)), tx = e.marcas.map((m) => fmt(m, f, true));
    const L = larguraTexto(tx), T = 16, B = 22, pw = W - L - 12, ph = H - T - B, Y = (y) => T + ph - ((y - e.a) / (e.b - e.a)) * ph, g = quadro(corpo, v, W, H), passo = pw / itens.length, bw = Math.min(passo * 0.72, 64);
    e.marcas.forEach((m, i) => { svg('line', { x1: L, x2: W - 12, y1: Y(m), y2: Y(m), class: m === 0 ? 'pm-zero' : 'pm-grade' }, g); svg('text', { x: L - 6, y: Y(m) + 4, 'text-anchor': 'end', class: 'pm-eixo' }, g, tx[i]); });
    const cada = Math.max(1, Math.ceil((Math.max(...itens.map((i) => Math.min(i.nome.length, 22))) * 6 + 10) / passo));
    itens.forEach((i, k) => {
      const c = L + passo * (k + 0.5), t = fmt(i.y, f, true), topo = Y(Math.max(i.de, i.ate));
      const r = svg('rect', { x: c - bw / 2, width: bw, y: topo, height: Math.max(1, Math.abs(Y(i.de) - Y(i.ate))), style: `fill:${i.cor}`, rx: 2, class: 'pm-cascata', 'data-de': i.de, 'data-ate': i.ate }, g);
      aoPassar(r, i.nome, [[i.cor, v.colunas.find((q) => q.papel === 'valor').rotulo, fmt(i.y, f)], [null, 'Acumulado', fmt(i.ate, f)], ...(i.mais || [])]);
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
    const dc = v.colunas.filter((c) => c.papel === 'dica'), ps = linhas.map((l) => ({ l, nome: eixos.map((c) => rot(l[c.nome], c.f)).join(' · '), y: num(l[cv.nome]), m: num(l[cm.nome]) })), xs = ps.flatMap((p) => [p.y, p.m]).filter((x) => x !== null);
    if (!xs.length) return;
    [W, H] = legenda(corpo, [{ nome: cv.rotulo, cor: cores[0] }, { nome: cm.rotulo + ' (traço)', cor: 'var(--pm-texto)' }], v, W, H);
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
      aoPassar(svg('rect', { x: 0, width: W, y: c - passo / 2, height: passo, fill: 'transparent' }, g), p.nome, [[cores[0], cv.rotulo, fmt(p.y, cv.f)], [null, cm.rotulo, fmt(p.m, cm.f)], ...(p.y !== null && p.m ? [[null, 'Parte da meta', br((p.y / p.m) * 100, 1) + '%']] : []), ...dc.map((q) => [null, q.rotulo, rot(p.l[q.nome], q.f)])]);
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
    const { cats, ss, extra } = series(v, linhas, cores), s = ss[0], cm = v.colunas.find((c) => c.papel === 'meta'), ks = cats.map((_, k) => k).filter((k) => s.ys[k] !== null);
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
    a.addEventListener('pointermove', (ev) => { const r = a.getBoundingClientRect(), k = Math.max(0, Math.min(cats.length - 1, Math.round(((ev.clientX - r.left) / r.width) * (cats.length - 1)))); dica(ev, cats[k].nome, [[cores[0], s.nome, s.ys[k] === null ? VAZIO : fmt(s.ys[k], s.f)], ...extra(k)]); });
    a.addEventListener('pointerleave', () => dica(null));
  }

  function tabela(corpo, v, linhas, total) {
    const cols = v.colunas.filter((c) => c.papel !== 'coluna'), cc = v.colunas.filter((c) => c.papel === 'coluna'), wrap = el('div', { class: 'pm-rolagem', tabindex: '0' }, corpo), t = el('table', {}, wrap);
    const cab = el('thead', {}, t), cor = el('tbody', {}, t), n = (c) => (c.papel === 'valor' ? 'n' : '');
    const cel = (l, c) => (c.papel === 'valor' ? fmt(l[c.nome], c.f) : rot(l[c.nome], c.f));
    if (!cc.length) {
      const h = el('tr', {}, cab); cols.forEach((c) => el('th', { class: n(c), scope: 'col', ...(c.descricao ? { title: c.descricao } : {}) }, h, c.rotulo));
      let ordem = null;
      const pinta = (ls) => { cor.textContent = ''; for (const l of ls) { const r = toca(el('tr', {}, cor), v, item(v, l, ['linha', 'eixo']), cel(l, cols[0]), ls.length <= 50); cols.forEach((c) => el('td', { class: n(c) }, r, cel(l, c))); } };
      [...h.children].forEach((th, i) => { th.tabIndex = 0; const ir = () => { const c = cols[i].nome; ordem = ordem && ordem[0] === c ? [c, -ordem[1]] : [c, cols[i].papel === 'valor' ? -1 : 1]; pinta([...linhas].sort((a, b) => { const x = a[c], y = b[c]; if (x === null || y === null) return x === y ? 0 : x === null ? 1 : -1; const p = num(x), q = num(y); return (p !== null && q !== null ? p - q : String(x).localeCompare(String(y), 'pt-BR')) * ordem[1]; })); }; th.onclick = ir; th.onkeydown = (e) => { if (e.key === 'Enter') ir(); }; });
      pinta(linhas);
      if (total && total.length) { const r = el('tr', {}, el('tfoot', {}, t)); cols.forEach((c, i) => el('td', { class: n(c) }, r, c.papel === 'valor' ? fmt(total[0][c.nome], c.f) : i === 0 ? 'Total' : '')); }
      return;
    }
    const lin = cols.filter((c) => c.papel === 'linha'), val = cols.filter((c) => c.papel === 'valor'), ch = (l, q) => q.map((c) => rot(l[c.nome], c.f)).join(' · ');
    const ks = [...new Map([...linhas].sort((a, b) => { for (const c of cc) { const x = a[c.nome], y = b[c.nome]; if (x !== y) return num(x) !== null && num(y) !== null ? num(x) - num(y) : String(x).localeCompare(String(y), 'pt-BR'); } return 0; }).map((l) => [ch(l, cc), 1])).keys()];
    const m = new Map(); for (const l of linhas) { const k = ch(l, lin); if (!m.has(k)) m.set(k, { l, c: {} }); m.get(k).c[ch(l, cc)] = l; }
    const h = el('tr', {}, cab); lin.forEach((c) => el('th', { scope: 'col' }, h, c.rotulo)); ks.forEach((k) => val.forEach((c) => el('th', { class: 'n', scope: 'col' }, h, val.length > 1 ? `${k} · ${c.rotulo}` : k)));
    for (const { l, c } of m.values()) { const r = toca(el('tr', {}, cor), v, item(v, l, ['linha']), ch(l, lin), m.size <= 50); lin.forEach((q) => el('td', {}, r, rot(l[q.nome], q.f))); ks.forEach((k) => val.forEach((q) => el('td', { class: 'n' }, r, c[k] ? fmt(c[k][q.nome], q.f) : ''))); }
    if (total && total.length) { const tt = {}; total.forEach((l) => { tt[ch(l, cc)] = l; }); const r = el('tr', {}, el('tfoot', {}, t)); lin.forEach((_, i) => el('td', {}, r, i ? '' : 'Total')); ks.forEach((k) => val.forEach((q) => el('td', { class: 'n' }, r, tt[k] ? fmt(tt[k][q.nome], q.f) : ''))); }
  }

  /** A matriz com subtotal: abre e fecha cada grupo. O número de cada nível vem pronto da consulta dele; nada é somado aqui. */
  const FECHADO = new WeakMap();      // o que a pessoa abriu ou fechou, enquanto a página está aberta
  function arvore(corpo, v, linhas, total, subs, chave) {
    const lin = v.colunas.filter((c) => c.papel === 'linha'), cc = v.colunas.filter((c) => c.papel === 'coluna'), val = v.colunas.filter((c) => c.papel === 'valor');
    const N = lin.length, passos = [...new Set([...v.subtotais.map((s) => s.linhas).filter((k) => k > 0), ...(v.cortada ? [] : [N])])].sort((a, b) => a - b), F = passos.length, GERAL = '\u0001', ch = (l) => cc.map((c) => rot(l[c.nome], c.f)).join(' · '), id = (l, k) => JSON.stringify(lin.slice(0, k).map((c) => (l[c.nome] === undefined ? null : l[c.nome])));
    const de = (k, com) => { if (k === N && com === !!cc.length) return linhas; if (k === 0 && com === !!cc.length) return total || []; const i = v.subtotais.findIndex((s) => s.linhas === k && s.coluna === com); return i < 0 ? [] : subs[i]; };
    const cel = new Map(), filhos = new Map(), visto = new Set();
    // k é o degrau da árvore; o último junta os níveis que não têm subtotal
    const poe = (l, k) => { const n = passos[k - 1], m = k > 1 ? passos[k - 2] : 0, q = id(l, n); if (visto.has(q)) return; if (k > 1) poe(l, k - 1); visto.add(q); const p = id(l, m); if (!filhos.has(p)) filhos.set(p, []); filhos.get(p).push({ k, id: q, nome: lin.slice(m, n).map((c) => rot(l[c.nome], c.f)).join(' · ') }); };
    for (let k = 0; k <= F; k++) { const n = k ? passos[k - 1] : 0; for (const com of cc.length ? [false, true] : [false]) for (const l of de(n, com)) { const q = id(l, n); if (!cel.has(q)) cel.set(q, {}); cel.get(q)[com ? ch(l) : GERAL] = l; if (k) poe(l, k); } }
    const ks = cc.length ? [...new Map([...(v.cortada ? v.subtotais.flatMap((s, i) => (s.coluna ? subs[i] : [])) : linhas)].sort((a, b) => { for (const c of cc) { const x = a[c.nome], y = b[c.nome]; if (x !== y) return num(x) !== null && num(y) !== null ? num(x) - num(y) : String(x).localeCompare(String(y), 'pt-BR'); } return 0; }).map((l) => [ch(l), 1])).keys()] : [];
    if (!cc.length || v.subtotais.some((s) => s.linhas && !s.coluna)) ks.push(GERAL);
    const cols = ks.flatMap((k) => val.map((c) => ({ k, c, nome: k !== GERAL ? (val.length > 1 ? `${k} · ${c.rotulo}` : k) : !cc.length ? c.rotulo : val.length > 1 ? `Total · ${c.rotulo}` : 'Total' })));
    if (!FECHADO.has(chave)) FECHADO.set(chave, new Map());
    const mexidos = FECHADO.get(chave), aberto = (o) => (mexidos.has(o.id) ? mexidos.get(o.id) : o.k < (v.abertos || 1));
    const wrap = el('div', { class: 'pm-rolagem', tabindex: '0' }, corpo), t = el('table', {}, wrap), h = el('tr', {}, el('thead', {}, t)), cor = el('tbody', {}, t);
    let ordem = null;
    const valor = (o, q) => { const l = (cel.get(o.id) || {})[q.k]; return l ? l[q.c.nome] : undefined; };
    const irmaos = (p) => { const ls = filhos.get(p) || []; if (!ordem) return ls; return [...ls].sort((a, b) => { const x = ordem[0] ? valor(a, ordem[0]) : a.nome, y = ordem[0] ? valor(b, ordem[0]) : b.nome, vx = x === null || x === undefined, vy = y === null || y === undefined; if (vx || vy) return vx - vy; const m = num(x), n = num(y); return (m !== null && n !== null ? m - n : String(x).localeCompare(String(y), 'pt-BR')) * ordem[1]; }); };
    const pinta = (foco) => {
      cor.textContent = '';
      (function desce(p) {
        for (const o of irmaos(p)) {
          const pai = o.k < F && filhos.has(o.id), ab = pai && aberto(o), r = el('tr', { class: pai ? 'pm-grupo' : '', 'data-nivel': o.k }, cor), c0 = el('td', { style: `padding-left:${8 + (o.k - 1) * 16 + (pai || F === 1 ? 0 : 18)}px` }, r);
          if (pai) { const b = el('button', { class: 'pm-abre', type: 'button', 'aria-expanded': String(ab), 'aria-label': `${ab ? 'Fechar' : 'Abrir'} ${o.nome}` }, c0, ab ? '▾' : '▸'); b.onclick = (e) => { if (e && e.stopPropagation) e.stopPropagation(); mexidos.set(o.id, !ab); pinta(o.id); }; if (foco === o.id && b.focus) b.focus(); }
          el('span', {}, c0, o.nome);
          cols.forEach((q) => { const y = ab && v.sem_subtotal ? undefined : valor(o, q); el('td', { class: 'n' }, r, y === undefined ? '' : fmt(y, q.c.f)); });
          toca(r, v, item(v, Object.fromEntries(lin.slice(0, passos[o.k - 1]).map((c, i) => [c.nome, JSON.parse(o.id)[i]])), ['linha']), o.nome, visto.size <= 50);
          if (ab) desce(o.id);
        }
      })('[]');
    };
    const ir = (q) => { ordem = ordem && ordem[0] === q ? [q, -ordem[1]] : [q, q ? -1 : 1]; pinta(); };
    const th0 = el('th', { scope: 'col' }, h);
    if (F > 1) { const b = el('button', { class: 'pm-abre', type: 'button', 'aria-label': 'Abrir ou fechar todos os grupos', title: 'Abrir ou fechar tudo' }, th0, '±'); b.onclick = (e) => { if (e && e.stopPropagation) e.stopPropagation(); const gs = [...filhos.values()].flat().filter((o) => o.k < F && filhos.has(o.id)), abrir = gs.some((o) => !aberto(o)); gs.forEach((o) => mexidos.set(o.id, abrir)); pinta(); }; }
    el('span', {}, th0, lin.slice(0, passos[F - 1]).map((c) => c.rotulo).join(' › '));
    [[th0, null], ...cols.map((q) => [el('th', { class: 'n', scope: 'col', ...(q.c.descricao ? { title: q.c.descricao } : {}) }, h, q.nome), q])].forEach(([th, q]) => { th.tabIndex = 0; th.onclick = () => ir(q); th.onkeydown = (e) => { if (e.key === 'Enter' && e.target === th) ir(q); }; });
    pinta();
    if (total && total.length && !v.sem_subtotal) { const r = el('tr', {}, el('tfoot', {}, t)); el('td', {}, r, 'Total'); cols.forEach((q) => { const y = valor({ id: '[]' }, q); el('td', { class: 'n' }, r, y === undefined ? '' : fmt(y, q.c.f)); }); }
  }

  /** Cores e letras da tabela do original. A linha alternada entra por CSS, para seguir valendo ao reordenar. */
  function vestir(corpo, v) {
    const t = corpo.querySelector('table'); if (!t || !v.estilo) return;
    for (const [g, n] of [['cabecalho', 'th'], ['celulas', 'td'], ['total', 'tt']]) { const s = est(v, g); for (const [k, q] of [['cor', 'cor'], ['fundo', 'fundo'], ['fundo2', 'fundo2'], ['fonte', 'fonte']]) if (s[k]) t.style.setProperty(`--pm-${n}-${q}`, s[k]); if (s.tam) t.style.setProperty(`--pm-${n}-tam`, s.tam + 'px'); if (s.negrito !== undefined) t.style.setProperty(`--pm-${n}-peso`, s.negrito ? '700' : '400'); }
    t.classList.add('pm-vestida');
    const f = t.querySelector('tfoot'); if (f && est(v, 'total').mostra === false) f.remove();
  }

  const FORMAS = { cascata, calor, meta: barraMeta, multiplos, tendencia };

  function visual(alvo, v, linhas, total, cores, subs, toque = null) {
    TOQUE = toque; FILA = []; DENOVO = () => { const foco = typeof document.activeElement === 'object' && document.activeElement && document.activeElement.dataset && document.activeElement.dataset.s; visual(alvo, v, linhas, total, cores, subs, toque); if (foco) [...alvo.querySelectorAll('[data-s]')].filter((b) => b.dataset.s === foco).forEach((b) => b.focus()); };
    desenha(alvo, v, linhas, total, cores, subs); solta(v.id);
    if (VOLTA && VOLTA.id === v.id) {      // o clique redesenha: a rolagem e o foco voltam para onde estavam
      const q = VOLTA; VOLTA = null; const r = alvo.querySelector && alvo.querySelector('.pm-rolagem'); if (r) r.scrollTop = q.topo;
      const e = q.tecla && alvo.querySelectorAll && [...alvo.querySelectorAll('[data-c]')].find((x) => x.getAttribute('data-c') === q.c); if (e) e.focus({ preventScroll: true });
    }
  }

  function desenha(alvo, v, linhas, total, cores, subs) {
    alvo.textContent = '';
    const E = (g) => est(v, g), cx = E('caixa');
    limpa(alvo); if (alvo.classList) alvo.classList.remove('pm-cartao');
    const dono = (alvo.closest && alvo.closest('.pm-v')) || alvo; moldura(dono, cx); if (dono.classList) dono.classList.toggle('pm-chato', !!v.chato); alvo.pmVestido = true;      // no React, a caixa é o elemento de fora
    for (const [n, g] of [['ec', 'eixo_cat'], ['ev', 'eixo_val'], ['er', 'rotulos']]) { const s = E(g); if (s.cor) alvo.style.setProperty(`--pm-${n}-cor`, s.cor); if (s.tam) alvo.style.setProperty(`--pm-${n}-tam`, s.tam + 'px'); if (s.fonte) alvo.style.setProperty(`--pm-${n}-fonte`, s.fonte); }
    if (E('eixo_val').cor_grade) alvo.style.setProperty('--pm-linha', E('eixo_val').cor_grade);
    if (v.tipo === 'texto') { const ps = v.estilo && v.estilo.paragrafos; v.texto.forEach((t, i) => letra(el(!ps && i === 0 && v.texto.length > 1 ? 'h2' : 'p', { class: 'pm-texto' }, alvo, t), (ps && ps[i]) || {})); return; }
    const sub = v.sub_coluna && linhas && linhas[0] ? linhas[0][v.sub_coluna] : v.subtitulo;
    const topo = el('div', { class: 'pm-topo' }, alvo);
    const tit = v.titulo && E('titulo').mostra !== false ? v.titulo : null;
    if (tit) letra(el('h3', {}, topo, tit), E('titulo'));
    if (sub && v.tipo !== 'kpi') letra(el('p', { class: 'pm-sub' }, topo, sub), E('sub'));
    if (v.pendente) { el('p', { class: 'pm-pendente' }, alvo, 'Não convertido: ' + v.pendente); return; }
    const corpo = el('div', { class: 'pm-corpo' }, alvo);
    if (v.cortada) {      // o detalhe ficou fora do arquivo: valem os níveis que têm número
      const ok = v.subtotais.map((s, i) => [s, (subs || [])[i]]).filter(([, l]) => l);
      if (ok.some(([s, l]) => s.linhas && l.length)) { el('p', { class: 'pm-sub', title: v.cortada }, topo, 'Só os níveis de cima: o detalhe ' + v.cortada); arvore(corpo, { ...v, subtotais: ok.map(([s]) => s) }, [], total, ok.map(([, l]) => l), v); vestir(corpo, v); return; }
      el('p', { class: 'pm-sub' }, corpo, 'Sem dado para este filtro.'); return;
    }
    if (!linhas || !linhas.length) { el('p', { class: 'pm-sub' }, corpo, linhas ? 'Sem dado para este filtro.' : 'Ainda sem números: falta consultar o Databricks.'); return; }
    if (v.tipo === 'kpi') {
      const vs = v.colunas.filter((c) => c.papel === 'valor'), d = el('div', { class: 'pm-kpis' }, corpo), ev = E('valor'), en = E('nome');
      if (v.estilo) { alvo.classList.add('pm-cartao'); if (ev.alinha) d.style.justifyContent = { left: 'flex-start', center: 'center', right: 'flex-end' }[ev.alinha]; }
      if (v.estilo && v.estilo.colunas > 1 && vs.length > 1) Object.assign(d.style, { display: 'grid', gridTemplateColumns: `repeat(${Math.min(v.estilo.colunas, vs.length)}, 1fr)` });
      for (const c of vs) {
        const x = el('div', {}, d), y = linhas[0][c.nome], b = el('div', { class: 'pm-kpi' }, x, y === null || y === undefined ? VAZIO : fmt(y, { ...c.f, ...(ev.unidade ? { unidade: ev.unidade } : {}), ...(ev.casas !== undefined ? { dec: ev.casas } : {}) }, true));
        if (num(y) !== null && c.f.t !== 'data' && c.f.t !== 'ano' && c.f.t !== 'texto') { const certo = b.textContent, f = { ...c.f, ...(ev.unidade ? { unidade: ev.unidade } : {}), ...(ev.casas !== undefined ? { dec: ev.casas } : {}) }; mexe(b, 'k¦' + c.nome, { n: 0 }, { n: num(y) }, (q) => { b.textContent = q.n === num(y) ? certo : fmt(Number.isInteger(num(y)) ? Math.round(q.n) : q.n, f, true); }); }
        letra(b, ev, 1.25); b.title = fmt(y, c.f) + (c.descricao ? ' · ' + c.descricao : '');
        if (en.mostra !== false && (vs.length > 1 || !tit || en.mostra)) { const q = el('div', { class: 'pm-sub' }, x, c.rotulo); letra(q, { ...(ev.alinha ? { alinha: ev.alinha } : {}), ...en }); if (en.pos && !/below/i.test(en.pos)) x.insertBefore(q, b); }
      }
      const ms = v.colunas.filter((q) => q.papel === 'meta'), y = num(linhas[0][vs[0].nome]), m = ms.length === 1 && vs.length === 1 ? num(linhas[0][ms[0].nome]) : null;
      if (y !== null && m > 0 && y >= 0) {
        const t = Math.max(y, m) * 1.1, g = svg('svg', { viewBox: '0 0 100 12', width: '100%', height: 12, preserveAspectRatio: 'none', role: 'img', 'aria-label': `${br((y / m) * 100, 1)}% da meta` }, corpo);
        svg('rect', { x: 0, y: 3, width: 100, height: 6, class: 'pm-trilho' }, g); svg('rect', { x: 0, y: 3, width: (y / t) * 100, height: 6, fill: cores[0], class: 'pm-barra' }, g); svg('rect', { x: (m / t) * 100 - 0.4, y: 0, width: 0.8, height: 12, class: 'pm-meta' }, g);
      }
      for (const c of v.colunas.filter((q) => q.papel === 'meta' || q.papel === 'apoio')) el('p', { class: 'pm-sub' }, corpo, `${c.rotulo}: ${fmt(linhas[0][c.nome], c.f, true)}`);
      if (sub) letra(el('p', { class: 'pm-sub' }, corpo, sub), E('sub'));
      return;
    }
    // no celular a página vira uma coluna: o gráfico usa a largura que tem, e não a do original encolhida
    const largo = typeof innerWidth === 'number' && innerWidth <= 800 && alvo.clientWidth ? alvo.clientWidth : v.w;
    const m = cx.margem || [12, 14, 12, 14], b2 = 2 * (cx.larg || 0), alto = (s, pad) => (s.tam ? Math.round(s.tam * 1.35) + 2 : pad);
    const W = Math.max(160, largo - m[1] - m[3] - b2), H = Math.max(v.estilo ? 40 : 90, (largo === v.w ? v.h : Math.max(220, Math.min(v.h, 320))) - m[0] - m[2] - b2 - (tit ? alto(E('titulo'), 20) : 0) - (sub ? alto(E('sub'), 18) : 0));
    if (v.tipo === 'tabela' || v.tipo === 'matriz') { corpo.style.height = H + 'px'; const pronta = v.subtotais && subs && subs.length === v.subtotais.length && subs.every(Boolean); (pronta ? arvore : tabela)(corpo, v, linhas, total, subs, v); vestir(corpo, v); }
    else if (v.tipo === 'pizza') pizza(corpo, v, linhas, cores, W, H);
    else if (v.tipo === 'dispersao') dispersao(corpo, v, linhas, cores, W, H);
    else (FORMAS[v.tipo] || cartesiano)(corpo, v, linhas, cores, W, H, true);
  }
  return { clique, cruza, modo, moderno, legivel, estilos, lembrado, visual, pagina, lugar, juntar, vista, apertar, botoes, fmt, num, rot, escala };
})();
export default Motor;
