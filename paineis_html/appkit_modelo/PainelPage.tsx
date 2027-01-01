// Gerado por paineis_html/painel_html.py appkit: não edite aqui, mude o modelo em paineis_html/appkit_modelo/.
// Cada consulta é um arquivo config/queries/<dataset>.obo.sql e roda como a pessoa que abriu o app (on-behalf-of-user):
// o Unity Catalog aplica as permissões dela. Nenhum número está escrito neste código: todos vêm das consultas.
import { useState, type ReactNode } from 'react';
import {
  BarChart,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  LineChart,
  Skeleton,
  useAnalyticsQuery,
} from '@databricks/appkit-ui/react';
import { Forma } from './Forma';
import { colunas, fmt, fmtDelta, noTempo, opcoesDeitada, opcoesVertical, pivotar, rot, valorKpi, type Linha } from './formato';
import { CORES, PAINEL, type Widget } from './spec';

type Resultado = { linhas: Linha[]; carregando: boolean; erro: string | null };

function useConsulta(dataset: string): Resultado {
  // A chave é o nome do arquivo em config/queries/ (sem .obo.sql); o tipo exato vem do `appkit generate-types`.
  const { data, loading, error } = useAnalyticsQuery(dataset as Parameters<typeof useAnalyticsQuery>[0], null);
  return { linhas: (data ?? []) as unknown as Linha[], carregando: loading, erro: error };
}

function Estado({ r }: { r: Resultado }) {
  if (r.carregando) return <Skeleton className="h-24 w-full" />;
  if (r.erro) return <div className="text-destructive bg-destructive/10 p-3 rounded-md text-sm">Erro: {r.erro}</div>;
  if (!r.linhas.length) return <div className="text-muted-foreground text-sm">Sem dado para o seu acesso.</div>;
  return null;
}

function Kpi({ w }: { w: Widget }) {
  const r = useConsulta(w.dataset!);
  const { valor, anterior, aviso } = valorKpi(r.linhas, w.coluna!, w.agregacao, w.comparacao);
  const estado = <Estado r={r} />;
  const d = valor !== null && anterior !== null ? valor - anterior : null;
  return (
    <Card className="h-full">
      <CardHeader className="pb-2">
        <CardTitle className="text-sm font-medium">{w.titulo}</CardTitle>
      </CardHeader>
      <CardContent>
        {r.carregando || r.erro || !r.linhas.length ? estado : (
          <>
            <div className="text-3xl font-semibold tabular-nums">{valor === null ? 'Incompleto' : fmt(valor, w.formato)}</div>
            {d !== null && (
              <div className="text-xs text-muted-foreground mt-1">
                {d > 0 ? '▲' : d < 0 ? '▼' : '■'} {fmtDelta(Math.abs(d), w.formato ?? 'numero')} {w.rotulo_comparacao ?? 'frente ao período anterior'}
              </div>
            )}
            {aviso && (<div className="text-xs font-semibold mt-1">⚠ {aviso}</div>)}
            <div className="text-[11px] text-muted-foreground mt-2">{w.ficha}</div>
          </>
        )}
      </CardContent>
    </Card>
  );
}

