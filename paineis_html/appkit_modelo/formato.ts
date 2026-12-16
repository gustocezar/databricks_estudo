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

/** Valor do KPI: ultimo (a última linha, na ordem do SQL), soma (todas) ou unico (a única linha). */
export function valorKpi(ls: Linha[], coluna: string, agregacao = 'ultimo', comparacao?: string) {
  if (!ls.length) return { valor: null as number | null, anterior: null as number | null };
  if (agregacao === 'soma') return { valor: ls.reduce((a, l) => a + (num(l[coluna]) ?? 0), 0), anterior: null };
  if (agregacao === 'unico') return { valor: num(ls[0][coluna]), anterior: null };
  const valor = num(ls[ls.length - 1][coluna]);
  const anterior = comparacao === 'anterior' && ls.length > 1 ? num(ls[ls.length - 2][coluna]) : null;
  return { valor, anterior };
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
