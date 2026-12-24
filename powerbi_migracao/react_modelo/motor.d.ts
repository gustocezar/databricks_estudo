export type Coluna = { nome: string; rotulo: string; papel: string; f: { t: string; casas?: number; pre?: string; suf?: string; mes?: boolean } };
export type Visual = {
  id: string; tipo: string; x: number; y: number; w: number; h: number; titulo?: string | null; subtitulo?: string | null;
  texto?: string[]; dataset?: string; total?: string; sub_coluna?: string; colunas?: Coluna[]; pendente?: string;
  empilhada?: boolean; pct100?: boolean; rosca?: boolean;
};
export type Pagina = { id: string; titulo: string; largura: number; altura: number; oculta: boolean; filtros: string[]; visuais: Visual[] };
export type Plano = {
  nome: string; cores: string[]; tema: { origem: string; fundo: string; cartao: string; texto: string; selecao: string };
  paginas: Pagina[]; escolhas: Record<string, { rotulo: string; periodo: boolean; padrao: string; de?: string; ate?: string }>;
  datasets: Record<string, { filtros: string[]; periodos: string[] }>;
};
export type Linha = Record<string, unknown>;
declare const Motor: {
  visual(alvo: HTMLElement, v: Visual, linhas: Linha[] | null, total: Linha[] | null, cores: string[]): void;
};
export default Motor;