function TabelaDados({ linhas, cols, formato }: { linhas: Linha[]; cols: { coluna: string; rotulo?: string; formato?: string }[]; formato?: string }) {
  return (
    <div className="max-h-[340px] overflow-auto">
      <table className="w-full text-sm tabular-nums">
        <thead>
          <tr>{cols.map((c) => <th key={c.coluna} className="text-left font-semibold p-2 border-b">{c.rotulo ?? c.coluna}</th>)}</tr>
        </thead>
        <tbody>
          {linhas.map((l, i) => (
            <tr key={i}>{cols.map((c) => <td key={c.coluna} className="p-2 border-b">{fmt(l[c.coluna], c.formato ?? formato)}</td>)}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Grafico({ w }: { w: Widget }) {
  const r = useConsulta(w.dataset!);
  const [modo, setModo] = useState<'grafico' | 'tabela'>('grafico');
  const fmtValor = (v: string | number) => fmt(v, w.formato);
  let corpo: ReactNode;
  if (r.carregando || r.erro || !r.linhas.length) {
    corpo = <Estado r={r} />;
  } else if (w.tipo === 'tabela' || modo === 'tabela') {
    const cols = w.colunas ?? Object.keys(r.linhas[0]).map((coluna) => ({ coluna }));
    corpo = <TabelaDados linhas={r.linhas} cols={cols} formato={w.formato} />;
  } else if (w.motor) {
    corpo = <Forma w={w} linhas={r.linhas} />;
  } else if (w.tipo === 'barra_h') {
    const dados = r.linhas.map((l) => ({ [w.categoria!]: rot(l[w.categoria!]), [w.rotulo ?? w.y as string]: Number(l[w.y as string]) }));
    corpo = <BarChart data={dados} xKey={w.categoria} yKey={w.rotulo ?? (w.y as string)} orientation="horizontal"
      colors={CORES} valueFormatter={fmtValor} height={w.altura ?? 300} showLegend={false} ariaLabel={w.titulo}
      options={opcoesDeitada(r.linhas, w.categoria!, w.y as string, w.rotulo ?? (w.y as string), CORES[0], w)} />;
  } else {
    const ys = Array.isArray(w.y) ? w.y : [w.y as string];
    const ls = noTempo(r.linhas);
    const { dados, series } = w.serie ? pivotar(ls, w.x!, w.serie, ys[0]) : colunas(ls, w.x!, ys, w.rotulos);
    const linha = w.tipo === 'linha';
    const props = { data: dados, xKey: w.x, yKey: series, colors: CORES, valueFormatter: fmtValor,
      height: w.altura ?? 300, showLegend: series.length > 1, ariaLabel: w.titulo,
      options: opcoesVertical(dados, w.x!, series, CORES, { ...w, linha }) };
    // No AppKit 0.84, barra sem orientation com eixo de categoria vira horizontal (base.js): a vertical vai explícita.
    corpo = linha ? <LineChart {...props} /> : <BarChart {...props} orientation="vertical" />;
  }
  return (
    <Card className="h-full min-w-0">
      <CardHeader className="pb-2 flex flex-row items-start justify-between gap-2">
        <div>
          <CardTitle className="text-sm font-medium">{w.titulo}</CardTitle>
          {w.nota && <p className="text-xs text-muted-foreground mt-1">{w.nota}</p>}
        </div>
        {w.tipo !== 'tabela' && (
          <button className="text-xs border rounded px-2 py-0.5 shrink-0" onClick={() => setModo(modo === 'tabela' ? 'grafico' : 'tabela')}>
            {modo === 'tabela' ? 'ver gráfico' : 'ver tabela'}
          </button>
        )}
      </CardHeader>
      <CardContent>{corpo}</CardContent>
    </Card>
  );
}

function Bloco({ w }: { w: Widget }) {
  const span = { gridColumn: `span ${w.largura} / span ${w.largura}` };
  if (w.tipo === 'texto') return <div style={span} className="text-sm">{w.texto}</div>;
  return <div style={span} className="min-w-0">{w.tipo === 'kpi' ? <Kpi w={w} /> : <Grafico w={w} />}</div>;
}

export function PainelPage() {
  const [aba, setAba] = useState(0);
  return (
    <div className="space-y-4 w-full max-w-7xl mx-auto">
      <header>
        <h1 className="text-2xl font-semibold">{PAINEL.titulo}</h1>
        <p className="text-muted-foreground text-sm">{PAINEL.descricao}</p>
        <p className="text-sm mt-2 border-l-2 border-primary pl-3"><span className="text-muted-foreground">Pedido:</span> {PAINEL.pedido}</p>
        <p className="text-xs text-muted-foreground mt-2">Cada número é consultado agora, com o seu acesso no Unity Catalog.</p>
      </header>
      <nav className="flex gap-1 border-b">
        {PAINEL.paginas.map((p, i) => (
          <button key={p.nome} onClick={() => setAba(i)}
            className={`px-3 py-2 text-sm border-b-2 ${i === aba ? 'border-primary font-semibold' : 'border-transparent text-muted-foreground'}`}>
            {p.nome}
          </button>
        ))}
      </nav>
      <div className="grid grid-cols-12 gap-4">
        {PAINEL.paginas[aba].widgets.map((w, j) => <Bloco key={`${aba}-${j}`} w={w} />)}
      </div>
      <footer className="text-xs text-muted-foreground space-y-2 pt-4">
        <h2 className="font-semibold text-sm text-foreground">De onde vem cada número</h2>
        {PAINEL.datasets.map((d) => (
          <details key={d.nome} className="bg-muted/40 rounded p-2">
            <summary><b>{d.nome}</b> · {d.fonte} · config/queries/{d.nome}.obo.sql</summary>
            <pre className="whitespace-pre-wrap mt-1">{d.sql}</pre>
          </details>
        ))}
      </footer>
    </div>
  );
}
