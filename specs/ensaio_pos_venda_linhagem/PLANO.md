# Plano por módulos · ensaio_pos_venda_linhagem

> Gerado por `governanca/modulos.py planejar` em 2026-12-06 (P50), a partir de `MODULOS.md`. As tarefas são as do modelo do spec; cada uma segue a sua verificação e o seu gate (R2, R3).

| # | Módulo | Por que entra | Estado no assessment | Tarefas | Gates |
|---|---|---|---|---|---|
| 1 | Núcleo · acesso, bases, cenário e descoberta | obrigatório | aplicar | T0.0, T0.0b, T0.1, T0.2, T0.3, T1.1, T1.2, T1.2b, T1.3 | G0, G1, G3 |
| 2 | Modelo de dados, chaves e teste diário de unicidade | dependência de semantica | existente_parcial | T5.5, T7.5 | G6 |
| 3 | Ontologia, metric views e Wiki | dependência de genie | existente_parcial | T5.3, T5.4, T5.6 | — |
| 4 | Genie por público, com avaliação | escolhido | existente_parcial | T6.1, T6.2 | G7 |
| 5 | Sustentação e agendas | escolhido | existente_parcial | T8.1, T8.2, T8.3, T8.4, T7.4 | G5, G6, G9 |
| 6 | Antes × depois | obrigatório | aplicar | T9.1, T9.2 | — |

**Dependências atendidas sem refazer:**

- carga (para sustentacao): medalhao: existente_parcial
- governanca (para semantica): existente
- tabelas (para modelo_dados): medalhao: existente_parcial

**Fora do plano:** `layout` (nao_avaliado), `regras` (nao_avaliado), `medalhao` (existente_parcial), `qualidade` (nao_avaliado), `governanca` (existente), `paineis` (existente_parcial), `operacao` (aplicar). O antes × depois mostra essas dimensões como "fora do plano".

O G0 (bases e desenho) e o G3 (ficha) continuam no núcleo. A escolha dos módulos é do dono (G11) e fica registrada em DECISOES.md.
