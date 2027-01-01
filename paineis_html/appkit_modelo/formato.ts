// Gerado por paineis_html/painel_html.py appkit: não edite aqui, mude o modelo em paineis_html/appkit_modelo/.
// As mesmas regras de formato do painel HTML: número em pt-BR, percentual de 0 a 1, mês como "jul/26".
export type Linha = Record<string, unknown>;

export const MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];

/** Data no primeiro dia do mês vira mês/ano curto; o resto fica como veio. */
export function rot(x: unknown): string {
  const s = String(x ?? '');
  const m = /^(\d{4})-(\d{2})-01(?:$|T)/.exec(s);
  return m ? `${MESES[Number(m[2]) - 1]}/${m[1].slice(2)}` : s;
}

/** A API pode devolver número como texto (DECIMAL): converte, e vazio vira null. */
export function num(v: unknown): number | null {
  if (v === null || v === undefined || v === '') return null;
  const n = Number(v);
  return Number.isFinite(n) ? n : null;
}

const br = (x: number, c: number) => x.toLocaleString('pt-BR', { minimumFractionDigits: c, maximumFractionDigits: c });

export function fmt(v: unknown, formato = 'numero'): string {
  const n = num(v);
  if (formato === 'texto' || n === null) return v === null || v === undefined ? '—' : rot(v);
  if (formato === 'percentual') return br(n * 100, 1) + '%';
  if (formato === 'moeda') {
    const a = Math.abs(n);
    if (a >= 1e9) return 'R$ ' + br(n / 1e9, 2) + ' bi';
    if (a >= 1e6) return 'R$ ' + br(n / 1e6, 2) + ' mi';
    if (a >= 1e3) return 'R$ ' + br(n / 1e3, 1) + ' mil';
    return 'R$ ' + br(n, 2);
  }
  if (formato === 'quantidade') return br(n, 0);
  return Number.isInteger(n) ? br(n, 0) : br(n, 2);
}

/** Variação de percentual sai em pontos percentuais. */
export function fmtDelta(d: number, formato: string): string {
  return formato === 'percentual' ? br(d * 100, 1) + ' p.p.' : fmt(d, formato);
}

/** As linhas do período mais antigo para o mais novo, qualquer que seja o ORDER BY. Mesma conta do painel_html.py (no_tempo). */
export function noTempo(ls: Linha[]): Linha[] {
  const t = ls.length ? Object.keys(ls[0]).find((c) => ls.every((l) => /^(?:19|20)\d{2}(?:-\d{2}.*)?$/.test(String(l[c])))) : undefined;
  if (!t) return ls;
  return [...ls].sort((a, b) => (String(a[t]) < String(b[t]) ? -1 : String(a[t]) > String(b[t]) ? 1 : 0));
}

/**
 * Valor do KPI: ultimo (a linha do período mais novo; sem período, a última do SQL), soma (todas) ou unico (a única linha).
 * Valor nulo não vira zero nem some da soma: o valor sai null, e o aviso diz o que falta. Mesma conta do painel_html.py (aviso_kpi).
 */
export function valorKpi(ls: Linha[], coluna: string, agregacao = 'ultimo', comparacao?: string) {
  const nada = null as number | null;
  if (!ls.length) return { valor: nada, anterior: nada, aviso: '' };
  if (agregacao === 'soma') {
    const vs = ls.map((l) => num(l[coluna]));
    const nulos = vs.filter((v) => v === null).length;
    if (nulos) return { valor: nada, anterior: nada, aviso: `Falta o valor em ${nulos} de ${ls.length} linhas.` };
    return { valor: vs.reduce<number>((a, v) => a + (v ?? 0), 0) as number | null, anterior: nada, aviso: linhasAusentes(ls, coluna) };
  }
  if (agregacao === 'unico') {
    const v = num(ls[0][coluna]);
    return { valor: v, anterior: nada, aviso: v === null ? 'A consulta veio sem valor.' : '' };
  }
  const ord = noTempo(ls);
  const valor = num(ord[ord.length - 1][coluna]);
  if (valor === null) return { valor, anterior: nada, aviso: 'A última linha veio sem valor.' };
  const compara = comparacao === 'anterior' && ls.length > 1;
  const anterior = compara ? num(ord[ord.length - 2][coluna]) : null;
  return { valor, anterior, aviso: compara && anterior === null ? 'Sem comparação: a linha anterior veio sem valor.' : '' };
}

