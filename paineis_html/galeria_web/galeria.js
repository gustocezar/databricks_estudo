// A galeria: só desenha. Toda conta, frase e ordem de faixa vem pronta de galeria.py.
const G = JSON.parse(document.getElementById('galeria').textContent), CORES = JSON.parse(document.getElementById('cores').textContent);
const $ = (id) => document.getElementById(id), tela = $('tela'), MS = G.modelos, NOMES = Object.keys(MS), calmo = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion:reduce)').matches;
let tema = /claro/.test(location.hash) ? 'claro' : 'escuro', C = CORES[tema], pedido = G.pedido, vivos = [], relogio = null;
const el = (tag, attrs = {}, pai = null, txt = null) => { const e = document.createElement(tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (txt !== null) e.textContent = txt; if (pai) pai.appendChild(e); return e; };
const br = (x, c) => x.toLocaleString('pt-BR', { minimumFractionDigits: c, maximumFractionDigits: c });
function fmt(v, f) {
  if (v === null || v === undefined) return '—';
  if (f === 'percentual') return br(v * 100, 1) + '%';
  if (f === 'moeda') { const a = Math.abs(v); return 'R$ ' + (a >= 1e9 ? br(v / 1e9, 2) + ' bi' : a >= 1e6 ? br(v / 1e6, 2) + ' mi' : a >= 1e3 ? br(v / 1e3, 1) + ' mil' : br(v, 2)); }
  return br(v, f === 'quantidade' || Number.isInteger(v) ? 0 : 2);
}
/** Nome que vem do banco é texto: a dica do ECharts aceita HTML, então ele entra sem marcação. */
const seguro = (x) => String(x).replace(/[&<>"']/g, (c) => '&#' + c.charCodeAt(0) + ';');
const palavras = (t) => (t.toLowerCase().normalize('NFD').replace(/\p{Mn}/gu, '').match(/[a-z]+/g) || []).filter((p) => p.length >= 3);
/** A mesma conta de galeria.py: os modelos que o dado permite, do que mais combina com o pedido para o que menos combina. */
function ordem(texto) {
  const ps = [...new Set(palavras(texto))];
  return NOMES.filter((n) => MS[n].dados).map((n) => ({ modelo: n, por: ps.filter((p) => MS[n].palavras.some((r) => p.startsWith(r))).sort() })).sort((a, b) => b.por.length - a.por.length);
}
const mistura = (a, b, t) => '#' + [1, 3, 5].map((k) => Math.round(parseInt(a.slice(k, k + 2), 16) * (1 - t) + parseInt(b.slice(k, k + 2), 16) * t).toString(16).padStart(2, '0')).join('');
const escala = (n) => Array.from({ length: n }, (_, i) => mistura(C.escala[0], C.escala[1], n > 1 ? i / (n - 1) : 1));
const claro = (h) => { const [r, g, b] = [1, 3, 5].map((k) => { const v = parseInt(h.slice(k, k + 2), 16) / 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
const sobre = (h) => (claro(h) > 0.179 ? '#000000' : '#ffffff');      // o texto que se lê sobre a cor
const alfa = (h, a) => h + Math.round(a * 255).toString(16).padStart(2, '0');

// ---------- peças dos gráficos ----------
const texto = () => ({ color: mistura(C.texto, C.cartao, 0.3), fontFamily: 'inherit', fontSize: 11.5 });
const base = (o) => ({ animation: !calmo, animationDuration: 900, animationDurationUpdate: 700, animationEasing: 'cubicOut', animationEasingUpdate: 'cubicInOut', textStyle: { fontFamily: getComputedStyle(document.body).fontFamily }, aria: { enabled: true }, grid: { left: 8, right: 16, top: 26, bottom: 4, containLabel: true },
  tooltip: { backgroundColor: C.cartao, borderColor: alfa(C.texto, 0.18), textStyle: { color: C.texto, fontSize: 12.5 }, confine: true, ...(o.tooltip || {}) }, ...Object.fromEntries(Object.entries(o).filter(([k]) => k !== 'tooltip')) });
const eixoX = (d) => ({ type: 'category', data: d, axisLabel: { ...texto(), hideOverlap: true }, axisTick: { show: false }, axisLine: { lineStyle: { color: alfa(C.texto, 0.2) } } });
const eixoY = (f, o = {}) => ({ type: 'value', splitNumber: 4, axisLabel: { ...texto(), formatter: (v) => fmt(v, f) }, splitLine: { lineStyle: { color: alfa(C.texto, 0.09) } }, ...o });
const semEixo = { xAxis: { show: false, type: 'category' }, yAxis: { show: false, type: 'value' }, grid: { left: 0, right: 0, top: 14, bottom: 0 }, tooltip: { show: false }, legend: { show: false } };
const estreita = () => innerWidth < 620;
const poe = (alvo, op) => { const g = echarts.init(alvo, null, { renderer: 'canvas' }); g.setOption(base(op)); vivos.push(g); return g; };
const degrade = (c) => new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: alfa(c, 0.42) }, { offset: 1, color: alfa(c, 0) }]);

const F = {
  linha: (t, mini) => ({ xAxis: { ...eixoX(t.x), boundaryGap: false }, yAxis: eixoY(t.formato, { scale: true }), grid: { left: 8, right: 46, top: 30, bottom: 4, containLabel: true }, tooltip: { trigger: 'axis', valueFormatter: (v) => fmt(v, t.formato) }, ...(mini ? semEixo : {}), ...(mini ? { yAxis: { show: false, type: 'value', scale: true }, xAxis: { show: false, type: 'category', boundaryGap: false } } : {}),
    series: [{ name: t.nome, type: 'line', data: t.y, smooth: 0.25, smoothMonotone: 'x', symbol: 'circle', symbolSize: 7, showSymbol: false, lineStyle: { width: 3, color: C.series[0] }, itemStyle: { color: C.series[0] }, areaStyle: mini ? { color: degrade(C.series[0]) } : undefined,
      ...(mini ? {} : { endLabel: { show: false }, markPoint: { symbol: 'circle', symbolSize: 10, itemStyle: { color: C.series[0], borderColor: C.cartao, borderWidth: 2 }, label: { position: 'top', color: C.texto, fontWeight: 600, formatter: (p) => fmt(p.value, t.formato) }, data: [{ type: 'max' }, { type: 'min' }] } }) }] }),
  variacao: (c) => { const d = c.itens.map((n, i) => [n, c.variacao[i]]).filter((x) => x[1] !== null).sort((a, b) => a[1] - b[1]); return { xAxis: eixoY(c.formato, { splitNumber: 3 }), yAxis: { ...eixoX(d.map((x) => x[0])), axisLabel: texto(), axisLine: { show: false } }, grid: { left: 8, right: 70, top: 6, bottom: 4, containLabel: true }, tooltip: { trigger: 'item', valueFormatter: (v) => fmt(v, c.formato) },
    series: [{ name: 'Variação', type: 'bar', barMaxWidth: 22, data: d.map(([, v]) => ({ value: v, itemStyle: { color: C.series[v < 0 ? 0 : 1], borderRadius: v < 0 ? [5, 0, 0, 5] : [0, 5, 5, 0] }, label: { position: 'right' } })), label: { show: true, color: C.texto, fontSize: 11.5, formatter: (p) => (p.value > 0 ? '+' : '') + fmt(p.value, c.formato) }, animationDelay: (i) => i * 90 }] }; },
  rosca: (c, mini) => { const k = c.x.length - 1, cor = c.faixas ? escala(c.itens.length) : C.series; return { tooltip: { trigger: 'item', valueFormatter: (v) => fmt(v, c.formato), show: !mini }, legend: { show: !mini, bottom: 0, icon: 'circle', textStyle: texto(), type: 'scroll' },
    ...(mini || c.somas[k] === null ? {} : { title: { text: fmt(c.somas[k], c.formato), subtext: c.x[k], left: 'center', top: '34%', textStyle: { color: C.texto, fontSize: 19 }, subtextStyle: texto() } }),
    series: [{ name: c.nome, type: 'pie', radius: ['56%', '80%'], center: ['50%', mini ? '50%' : '44%'], padAngle: 2, itemStyle: { borderRadius: 6 }, label: { show: false }, data: c.itens.map((n, i) => ({ name: n, value: c.valores[i][k], itemStyle: { color: cor[i % cor.length] } })) }] }; },
  quadro: (c, k, mini) => { const cor = escala(c.itens.length), maior = Math.max(...c.valores.flat().filter((v) => v !== null)); return { ...(mini ? semEixo : {}), xAxis: { ...eixoX(c.itens), show: !mini }, yAxis: eixoY(c.formato, { max: mini ? maior : maior * 1.08, show: !mini, axisLabel: { ...texto(), showMaxLabel: false, formatter: (v) => fmt(v, c.formato) } }), tooltip: { trigger: 'item', show: !mini, valueFormatter: (v) => fmt(v, c.formato) },
    series: [{ name: c.nome, type: 'bar', barWidth: '62%', data: c.valores.map((l, i) => ({ value: l[k], itemStyle: { color: cor[i], borderRadius: [8, 8, 0, 0] } })), label: { show: !mini, position: 'top', color: C.texto, fontWeight: 600, valueAnimation: !calmo, formatter: (p) => fmt(p.value, c.formato) } }] }; },
  rio: (c) => { const cor = escala(c.itens.length); return { color: cor, xAxis: { ...eixoX(c.x), boundaryGap: false }, yAxis: eixoY('percentual', { max: 1, interval: 0.25, axisLabel: { ...texto(), formatter: (v) => br(v * 100, 0) + '%' } }), legend: { top: 0, icon: 'circle', textStyle: texto(), type: 'scroll' }, grid: { left: 8, right: 18, top: 34, bottom: 4, containLabel: true }, tooltip: { trigger: 'axis', valueFormatter: (v) => fmt(v, 'percentual') },
    series: c.itens.map((n, i) => ({ name: n, type: 'line', stack: 't', smooth: 0.3, smoothMonotone: 'x', symbol: 'none', lineStyle: { width: 1, color: C.cartao }, areaStyle: { opacity: 1, color: cor[i] }, emphasis: { focus: 'series' }, data: c.partes[i] })) }; },
  calor: (c) => { const teto = Math.max(...c.partes.flat().filter((v) => v !== null)) || 1, de = mistura(C.cartao, C.escala[0], 0.35); return { xAxis: { ...eixoX(c.x), splitArea: { show: false } }, yAxis: { ...eixoX(c.itens), axisLine: { show: false } }, grid: { left: 8, right: 8, top: 6, bottom: 4, containLabel: true }, tooltip: { formatter: (p) => `${p.marker}${seguro(c.itens[p.value[1]])}, ${seguro(c.x[p.value[0]])}: <b>${fmt(p.value[2], 'percentual')}</b>` },
    visualMap: { show: false, min: 0, max: teto, inRange: { color: [de, C.escala[1]] } },
    series: [{ type: 'heatmap', data: c.partes.flatMap((l, i) => l.map((v, k) => [k, i, v]).filter((x) => x[2] !== null)).map((x) => ({ value: x, label: { color: sobre(mistura(de, C.escala[1], x[2] / teto)) } })), itemStyle: { borderColor: C.cartao, borderWidth: 3, borderRadius: 7 }, label: { show: true, fontSize: 11.5, formatter: (p) => br(p.value[2] * 100, 0) + '%' } }] }; },
  mapa: (g, mini) => ({ tooltip: { show: !mini, formatter: (p) => `${seguro(p.name)}: <b>${fmt(p.value, g.formato)}</b>` }, series: [{ type: 'treemap', roam: false, nodeClick: false, breadcrumb: { show: false }, left: 0, right: 0, top: 0, bottom: 0, itemStyle: { gapWidth: 4, borderColor: C.cartao, borderRadius: 8 }, label: { show: !mini, fontSize: 13, lineHeight: 18, fontWeight: 600, color: '#ffffff', textBorderColor: 'rgba(0,0,0,.55)', textBorderWidth: 2, formatter: (p) => `${p.name}\n${fmt(p.value, g.formato)}` },
    data: g.linhas.map((x, i) => ({ name: x.nome, value: x.valor, itemStyle: { color: C.series[i % C.series.length] }, ...(mini || x.parte >= 0.1 ? {} : { label: { show: false } }) })) }] }),
  bolhas: (g) => { const m = Math.max(...g.linhas.map((x) => x.medio || 0)) || 1; return { xAxis: { ...eixoY('quantidade', { scale: true }), name: g.quantidade, nameLocation: 'middle', nameGap: 28, nameTextStyle: texto() }, yAxis: { ...eixoY(g.formato, { scale: true }) }, grid: { left: 8, right: 40, top: 34, bottom: 26, containLabel: true }, tooltip: { formatter: (p) => `<b>${seguro(p.name)}</b><br>${seguro(g.nome)}: ${fmt(p.value[1], g.formato)}<br>${seguro(g.quantidade)}: ${fmt(p.value[0], 'quantidade')}<br>Média: ${fmt(p.value[2], g.formato)}` },
    series: [{ type: 'scatter', data: g.linhas.map((x, i) => ({ name: x.nome, value: [x.quantidade, x.valor, x.medio], itemStyle: { color: alfa(C.series[i % C.series.length], 0.8), borderColor: C.cartao, borderWidth: 2 } })).filter((x) => x.value[0] !== null), symbolSize: (v) => 16 + 44 * Math.sqrt((v[2] || 0) / m), label: { show: true, position: 'top', color: C.texto, fontSize: 11.5, formatter: (p) => p.name }, labelLayout: { hideOverlap: true }, emphasis: { focus: 'self', scale: 1.15 } }] }; },
  cascata: (p, f, mini) => { const nomes = [p.de, ...p.partes.map((x) => x.item), p.para], chao = [0], barra = [p.inicio]; let ac = p.inicio, baixo = Math.min(p.inicio, p.fim), cima = Math.max(p.inicio, p.fim);
    for (const { valor: v } of p.partes) { chao.push(Math.min(ac, ac + v)); barra.push(Math.abs(v)); ac += v; baixo = Math.min(baixo, ac); cima = Math.max(cima, ac); } chao.push(0); barra.push(p.fim);
    const folga = (cima - baixo) * 0.25 || cima * 0.1 || 1, n = nomes.length - 1, real = (i) => (i === 0 ? p.inicio : i === n ? p.fim : p.partes[i - 1].valor), sinal = (i) => (i > 0 && i < n && real(i) > 0 ? '+' : '') + fmt(real(i), f);
    const deita = !mini && estreita(), itens = { ...eixoX(nomes), show: !mini, inverse: deita, axisLabel: { ...texto(), interval: 0, width: 92, overflow: 'break' } }, valor = eixoY(f, { show: !mini, min: Math.max(0, baixo - folga), max: cima + folga, axisLabel: { ...texto(), showMinLabel: false, showMaxLabel: false, show: !deita, formatter: (v) => fmt(v, f) } });
    return { ...(mini ? semEixo : {}), xAxis: deita ? valor : itens, yAxis: deita ? itens : valor, ...(deita ? { grid: { left: 4, right: 76, top: 6, bottom: 4, containLabel: true } } : {}), tooltip: { show: !mini, formatter: (q) => `${seguro(nomes[q.dataIndex])}: <b>${sinal(q.dataIndex)}</b>` },
      series: [{ type: 'bar', stack: 'c', silent: true, itemStyle: { color: 'transparent' }, data: chao }, { type: 'bar', stack: 'c', barWidth: '58%', animationDelay: (i) => i * 120, label: { show: !mini, position: deita ? 'right' : 'top', color: C.texto, fontWeight: 600, fontSize: 11.5, formatter: (q) => sinal(q.dataIndex) },
        data: barra.map((v, i) => ({ value: v, itemStyle: { borderRadius: 5, color: i === 0 || i === n ? mistura(C.texto, C.cartao, 0.45) : C.series[real(i) < 0 ? 0 : 1] } })) }] }; },
  meta: (d, mini) => ({ ...(mini ? semEixo : {}), xAxis: { ...eixoX(d.x), show: !mini }, yAxis: eixoY(d.formato, { show: !mini }), legend: { show: !mini, top: 0, textStyle: texto() }, grid: mini ? semEixo.grid : { left: 8, right: 16, top: 34, bottom: 4, containLabel: true }, tooltip: { show: !mini, trigger: 'axis', valueFormatter: (v) => fmt(v, d.formato) },
    series: [{ name: d.nomes[0], type: 'bar', barWidth: '56%', itemStyle: { color: C.series[0], borderRadius: [5, 5, 0, 0] }, data: d.real, animationDelay: (i) => i * 50 }, { name: d.nomes[1], type: 'scatter', symbol: 'rect', symbolSize: mini || estreita() ? [14, 3] : [38, 4], itemStyle: { color: C.texto }, data: d.meta, z: 5 }] }),
  desvio: (d) => ({ xAxis: { ...eixoX(d.x), axisLabel: { ...texto(), hideOverlap: true }, axisLine: { onZero: true, lineStyle: { color: alfa(C.texto, 0.35) } }, position: 'bottom' }, yAxis: eixoY(d.formato), tooltip: { trigger: 'axis', valueFormatter: (v) => fmt(v, d.formato) },
    series: [{ name: 'Desvio', type: 'bar', barWidth: '56%', data: d.desvio.map((v) => ({ value: v, itemStyle: { color: C.series[v < 0 ? 1 : 0], borderRadius: v < 0 ? [0, 0, 5, 5] : [5, 5, 0, 0] } })), animationDelay: (i) => i * 50 }] }),
  acumulado: (d) => ({ xAxis: { ...eixoX(d.x), boundaryGap: false }, yAxis: eixoY(d.formato), grid: { left: 8, right: 18, top: 16, bottom: 4, containLabel: true }, tooltip: { trigger: 'axis', valueFormatter: (v) => fmt(v, d.formato) },
    series: [{ name: 'Desvio somado', type: 'line', symbolSize: 7, data: d.somado, lineStyle: { width: 3, color: C.series[0] }, itemStyle: { color: C.series[0] }, areaStyle: { color: alfa(C.series[0], 0.18), origin: 0 }, markLine: { silent: true, symbol: 'none', label: { show: false }, lineStyle: { color: alfa(C.texto, 0.5), type: 'solid' }, data: [{ yAxis: 0 }] } }] }),
  safra: (d, base = null, mini) => ({ ...(mini ? semEixo : {}), xAxis: { ...eixoX(d.x), show: !mini }, yAxis: eixoY('percentual', { show: !mini, max: mini ? undefined : 1, interval: mini ? undefined : 0.25 }), tooltip: { show: !mini, formatter: (p) => `Safra ${seguro(p.name)}: <b>${d.textos[p.dataIndex]}</b>` },
    series: [{ name: d.nome, type: 'bar', barWidth: '56%', cursor: 'pointer', data: d.y.map((v, i) => ({ value: v, itemStyle: { color: base === null || base === i ? C.series[0] : alfa(C.series[0], 0.45), borderRadius: [8, 8, 0, 0] } })), label: { show: !mini, position: 'top', color: C.texto, fontSize: 12, lineHeight: 16, formatter: (p) => d.textos[p.dataIndex] + (base === null || base === p.dataIndex ? '' : '\n' + d.contra[base][p.dataIndex]) }, animationDelay: (i) => i * 90 }] }),
  corrida: (c, k, mini) => ({ xAxis: { ...eixoY(c.formato, { max: Math.max(...c.valores.flat()), show: false }) }, yAxis: { type: 'category', data: c.itens, inverse: true, show: !mini, axisLabel: { ...texto(), fontSize: 13 }, axisTick: { show: false }, axisLine: { show: false }, animationDuration: 300, animationDurationUpdate: 300 }, grid: mini ? { left: 12, right: 12, top: 14, bottom: 10 } : { left: 8, right: 84, top: 6, bottom: 4, containLabel: true }, tooltip: { show: !mini, valueFormatter: (v) => fmt(v, c.formato) },
    series: [{ name: c.nome, type: 'bar', realtimeSort: true, barWidth: '62%', data: c.valores.map((l, i) => ({ value: l[k], itemStyle: { color: C.series[i % C.series.length], borderRadius: [0, 7, 7, 0] } })), label: { show: !mini, position: 'right', color: C.texto, fontWeight: 600, valueAnimation: !calmo, formatter: (p) => fmt(p.value, c.formato) } }] }),
  linhas: (c) => ({ xAxis: { ...eixoX(c.x), boundaryGap: false }, yAxis: eixoY(c.formato), legend: { top: 0, icon: 'circle', textStyle: texto(), type: 'scroll' }, grid: { left: 8, right: 18, top: 34, bottom: 4, containLabel: true }, tooltip: { trigger: 'axis', valueFormatter: (v) => fmt(v, c.formato) },
    series: c.itens.map((n, i) => ({ name: n, type: 'line', smooth: 0.25, smoothMonotone: 'x', symbolSize: 7, lineStyle: { width: 3 }, color: C.series[i % C.series.length], emphasis: { focus: 'series' }, data: c.valores[i] })) }),
};
const MINI = { variacao: (d) => F.cascata(d.passos[d.passos.length - 1], d.formato, true), meta: (d) => F.meta(d, true), safra: (d) => F.safra(d, null, true), corrida: (d) => F.corrida(d.composicao, d.composicao.x.length - 1, true),
  executivo: (d) => F.linha(d.tendencia, true), atraso: (d, k) => F.quadro(d.composicao, k ?? d.composicao.x.length - 1, true), fila: (d) => F.mapa(d.grupos, true) };

// ---------- a vitrine ----------
function limpa() { clearInterval(relogio); relogio = null; vivos.forEach((g) => g.dispose()); vivos = []; tela.textContent = ''; }
function vitrine(foco) {
  limpa(); $('voltar').hidden = true;
  const p = el('label', { class: 'pergunta' }, tela); el('span', {}, p, 'O que você quer ver? O modelo que mais combina vem primeiro.');
  const campo = el('input', { type: 'text', value: pedido, id: 'pedido' }, p), corpo = el('div', {}, tela); if (foco) campo.focus();
  const pinta = () => {
    clearInterval(relogio); vivos.forEach((g) => g.dispose()); vivos = []; corpo.textContent = '';
    const o = ordem(pedido), n = o[0].modelo, m = MS[n], capa = el('section', { class: 'capa entra' }, corpo), diz = el('div', { class: 'diz' }, capa);
    el('span', { class: 'selo' }, diz, `${o[0].por.length ? 'Combina com o seu pedido' : 'Um bom começo'} · ${m.prateleira}`); el('h2', {}, diz, m.titulo); el('p', {}, diz, (m.dados.frases[0] || m.oque));
    if (o[0].por.length) el('span', { class: 'por' }, diz, 'Pelo que você escreveu: ' + o[0].por.join(', ')); el('button', { class: 'abre', type: 'button' }, diz, 'Abrir relatório').onclick = () => ir(n);
    poe(el('div', { class: 'mini' }, capa), MINI[n](m.dados));
    const linha = (titulo, nomes) => { if (!nomes.length) return; const f = el('section', { class: 'fila' }, corpo); el('h2', {}, f, titulo); const cs = el('div', { class: 'cartoes' }, f); nomes.forEach((x, i) => cartao(cs, x, i)); };
    const sim = o.filter((x) => x.por.length).map((x) => x.modelo), nao = o.filter((x) => !x.por.length).map((x) => x.modelo); linha('Para o seu pedido', sim); linha(sim.length ? 'Também cabem nos seus dados' : 'Com os seus dados', nao); linha('Aparecem quando a base tiver o dado', NOMES.filter((x) => !MS[x].dados));
  };
  let espera; campo.oninput = () => { pedido = campo.value; clearTimeout(espera); espera = setTimeout(pinta, 250); };
  pinta();
}
function cartao(pai, n, i) {
  const m = MS[n], b = el('button', { class: 'modelo entra', type: 'button', style: `animation-delay:${i * 70}ms`, 'data-modelo': n }, pai);
  if (m.dados) {
    const g = poe(el('div', { class: 'mini' }, b), MINI[n](m.dados)); b.onclick = () => ir(n);
    b.onpointerenter = () => { if (calmo) return; g.clear(); g.setOption(base(MINI[n](m.dados))); };      // a prévia toca de novo
  } else b.disabled = true;
  const d = el('span', { class: 'diz' }, b); el('small', {}, d, `${m.prateleira} · para ${m.quem}`); el('b', {}, d, m.titulo); el('span', {}, d, m.dados ? m.oque : 'Falta ' + m.falta.join(' e ') + '.');
}

// ---------- os modelos por dentro ----------
const bloco = (pai, l, titulo, nota, h, classe = '') => { const b = el('section', { class: 'bloco entra ' + classe, style: `--l:${l};--h:${h}px;animation-delay:${pai.children.length * 70}ms` }, pai); if (titulo) el('h3', {}, b, titulo); if (nota) el('p', { class: 'nota' }, b, nota); return b; };
const grafico = (b, op, nome) => poe(el('div', { class: 'graf', role: 'img', 'aria-label': nome }, b), op);
function conta(alvo, k) {      // o número sobe até o texto que já veio pronto
  if (calmo || document.hidden || k.valor === null) return;
  let t0 = null, fim = false; const acaba = () => { fim = true; alvo.textContent = k.texto; }, passo = (t) => { if (fim) return; t0 ??= t; const q = Math.min(1, (t - t0) / 900); if (q >= 1) { acaba(); return; } alvo.textContent = fmt(k.formato === 'quantidade' ? Math.round(k.valor * (1 - (1 - q) ** 3)) : k.valor * (1 - (1 - q) ** 3), k.formato); requestAnimationFrame(passo); };
  requestAnimationFrame(passo); setTimeout(acaba, 1200);
}
function tabela(pai, cab, linhas) { const t = el('table', {}, pai), h = el('tr', {}, el('thead', {}, t)), c = el('tbody', {}, t); cab.forEach((x) => el('th', { scope: 'col' }, h, x)); linhas.forEach((l) => { const r = el('tr', {}, c); l.forEach((x) => el('td', {}, r, x)); }); }
/** Play, régua e o nome do momento. `pinta(k)` desenha o momento k. */
function tocador(b, nomes, pinta, inicio) {
  const f = el('div', { class: 'filme' }, b), play = el('button', { class: 'play', type: 'button' }, f, '▶ Play'), fim = nomes.length - 1;
  const q = el('input', { type: 'range', min: 0, max: fim, step: 1, 'aria-label': 'Momento' }, f), quando = el('span', { class: 'quando', 'aria-live': 'polite' }, f);
  const vai = (k) => { q.value = k; quando.textContent = nomes[k]; q.setAttribute('aria-valuetext', nomes[k]); pinta(k); };
  const para = () => { clearInterval(relogio); relogio = null; play.textContent = '▶ Play'; };
  play.onclick = () => { if (relogio) { para(); return; } let k = +q.value >= fim ? 0 : +q.value; vai(k); play.textContent = '❚❚ Pausar'; relogio = setInterval(() => { vai(++k); if (k >= fim) para(); }, 1100); };
  q.oninput = () => { para(); vai(+q.value); };
  return () => vai(inicio);
}
const D = {
  variacao(g, d, ns) {
    const ps = d.passos, fim = ps.length - 1, b = bloco(g, 12, d.titulo, 'Aperte o play para ver passo a passo. O eixo não começa no zero, para a mudança aparecer.', 400); let h;
    const comeca = tocador(b, ps.map((p) => p.rotulo), (k) => { frase.textContent = ps[k].frase; h.clear(); h.setOption(base(F.cascata(ps[k], d.formato))); }, fim), frase = el('p', { class: 'frase', 'aria-live': 'polite' }, b);
    h = grafico(b, F.cascata(ps[fim], d.formato), d.titulo); comeca();
    tabela(ns, ['Item', ...ps.map((p) => p.rotulo)], [...d.itens.map((i) => [i, ...ps.map((p) => fmt(p.partes.find((x) => x.item === i).valor, d.formato))]), ['Total', ...ps.map((p) => fmt(p.fim - p.inicio, d.formato))]]);
  },
  meta(g, d, ns) {
    grafico(bloco(g, 12, d.titulo, `A barra é ${d.nomes[0].toLowerCase()}; o traço é ${d.nomes[1].toLowerCase()}.`, 330), F.meta(d), d.titulo);
    grafico(bloco(g, d.acumulado ? 6 : 12, 'Desvio de cada mês', `${d.nomes[0]} menos ${d.nomes[1].toLowerCase()}.`, 280), F.desvio(d), 'Desvio de cada mês'); if (d.acumulado) grafico(bloco(g, 6, 'Desvio somado desde o começo', 'Acima da linha do zero, a soma passou; abaixo, falta.', 280), F.acumulado(d), 'Acumulado');
    tabela(ns, ['Mês', ...d.nomes, 'Desvio', 'Parte alcançada'], d.x.map((x, i) => [x, fmt(d.real[i], d.formato), fmt(d.meta[i], d.formato), fmt(d.desvio[i], d.formato), fmt(d.parte[i], 'percentual')]));
  },
  safra(g, d, ns) {
    const b = bloco(g, 12, d.titulo, 'Clique numa safra, ou num botão, para comparar com as outras.', 400), fs = el('div', { class: 'fichas' }, b); let base_ = null;
    const bs = d.x.map((x, i) => { const k = el('button', { type: 'button', class: 'play', 'aria-pressed': 'false' }, fs, x); k.onclick = () => escolhe(i); return k; }), h = grafico(b, F.safra(d), d.titulo);
    const escolhe = (i) => { base_ = base_ === i ? null : i; bs.forEach((k, j) => k.setAttribute('aria-pressed', String(j === base_))); h.setOption({ series: F.safra(d, base_).series }); }; h.on('click', (p) => escolhe(p.dataIndex));
    tabela(ns, ['Safra', d.nome], d.x.map((x, i) => [x, d.textos[i]]));
  },
  corrida(g, d, ns) {
    const c = d.composicao, b = bloco(g, 12, c.titulo, 'Aperte o play: a ordem segue o valor de cada mês.', 320), fim = c.x.length - 1; let h; const comeca = tocador(b, c.x, (k) => h.setOption({ series: F.corrida(c, k).series }), fim);
    h = grafico(b, F.corrida(c, fim), c.titulo); comeca(); grafico(bloco(g, 12, 'O caminho de cada um', 'Passe o mouse numa linha para destacá-la.', 300), F.linhas(c), 'Valor por item em cada mês');
    tabela(ns, [c.nome, ...c.x], c.itens.map((i, k) => [i, ...c.valores[k].map((v) => fmt(v, c.formato))]));
  },
  executivo(g, d, ns) {
    const n = Math.min(4, d.cartoes.length);
    for (const k of d.cartoes) {
      const b = bloco(g, 12 / n, k.titulo, null, 0, 'meio'), v = el('div', { class: 'num' }, b, k.texto); conta(v, k);
      if (k.delta) el('p', { class: 'nota' }, b, `${k.delta.valor > 0 ? '▲' : k.delta.valor < 0 ? '▼' : '■'} ${k.delta.texto} ${k.delta.frente}`);
      if (k.aviso) el('p', { class: 'aviso' }, b, '⚠ ' + k.aviso);
      if (k.historia.filter((x) => x !== null).length > 2) poe(el('div', { class: 'risco' }, b), F.linha({ x: k.historia.map(String), y: k.historia, formato: k.formato, nome: k.titulo }, true));
    }
    const t = d.tendencia, c = d.composicao, tem = c && c.variacao.some((x) => x !== null);
    grafico(bloco(g, 12, t.titulo, 'O eixo não começa no zero, para a mudança aparecer.', 320), F.linha(t), t.titulo);
    if (tem) grafico(bloco(g, 7, `O que mudou de ${c.x[c.x.length - 2]} para ${c.x[c.x.length - 1]}`, c.titulo, 280), F.variacao(c), 'O que mudou em cada item');
    if (c && c.somas[c.x.length - 1] !== null) grafico(bloco(g, tem ? 5 : 12, c.titulo, 'Último período.', 280), F.rosca(c), c.titulo);
    tabela(ns, ['Período', t.nome], t.x.map((x, i) => [x, fmt(t.y[i], t.formato)]));
    if (c) tabela(ns, [c.nome, ...c.x], c.itens.map((i, k) => [i, ...c.valores[k].map((v) => fmt(v, c.formato))]));
  },
  atraso(g, d, ns) {
    const c = d.composicao, b = bloco(g, 12, c.titulo, 'Aperte o play, ou arraste para escolher o mês.', 330), fim = c.x.length - 1; let h;
    const comeca = tocador(b, c.x, (k) => h.setOption({ series: F.quadro(c, k).series }), fim); h = grafico(b, F.quadro(c, fim), c.titulo); comeca();
    grafico(bloco(g, 7, 'Quanto cada faixa pesa no total', 'Cada mês soma cem por cento.', 300), F.rio(c), 'Parte de cada faixa por mês'); grafico(bloco(g, 5, 'Mapa das faixas', 'Quanto mais forte a cor, maior a parte do mês.', 300), F.calor(c), 'Mapa de calor das faixas por mês');
    tabela(ns, [c.nome, ...c.x], c.itens.map((i, k) => [i, ...c.valores[k].map((v) => fmt(v, c.formato))]));
  },
  fila(g, d, ns) {
    const r = d.grupos, b = bloco(g, 5, `Ordem por ${r.nome.toLowerCase()}`, 'Clique num grupo para destacá-lo nos gráficos.', 0), ol = el('ol', { class: 'ordem' }, b), gs = []; let atual = null;
    r.linhas.forEach((x, i) => {
      const k = el('button', { type: 'button', 'aria-pressed': 'false', style: `--cor:${C.series[i % C.series.length]}` }, el('li', {}, ol)); el('i', {}, k, String(i + 1)); el('b', {}, k, x.nome); el('span', {}, k, fmt(x.valor, r.formato));
      const t = el('span', { class: 'barra' }, k); el('span', { style: `width:${(x.valor / r.linhas[0].valor) * 100}%;animation-delay:${i * 90}ms` }, t); el('small', {}, k, `${fmt(x.parte, 'percentual')} do total · ${fmt(x.acumulado, 'percentual')} até aqui${x.quantidade === null ? '' : ` · ${fmt(x.quantidade, 'quantidade')} ${r.quantidade.toLowerCase()}`}`);
      k.onclick = () => escolhe(atual === x.nome ? null : x.nome);
    });
    const dir = el('div', { class: 'lado' }, g);
    gs.push(grafico(bloco(dir, 12, `Onde está: ${r.nome.toLowerCase()}`, 'O tamanho é o valor.', 250), F.mapa(r), r.nome)); if (r.quantidade) gs.push(grafico(bloco(dir, 12, `${r.quantidade} e ${r.nome.toLowerCase()}`, 'Bolha maior: valor médio maior.', 290), F.bolhas(r), 'Quantidade e valor por grupo'));
    const escolhe = (n) => { gs.forEach((h) => { if (atual) h.dispatchAction({ type: 'downplay', seriesIndex: 0, name: atual }); if (n) { h.dispatchAction({ type: 'highlight', seriesIndex: 0, name: n }); h.dispatchAction({ type: 'showTip', seriesIndex: 0, name: n }); } else h.dispatchAction({ type: 'hideTip' }); }); atual = n; [...ol.querySelectorAll('button')].forEach((k, i) => k.setAttribute('aria-pressed', String(r.linhas[i].nome === n))); };
    gs.forEach((h) => h.on('click', (p) => escolhe(atual === p.name ? null : p.name)));
    tabela(ns, [r.quem, r.nome, 'Parte', 'Acumulado', ...(r.quantidade ? [r.quantidade] : [])], r.linhas.map((x) => [x.nome, fmt(x.valor, r.formato), fmt(x.parte, 'percentual'), fmt(x.acumulado, 'percentual'), ...(r.quantidade ? [fmt(x.quantidade, 'quantidade')] : [])]));
  },
};
function abre(n) {
  limpa(); $('voltar').hidden = false; const m = MS[n], l = el('section', { class: 'leitura entra' }, tela); el('h2', { tabindex: '-1', id: 'nome' }, l, m.titulo); m.dados.frases.forEach((f) => el('p', f.startsWith('⚠') ? { class: 'aviso', role: 'note' } : {}, l, f));
  const g = el('div', { class: 'grade' }, tela), ns = el('details', { class: 'numeros' }, tela); el('summary', {}, ns, 'Ver os números em tabela'); D[n](g, m.dados, el('div', {}, ns)); scrollTo(0, 0); $('nome').focus({ preventScroll: true });
}
const pedida = () => { const n = location.hash.replace('#', '').split('&')[0]; return MS[n] && MS[n].dados ? n : null; };
const ir = (n) => { location.hash = n || 'galeria'; }, mostra = () => { const n = pedida(); if (n) abre(n); else vitrine(); };
function veste() { C = CORES[tema]; for (const k of ['fundo', 'cartao', 'texto', 'selecao']) document.documentElement.style.setProperty('--' + k, C[k]); document.documentElement.style.colorScheme = tema === 'escuro' ? 'dark' : 'light'; $('tema').textContent = tema === 'escuro' ? 'Claro' : 'Escuro'; }
$('tema').onclick = () => { tema = tema === 'escuro' ? 'claro' : 'escuro'; veste(); mostra(); }; $('voltar').onclick = () => ir(null);
addEventListener('hashchange', mostra); addEventListener('keydown', (e) => { if (e.key === 'Escape' && pedida()) ir(null); });
let espera; addEventListener('resize', () => { clearTimeout(espera); espera = setTimeout(() => vivos.forEach((g) => g.resize()), 120); });
veste(); mostra();
