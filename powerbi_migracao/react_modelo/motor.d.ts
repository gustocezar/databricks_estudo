export type Coluna = { clica?: string; nome: string; rotulo: string; papel: string; origem?: unknown; descricao?: string; f: { t: string; casas?: number; pre?: string; suf?: string; mes?: boolean } };
/** O item clicado: de que visual, que filtro e que valor. */
export type Clique = { de: string; k: string; v: string };
export type Toque = { agora: Clique | null; pode: (k: string, v: string) => boolean; ir: (c: Clique | null) => void };
export type Visual = {
  imune?: string[];
  id: string; o?: string; tipo: string; x: number; y: number; w: number; h: number; titulo?: string | null; subtitulo?: string | null;
  texto?: string[]; dataset?: string; total?: string; subtotais?: { linhas: number; coluna: boolean; dataset: string }[]; abertos?: number; sem_subtotal?: boolean; cortada?: string; sub_coluna?: string; colunas?: Coluna[]; pendente?: string;
  empilhada?: boolean; pct100?: boolean; rosca?: boolean; z?: number; estilo?: Record<string, unknown>;
};
export type LugarDoFiltro = { x: number; y: number; w: number; h: number; z?: number; o?: string; estilo?: Record<string, unknown> };
export type Enfeite = LugarDoFiltro & { id: string; [estilo: string]: unknown; imagem?: string; texto?: string };
export type Botao = { id: string; nome: string; vis: Record<string, boolean>; gru: Record<string, boolean>; filtros?: Record<string, string>; nao?: boolean };
/** O que os cliques já mudaram na página. */
export type Vista = { v: Record<string, boolean>; g: Record<string, boolean>; u: Record<string, string> };
type Apertar = (id: string | null, dono?: string) => void;
export type Pagina = { id: string; titulo: string; largura: number; altura: number; oculta: boolean; filtros: string[]; visuais: Visual[];
  mae?: string; marca?: string; visao?: string; barra?: string[]; botoes?: Botao[]; esconde?: { v: Record<string, unknown[]>; g: Record<string, boolean> };
  navegadores?: (LugarDoFiltro & { o: string; botoes: string[]; aberto?: string | null })[]; lugares?: Record<string, LugarDoFiltro>; enfeites?: Enfeite[]; fundo?: string; imagem?: string };
export type Plano = {
  nome: string; cores: string[]; tema: { origem: string; fundo: string; cartao: string; texto: string; selecao: string };
  escuro: { fundo: string; cartao: string; texto: string; sel: string; cores?: string[] }; paginas: Pagina[]; escolhas: Record<string, { rotulo: string; periodo: boolean; padrao: string; de?: string; ate?: string }>;
  datasets: Record<string, { filtros: string[]; periodos: string[] }>;
};
export type Linha = Record<string, unknown>;
export type Estilo = 'fiel' | 'claro' | 'escuro';
declare const Motor: {
  modo(m: { moderno?: boolean; escuro?: boolean }): void;
  moderno(p: Pagina, cartaoEscuro?: string | false): Pagina;
  legivel(cor: string, fundo: string): string;
  estilos(alvo: HTMLElement, atual: Estilo, mudar: (k: Estilo) => void): void;
  lembrado(): Estilo;
  visual(alvo: HTMLElement, v: Visual, linhas: Linha[] | null, total: Linha[] | null, cores: string[], subs?: (Linha[] | null)[], toque?: Toque | null): void;
  clique(p: Pagina, c?: Clique | null): Clique | null;
  cruza(v: Visual, c?: Clique | null): boolean;
  pagina(alvo: HTMLElement, p: Pagina, apertar?: Apertar): void;
  juntar(paginas: Pagina[]): Pagina[];
  vista(p: Pagina, est?: Vista): Pagina;
  apertar(p: Pagina, est: Vista | undefined, id: string, dono?: string): Vista;
  botoes(alvo: HTMLElement, p: Pagina, est: Vista | undefined, clicar: Apertar, ligados?: string[]): void;
  lugar(alvo: HTMLElement, g: LugarDoFiltro): void;
};
export default Motor;
