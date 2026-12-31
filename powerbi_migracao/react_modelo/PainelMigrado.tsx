// O relatório do Power BI como página do AppKit. Cada consulta é um arquivo config/queries/<nome>.obo.sql e roda como a
// pessoa que abriu o app: o Unity Catalog aplica as permissões dela. Nenhum número está escrito neste código.
import { useCallback, useEffect, useMemo, useRef, useState, type CSSProperties, type ReactNode } from 'react';
import { sql } from '@databricks/appkit-ui/js';
import { useAnalyticsQuery } from '@databricks/appkit-ui/react';
import Motor, { type Linha, type LugarDoFiltro, type Pagina, type Visual, type Vista } from './motor';
import { PLANO } from './plano';
import './motor.css';

type Estado = Record<string, string>;
type Chave = Parameters<typeof useAnalyticsQuery>[0];

function useDados(nome: string, estado: Estado) {
  const d = PLANO.datasets[nome];
  const valores = JSON.stringify([
    ...(d?.filtros ?? []).map((p) => [p, estado[p]]),
    ...(d?.periodos ?? []).flatMap((p) => [[`${p}_de`, estado[`${p}_de`]], [`${p}_ate`, estado[`${p}_ate`]]]),
  ]);
  const params = useMemo(() => {
    const pares = JSON.parse(valores) as [string, string][];
    return pares.length ? Object.fromEntries(pares.map(([k, v]) => [k, /_(de|ate)$/.test(k) && /^\d{4}-/.test(v) ? sql.date(v) : sql.string(v)])) : null;
  }, [valores]);
  const { data, loading, error } = useAnalyticsQuery(nome as Chave, params as never);
  return { linhas: (data ?? null) as unknown as Linha[] | null, carregando: loading, erro: error as string | null };
}

type Subs = (Linha[] | null)[];
const NENHUM: Subs = [];

function Desenho({ v, linhas, total, subs = NENHUM }: { v: Visual; linhas: Linha[] | null; total: Linha[] | null; subs?: Subs }) {
  const alvo = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (alvo.current) Motor.visual(alvo.current, v, linhas, total, PLANO.cores, subs);
  }, [v, linhas, total, subs]);
  return <div ref={alvo} style={{ height: '100%' }} />;
}

function Aviso({ v, texto }: { v: Visual; texto: string }) {
  return <><h3>{v.titulo}</h3><p className="pm-sub">{texto}</p></>;
}

function ComDados({ v, estado }: { v: Visual; estado: Estado }) {
  const r = useDados(v.dataset!, estado);
  if (r.erro) return <Aviso v={v} texto={`Erro na consulta: ${r.erro}`} />;
  if (r.carregando || !r.linhas) return <Aviso v={v} texto="Consultando…" />;
  if (v.total) return <ComTotal v={v} linhas={r.linhas} estado={estado} />;
  return v.subtotais?.length ? <ComSubtotais v={v} linhas={r.linhas} total={null} estado={estado} feitos={NENHUM} /> : <Desenho v={v} linhas={r.linhas} total={null} />;
}

function ComTotal({ v, linhas, estado }: { v: Visual; linhas: Linha[]; estado: Estado }) {
  const t = useDados(v.total!, estado);
  return v.subtotais?.length ? <ComSubtotais v={v} linhas={linhas} total={t.linhas} estado={estado} feitos={NENHUM} /> : <Desenho v={v} linhas={linhas} total={t.linhas} />;
}

/** Uma consulta por nível da matriz, uma dentro da outra. Se alguma falha, a matriz sai sem subtotal. */
function ComSubtotais({ v, linhas, total, estado, feitos }: { v: Visual; linhas: Linha[]; total: Linha[] | null; estado: Estado; feitos: Subs }) {
  const r = useDados(v.subtotais![feitos.length].dataset, estado);
  const subs = useMemo(() => [...feitos, r.linhas], [feitos, r.linhas]);
  if (!r.linhas && !r.erro) return <Aviso v={v} texto="Consultando…" />;
  return subs.length === v.subtotais!.length ? <Desenho v={v} linhas={linhas} total={total} subs={subs} /> : <ComSubtotais v={v} linhas={linhas} total={total} estado={estado} feitos={subs} />;
}

function Filtro({ p, estado, mudar }: { p: string; estado: Estado; mudar: (k: string, v: string) => void }) {
  const e = PLANO.escolhas[p];
  return e.periodo ? (
    <>
      <label>{e.rotulo}, de<input type="date" value={estado[`${p}_de`].startsWith('1900') ? '' : estado[`${p}_de`]} onChange={(x) => mudar(`${p}_de`, x.target.value || '1900-01-01')} /></label>
      <label>até<input type="date" value={estado[`${p}_ate`].startsWith('2999') ? '' : estado[`${p}_ate`]} onChange={(x) => mudar(`${p}_ate`, x.target.value || '2999-12-31')} /></label>
    </>
  ) : <Lista p={p} estado={estado} mudar={mudar} />;
}

function Lista({ p, estado, mudar }: { p: string; estado: Estado; mudar: (k: string, v: string) => void }) {
  const { data } = useAnalyticsQuery(`opcoes_${p}` as Chave, null);
  const opcoes = ((data ?? []) as unknown as { valor: string }[]).map((l) => l.valor);
  if (!opcoes.includes(estado[p])) opcoes.unshift(estado[p]);
  return (
    <label>{PLANO.escolhas[p].rotulo}
      <select value={estado[p]} onChange={(x) => mudar(p, x.target.value)}>{opcoes.map((o) => <option key={o}>{o}</option>)}</select>
    </label>
  );
}

