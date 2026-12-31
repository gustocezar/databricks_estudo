export type Coluna = { nome: string; rotulo: string; papel: string; origem?: unknown; descricao?: string; f: { t: string; casas?: number; pre?: string; suf?: string; mes?: boolean } };
export type Visual = {
  id: string; tipo: string; x: number; y: number; w: number; h: number; titulo?: string | null; subtitulo?: string | null;
  texto?: string[]; dataset?: string; total?: string; subtotais?: { linhas: number; coluna: boolean; dataset: string }[]; abertos?: number; sem_subtotal?: boolean; cortada?: string; sub_coluna?: string; colunas?: Coluna[]; pendente?: string;
  empilhada?: boolean; pct100?: boolean; rosca?: boolean; z?: number; estilo?: Record<string, unknown>;
};
export type LugarDoFiltro = { x: number; y: number; w: number; h: number; z?: number; estilo?: Record<string, unknown> };
export type Enfeite = LugarDoFiltro & { id: string; [estilo: string]: unknown; imagem?: string; texto?: string };
export type Pagina = { id: string; titulo: string; largura: number; altura: number; oculta: boolean; filtros: string[]; visuais: Visual[];
  lugares?: Record<string, LugarDoFiltro>; enfeites?: Enfeite[]; fundo?: string; imagem?: string };
export type Plano = {
  nome: string; cores: string[]; tema: { origem: string; fundo: string; cartao: string; texto: string; selecao: string };
  paginas: Pagina[]; escolhas: Record<string, { rotulo: string; periodo: boolean; padrao: string; de?: string; ate?: string }>;
  datasets: Record<string, { filtros: string[]; periodos: string[] }>;
};
export type Linha = Record<string, unknown>;
declare const Motor: {
  visual(alvo: HTMLElement, v: Visual, linhas: Linha[] | null, total: Linha[] | null, cores: string[], subs?: (Linha[] | null)[]): void;
  pagina(alvo: HTMLElement, p: Pagina): void;
  lugar(alvo: HTMLElement, g: LugarDoFiltro): void;
};
export default Motor;
