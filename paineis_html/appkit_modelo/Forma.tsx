// Gerado por paineis_html/painel_html.py appkit: não edite aqui, mude o modelo em paineis_html/appkit_modelo/.
// Cascata, mapa de calor, barra com meta, gráficos lado a lado e cartão com tendência: o mesmo desenho do painel HTML.
import { useEffect, useRef, type CSSProperties } from 'react';
import Motor, { type Visual } from './motor';
import { noTempo, rot, type Linha } from './formato';
import { CORES, type Widget } from './spec';
import './motor.css';

const COR = { '--pm-texto': 'var(--foreground)', '--pm-cartao': 'var(--card)' } as CSSProperties;

export function Forma({ w, linhas }: { w: Widget; linhas: Linha[] }) {
  const alvo = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const e = alvo.current;
    if (!e || !w.motor) return;
    const desenha = () => {
      const eixos = w.motor!.colunas.filter((c) => c.f.t === 'texto').map((c) => c.nome);
      const ls = noTempo(linhas).map((l) => ({ ...l, ...Object.fromEntries(eixos.map((c) => [c, rot(l[c])])) }));
      const v = { ...w.motor!, w: e.clientWidth + 28, h: (w.altura ?? (w.tipo === 'tendencia' ? 120 : 300)) + 24 };
      Motor.visual(e, v as unknown as Visual, ls as never, null, CORES);
    };
    desenha();
    const o = new ResizeObserver(desenha);
    o.observe(e);
    return () => o.disconnect();
  }, [w, linhas]);
  return <div ref={alvo} className="pm" style={COR} role="group" aria-label={w.titulo} />;
}