/** Fundo, formas e imagens do original. */
function Fundo({ pg, apertar }: { pg: Pagina; apertar: (id: string | null, dono?: string) => void }) {
  const alvo = useRef<HTMLDivElement>(null);
  useEffect(() => { if (alvo.current) { alvo.current.textContent = ''; Motor.pagina(alvo.current, pg, apertar); } }, [pg, apertar]);
  return <div ref={alvo} style={{ position: 'absolute', inset: 0 }} />;
}

/** O filtro fica onde estava no original. */
function Lugar({ g, children }: { g: LugarDoFiltro; children: ReactNode }) {
  const alvo = useRef<HTMLElement>(null);
  useEffect(() => { if (alvo.current) Motor.lugar(alvo.current, g); }, [g]);
  return <section ref={alvo} className="pm-v pm-lugar pm-filtros">{children}</section>;
}

/** Os botões que trocam o que a página mostra e que não têm lugar nela. */
function Botoes({ pg, vista, apertar, ligados }: { pg: Pagina; vista?: Vista; ligados: string; apertar: (id: string | null, dono?: string) => void }) {
  const alvo = useRef<HTMLDivElement>(null);
  useEffect(() => { if (alvo.current) Motor.botoes(alvo.current, pg, vista, apertar, ligados ? [ligados] : []); }, [pg, vista, apertar, ligados]);
  return <div ref={alvo} className="pm-botoes" />;
}

const INICIO: Estado = Object.fromEntries(Object.entries(PLANO.escolhas).flatMap(([k, e]) => (e.periodo ? [[`${k}_de`, e.de ?? '1900-01-01'], [`${k}_ate`, e.ate ?? '2999-12-31']] : [[k, e.padrao]])));
const chaves = (p: string) => (PLANO.escolhas[p].periodo ? [`${p}_de`, `${p}_ate`] : [p]);
const PAGINAS = Motor.juntar(PLANO.paginas);

export function PainelMigrado() {
  const [aba, setAba] = useState(0);
  const [estado, setEstado] = useState<Estado>(INICIO);
  const area = useRef<HTMLDivElement>(null);
  const [zoom, setZoom] = useState(1);
  const [vistas, setVistas] = useState<Record<string, Vista | undefined>>({});
  const toda = PAGINAS[aba], vista = vistas[toda.id], t = PLANO.tema;
  const pg = useMemo(() => Motor.vista(toda, vista), [toda, vista]);
  const apertar = useCallback((id: string | null, dono?: string) => {
    setVistas((s) => ({ ...s, [toda.id]: id === null ? undefined : Motor.apertar(toda, s[toda.id], id, dono) }));
    const novos = toda.botoes?.find((b) => b.id === id)?.filtros;
    if (novos) setEstado((s) => ({ ...s, ...novos }));
    if (id === null) setEstado((s) => ({ ...s, ...Object.fromEntries(toda.filtros.flatMap(chaves).map((k) => [k, INICIO[k]])) }));
  }, [toda]);
  useEffect(() => {
    const medir = () => area.current && setZoom(Math.max(0.6, Math.min(1.4, area.current.clientWidth / pg.largura)));
    medir();
    addEventListener('resize', medir);
    return () => removeEventListener('resize', medir);
  }, [pg.largura]);
  const cores = { '--pm-cartao': t.cartao, '--pm-texto': t.texto, '--pm-fundo': t.fundo, background: t.fundo, padding: 16 } as CSSProperties;
  return (
    <div className="pm" style={cores}>
      <h1 style={{ fontSize: 18, fontWeight: 600 }}>{PLANO.nome}</h1>
      <nav role="tablist" style={{ display: 'flex', flexWrap: 'wrap', gap: 2, margin: '8px 0 12px' }}>
        {PAGINAS.map((p, i) => (
          <button key={p.id} role="tab" aria-selected={i === aba} onClick={() => setAba(i)}
            style={{ padding: '8px 12px', borderBottom: `2px solid ${i === aba ? t.selecao : 'transparent'}`, fontWeight: i === aba ? 600 : 400 }}>{p.titulo}</button>
        ))}
      </nav>
      <Botoes ligados={toda.filtros.filter((p) => !pg.filtros.includes(p) && chaves(p).some((k) => estado[k] !== INICIO[k])).map((p) => `${PLANO.escolhas[p].rotulo} = ${chaves(p).map((k) => estado[k]).join(' a ')}`).join('; ')} pg={toda} vista={vista} apertar={apertar} />
      <div className="pm-filtros">{pg.filtros.filter((p) => !pg.lugares?.[p]).map((p) => <Filtro key={p} p={p} estado={estado} mudar={(k, v) => setEstado((s) => ({ ...s, [k]: v }))} />)}</div>
      <div ref={area} style={{ overflowX: 'auto' }}>
        <div className="pm-tela" style={{ width: pg.largura, height: pg.altura, zoom } as CSSProperties}>
          <Fundo pg={pg} apertar={apertar} />
          {pg.filtros.filter((p) => pg.lugares?.[p]).map((p) => (
            <Lugar key={p} g={pg.lugares![p]}><Filtro p={p} estado={estado} mudar={(k, v) => setEstado((s) => ({ ...s, [k]: v }))} /></Lugar>
          ))}
          {pg.visuais.map((v) => (
            <section key={v.id} className={`pm-v${v.tipo === 'texto' ? ' pm-t' : ''}`} style={{ left: v.x, top: v.y, width: v.w, height: v.h, zIndex: v.z }}>
              {v.dataset ? <ComDados v={v} estado={estado} /> : <Desenho v={v} linhas={null} total={null} />}
            </section>
          ))}
        </div>
      </div>
    </div>
  );
}