/** Na soma, cada item do corte precisa de uma linha em cada período; a que não veio é avisada, porque pode ser zero ou falta. */
function linhasAusentes(ls: Linha[], coluna: string): string {
  const txt = Object.keys(ls[0]).filter((q) => q !== coluna && ls.some((l) => typeof l[q] === 'string' && num(l[q]) === null));
  const tempo = txt.find((q) => ls.every((l) => /^\d{4}-\d{2}/.test(String(l[q]))));
  const cortes = txt.filter((q) => q !== tempo);
  if (!tempo || !cortes.length) return '';
  const item = (l: Linha) => cortes.map((q) => String(l[q])).join(' · ');
  const vieram = new Set(ls.map((l) => JSON.stringify([String(l[tempo]), item(l)])));
  const itens = [...new Set(ls.map(item))];
  const faltam = [...new Set(ls.map((l) => String(l[tempo])))].sort()
    .flatMap((t) => itens.filter((i) => !vieram.has(JSON.stringify([t, i]))).map((i) => `${i} em ${t.slice(0, 10)}`));
  if (!faltam.length) return '';
  const mais = faltam.length > 3 ? ` e mais ${faltam.length - 3}` : '';
  return `Falta a linha de ${faltam.slice(0, 3).join('; ')}${mais}. Se é zero, a consulta precisa trazer 0.`;
}

/**
 * Linhas longas (x, série, valor) viram uma linha por x com uma coluna por série. A ordem das séries é a de
 * primeira aparição no resultado inteiro: a cor segue a entidade, nunca a posição.
 */
export function pivotar(ls: Linha[], x: string, serie: string, y: string) {
  const series: string[] = [];
  const porX = new Map<string, Linha>();
  for (const l of ls) {
    const s = String(l[serie] ?? 'sem valor');
    if (!series.includes(s)) series.push(s);
    const k = rot(l[x]);
    const linha = porX.get(k) ?? { [x]: k };
    linha[s] = num(l[y]);
    porX.set(k, linha);
  }
  return { dados: [...porX.values()], series };
}

/** Sem série: uma coluna por medida, com o rótulo legível como nome (a legenda mostra o rótulo). */
export function colunas(ls: Linha[], x: string, ys: string[], rotulos: Record<string, string> = {}) {
  const nomes = ys.map((c) => rotulos[c] ?? c);
  const dados = ls.map((l) => {
    const linha: Linha = { [x]: rot(l[x]) };
    ys.forEach((c, i) => (linha[nomes[i]] = num(l[c])));
    return linha;
  });
  return { dados, series: nomes };
}

/**
 * As options do ECharts com as séries prontas. O AppKit 0.84 troca o valor ausente por zero (dia sem medição virava nota
 * zero, L159), muda o nome da série ("código" vira "CóDigo") e só empilha barra deitada. Aqui o ausente é null, o nome
 * é o do dado e o eixo começa em zero, salvo com eixo_zero: false na linha.
 */
export function opcoesVertical(dados: Linha[], x: string, series: string[], cores: string[],
  o: { linha: boolean; empilhada?: boolean; eixo_zero?: boolean; formato?: string }) {
  return {
    xAxis: { type: 'category', data: dados.map((d) => String(d[x] ?? '')), axisLabel: { hideOverlap: true } },
    yAxis: { type: 'value', scale: o.linha && o.eixo_zero === false, axisLabel: { formatter: (v: number) => fmt(v, o.formato) } },
    series: series.map((s, i) => ({
      name: s, type: o.linha ? 'line' : 'bar', data: dados.map((d) => num(d[s])), color: cores[i % cores.length],
      ...(o.linha ? { connectNulls: true, showSymbol: dados.length < 2 } : {}),
      ...(!o.linha && o.empilhada ? { stack: 'total' } : {}),
      tooltip: { valueFormatter: (v: unknown) => fmt(v, o.formato) },
    })),
  };
}

/** Barra deitada: do maior para o menor, como no HTML (ordenar: nao mantém a ordem do SQL); o ECharts desenha de baixo para cima. */
export function opcoesDeitada(ls: Linha[], categoria: string, y: string, rotulo: string, cor: string,
  o: { ordenar?: string; formato?: string }) {
  const ord = o.ordenar === 'nao' ? [...ls] : [...ls].sort((a, b) => (num(b[y]) ?? -Infinity) - (num(a[y]) ?? -Infinity));
  ord.reverse();
  return {
    grid: { left: 8, right: 24, top: 8, bottom: 8, containLabel: true },
    xAxis: { type: 'value', axisLabel: { hideOverlap: true, formatter: (v: number) => fmt(v, o.formato) } },
    yAxis: { type: 'category', data: ord.map((l) => rot(l[categoria])), axisLabel: { width: 260, overflow: 'truncate' } },
    series: [{ name: rotulo, type: 'bar', data: ord.map((l) => num(l[y])), color: cor,
      tooltip: { valueFormatter: (v: unknown) => fmt(v, o.formato) } }],
  };
}
