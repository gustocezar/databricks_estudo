export type Coluna = { nome: string; rotulo: string; papel: string; f: { t: string; casas?: number; pre?: string; suf?: string; mes?: boolean }; origem?: unknown; descricao?: string };
export type Visual = {
  id: string; tipo: string; x: number; y: number; w: number; h: number; titulo?: string | null; subtitulo?: string | null;
  texto?: string[]; dataset?: string; total?: string; sub_coluna?: string; colunas?: Coluna[]; pendente?: string;
  empilhada?: boolean; pct100?: boolean; rosca?: boolean;
  z?: number; origem?: string; parametro?: string; estilo?: { caixa?: { fundo?: string; [k: string]: unknown }; [k: string]: unknown };
};
export type Pagina = { id: string; titulo: string; largura: number; altura: number; oculta: boolean; filtros: string[]; visuais: Visual[]; origem?: string; enfeites?: Visual[]; estilo?: { fundo?: string; imagem?: string } };
export type Plano = {
  nome: string; cores: string[]; recursos: Record<string, string>; tema: { origem: string; fundo: string; cartao: string; texto: string; selecao: string };
  paginas: Pagina[]; escolhas: Record<string, { rotulo: string; periodo: boolean; padrao: string; de?: string; ate?: string }>;
  datasets: Record<string, { filtros: string[]; periodos: string[] }>;
};
export type Linha = Record<string, unknown>;
declare const Motor: {
  visual(alvo: HTMLElement, v: Visual, linhas: Linha[] | null, total: Linha[] | null, cores: string[]): void;
  enfeite(alvo: HTMLElement, v: Visual, recursos: Record<string, string>, ir?: (pagina: string) => void): void;
  filtro(alvo: HTMLElement, v: Visual, escolha: { rotulo: string }, opcoes: string[] | null, valor: string, mudar: (valor: string) => void): void;
};
export default Motor;
