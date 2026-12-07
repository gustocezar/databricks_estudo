# Assessment por módulo · ensaio_pos_venda_linhagem

> Gerado por `governanca/modulos.py avaliar` em 2026-12-06 (P50), sem rede: só as evidências da pasta e o progresso de TAREFAS.md. Não edite: rode de novo.

O que já existe a partir da base: 2 fato(s), 7 dimensão(ões), 4 metric view(s), 7 job(s) ou pipeline(s), 2 painel(éis) e 3 espaço(s) Genie.

| Módulo | Estado | Evidência | Recomendação |
|---|---|---|---|
| Núcleo · acesso, bases, cenário e descoberta (`nucleo`) | aplicar | falta: ORIGENS.md, descoberta.json, cenario.json | aplicar |
| Layout físico e tuning das origens (`layout`) | nao_avaliado | sem descoberta dos dados: rode `descobrir_base.py descobrir` (T1.2) | gravar a evidência e avaliar de novo |
| Regras de qualidade com vigência e triagem (`regras`) | nao_avaliado | sem descoberta dos dados: rode `descobrir_base.py descobrir` (T1.2); o existente não mostra regras versionadas (P41): pergunte ao dono | gravar a evidência e avaliar de novo |
| Medalhão, barreira e estrela (`medalhao`) | existente_parcial | já existem 2 fato(s) e 7 dimensão(ões) a partir da base; assessment: 4 de 7 checagens; história das mudanças (SCD2) [hipótese] (P06) | aplicar sobre o que existe, só o que falta |
| Qualidade medida (DQX) (`qualidade`) | nao_avaliado | sem descoberta dos dados: rode `descobrir_base.py descobrir` (T1.2) | gravar a evidência e avaliar de novo |
| Descrição, tags e dado pessoal (`governanca`) | existente | assessment do existente: 40 de 40 checagens | reaproveitar o que existe |
| Modelo de dados, chaves e teste diário de unicidade (`modelo_dados`) | existente_parcial | assessment do existente: 22 de 23 checagens; FKs declaradas para as dimensões (P08) | aplicar sobre o que existe, só o que falta |
| Ontologia, metric views e Wiki (`semantica`) | existente_parcial | 4 metric view(s) já existem a partir da base | aplicar sobre o que existe, só o que falta |
| Genie por público, com avaliação (`genie`) | existente_parcial | 3 espaço(s) Genie já usam a base; avalie com gabarito (P24) | aplicar sobre o que existe, só o que falta |
| Painéis por público (`paineis`) | existente_parcial | 2 painel(éis) já leem a base; valide nos 3 portões (P46) | aplicar sobre o que existe, só o que falta |
| Resiliência, tags de custo e conformidade (`operacao`) | aplicar | resiliência, tags de custo e conformidade valem para todo produto que entra em produção | aplicar |
| Sustentação e agendas (`sustentacao`) | existente_parcial | 7 job(s) ou pipeline(s) já escrevem a partir da base; sem SLA medido pelo framework (P40) | aplicar sobre o que existe, só o que falta |
| Antes × depois (`antes_depois`) | aplicar | fecha qualquer plano (E9) | aplicar |

**Recomendados:** nucleo, medalhao, modelo_dados, semantica, genie, paineis, operacao, sustentacao, antes_depois. Para planejar só eles:

    python3 governanca/modulos.py planejar --pasta specs/ensaio_pos_venda_linhagem --recomendados

Ou escolha os módulos (`--modulos regras,qualidade`) ou todos (`--todos`). O núcleo e o antes × depois entram sempre, e as dependências entram sozinhas, a não ser que já estejam feitas ou atendidas pelo que existe.
