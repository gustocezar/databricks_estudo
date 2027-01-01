# Manual e playbook do cliente · pos_venda

> **Para quem:** a área dona do dado, o financeiro do pós-venda de seguro de vida. Vale para analistas, gestores e
> diretoria. No [contrato de dados](../contratos/README.md), o dono é a equipe `financeiro_pos_venda`.
>
> **Última atualização:** 27/12/2026.
>
> **Dados:** 100% sintéticos. Nenhum cliente é real.
>
> A Parte 1 explica como usar os produtos de dados. A Parte 2 diz como o negócio e o time de dados trabalham juntos.
> Este documento é a P48 do [framework](04_FRAMEWORK.md). O time técnico tem o
> [manual de sustentação](07_SUSTENTACAO.md), e a diretoria tem as apresentações listadas na
> [seção 13](#13--onde-aprender-mais).

## Em uma página

| Pergunta | Resposta curta |
|---|---|
| O que eu recebo? | 2 espaços Genie, 2 painéis financeiros, 1 painel de qualidade, um projeto Power BI (em avaliação), o glossário no catálogo e o contrato de dados ([seção 1](#1--os-produtos-de-dados)) |
| Que perguntas os dados respondem? | carteira em aberto, recuperação, safras e qualidade dos dados ([seção 2](#2--os-quatro-fatos-e-o-que-cada-um-responde)) |
| Quando o dado do dia chega? | a carga começa às 05:00, e a meta é terminar até as 06:15 (horário de Brasília). Antes disso, você vê o dia anterior ([seção 5](#5--quando-o-dado-chega)) |
| Posso somar o saldo de vários dias? | **não**. O saldo é a foto de um dia; para um período, use o saldo do último dia ou a média diária ([seção 3](#3--como-ler-os-números)) |
| Como sei que o número é confiável? | barreira de qualidade todo dia, nota de qualidade diária, o mesmo KPI conferido todo dia em todos os lugares (38 de 38 iguais em 07/12), Genie conferida (29 de 30 perguntas certas na última rodada, em 06/12), Power BI igual ao painel em 23 de 23 números e um contrato que diz o que a gold promete ([seção 4](#4--por-que-confiar-e-até-onde)) |
| Qual é o meu papel? | dizer o que é dado certo, triar as falhas toda semana e aprovar cada mudança de regra ([Parte 2](#parte-2--playbook-como-trabalhamos-juntos)) |
| Algo parece errado. E agora? | mande ao squad pós-venda o que viu, onde e a data da foto ([seção 11](#11--como-reportar-um-problema)) |

---

## Parte 1 · Manual de uso

### 1 · Os produtos de dados

| Produto | Para quem | Onde achar | O que faz |
|---|---|---|---|
| Genie **Pós-venda · Analista financeiro (cobrança e recuperação)** | analistas | Genie, no workspace | responde em português sobre saldo e aging, pendências por produto, canal, forma de pagamento e motivo, valor recuperado, taxa por safra e eventos barrados pela qualidade |
| Genie **Pós-venda · Diretor financeiro (visão executiva)** | diretoria | Genie, no workspace | evolução do saldo, risco acima de 60 dias e em cobrança externa, recuperação por mês e safra, e se a qualidade afetou os números |
| Painel **pos_venda · KPIs financeiros · Diretoria** | diretoria | Painéis (Dashboards) | visão executiva e uma página por fato, com o botão **Ask Genie** ligado ao espaço do diretor |
| Painel **pos_venda · KPIs financeiros · Analista** | analistas | Painéis (Dashboards) | uma página por fato e filtros de produto, canal e forma de pagamento, com o botão **Ask Genie** ligado ao espaço do analista |
| Painel **pos_venda · Qualidade de dados** | dono das regras e analistas | Painéis (Dashboards) | quanto do que chega da origem é barrado ou entra com aviso, por regra e por semana |
| Power BI **pos_venda_diretoria** | quem usa Power BI | projeto em [paineis_financeiros/powerbi/](../paineis_financeiros/powerbi/README.md) | as mesmas páginas e os mesmos números do painel. **Em avaliação:** ainda não foi aberto no Power BI Desktop, que precisa de Windows |
| **Estúdio de painéis** | quem quer um painel que ainda não existe | no computador de quem usa, com a ajuda do time de dados ([manual](../paineis_html/MANUAL.md)) | você escreve o que quer ver e recebe o painel, com dados fictícios ou com a Genie. **Primeira versão:** ainda não foi usado pela área |
| **Migração de relatório do Power BI** | quem já tem um relatório no Power BI sobre estes dados | envie o link ou o arquivo ao time de dados ([como funciona](../powerbi_migracao/README.md)) | o mesmo relatório refeito no Databricks ou num arquivo, com a lista do que mudou e do que não deu para converter. **Em teste:** ainda não rodou com um relatório real |
| Glossário: 18 Pages de conceitos e a Wiki de cada tabela | todos | Discover → Domínios → Pós-venda | o que cada termo quer dizer, a regra, onde está nos dados, o que pode, o que não pode e como validar |
| Contrato de dados da gold | quem consome a gold ou audita | [contratos/](../contratos/README.md) | as tabelas, colunas, chaves, dados pessoais, o dono, o horário de entrega e as regras que provam cada promessa |

Os painéis e os espaços Genie leem as mesmas definições, as metric views de `pos_venda.ontologia`. Por isso o mesmo
número aparece igual nos quatro lugares. Se aparecer diferente, é um problema: reporte ([seção 11](#11--como-reportar-um-problema)).

### 2 · Os quatro fatos e o que cada um responde

| Fato | Pergunta que responde | Exemplo de pergunta à Genie |
|---|---|---|
| **Carteira em aberto** | quanto está em atraso hoje, com que risco (acima de 60 dias) e como fechou cada mês | "Qual o saldo em aberto hoje por faixa de atraso?" |
| **Recuperação** | quanto foi pago (baixas) por mês, forma de pagamento e faixa de atraso, e o acumulado no ano | "Quanto recuperamos em dezembro por forma de pagamento e qual o ticket médio?" |
| **Safras** | que parte de cada safra de entrada (o mês em que a pendência nasceu) já foi paga | "Qual a taxa de recuperação das safras de setembro a novembro?" |
| **Qualidade dos dados** | quanto do que chega da origem entra nos números, e quanto é barrado ou entra com aviso | "A qualidade dos dados afetou os números de dezembro?" |

Fonte: [painéis financeiros](../paineis_financeiros/README.md) e as perguntas de exemplo de `governanca/genie.py`.

### 3 · Como ler os números

Estas regras valem para os painéis, a Genie e o Power BI. Cada uma tem uma Page no glossário.

1. **O saldo é a foto de um dia.** A carteira guarda uma linha por pendência por dia, enquanto ela está aberta. A mesma
   dívida aparece em vários dias. Por isso:
   - somar o saldo de pendências e categorias **no mesmo dia** está certo;
   - somar o saldo de **dias diferentes** está errado, porque conta a mesma dívida várias vezes;
   - para um período, use o **saldo de fechamento** (o último dia), o **saldo no início do período** ou o **saldo
     médio diário**.
2. **Valor total pendente** = parcela + multa + juros, no dia da foto.
   - A multa é de 2% da parcela.
   - Os juros são de 1% ao mês, pro rata dia.
   - Exemplo: uma parcela de R$ 100,00 com 15 dias de atraso vale R$ 102,50 (multa de R$ 2,00 e juros de R$ 0,50).
   - A conta oficial é a função `pos_venda.regras.valor_total_pendente`, testada por cenários escritos em português
     ([regras/](../regras/README.md)).
3. **Faixas de atraso:** são 7, de "vence hoje" a "acima de 120 dias". Ordene pela ordem da faixa, não pelo nome.
4. **Recuperação vem das baixas, não da foto.** A foto só tem o que está em aberto. O valor recuperado é a soma do que
   foi pago no período.
5. **Taxa por safra:** compare safras com a mesma idade. A safra recente tem taxa menor só porque teve menos tempo
   para pagar.
6. **"Não identificado" e `NAO_CADASTRADA`:**
   - uma pendência com produto fora do cadastro entra no membro "não identificado" e não some do total (lição L87);
   - a forma de pagamento `NAO_CADASTRADA` é um vazamento de qualidade, mantido de propósito para demonstração.

### 4 · Por que confiar, e até onde

**O que protege o número:**
- **Barreira diária.** 17 regras: 11 barram o evento e 6 deixam entrar com aviso (o ponto de venda sem código e a baixa informada no prazo foram aprovados em 08/12)
  ([catálogo de regras](../regras/catalogo/README.md)). O evento barrado fica em quarentena e não entra nos números.
- **Avaliação contínua.** O DQX Studio avalia 12 tabelas todo dia às 06:30.
- **Nota de qualidade diária.** Cada domínio tem uma nota de 0 a 100 por dia, com severidade de P0 a P3; uma falha
  em regra crítica veta a nota do dia (P51), e a primeira regra crítica (P0), aprovada pelo dono em 09/12, é a `baixa_sem_data_ou_valor_pago`: um dia com baixa sem data ou sem valor pago não sai certificado. Todos os domínios aparecem juntos em `pos_venda.qualidade_central`.
- **Completude por coluna.** Desde 07/12, a taxa de preenchimento de cada coluna crítica é medida por tabela e por
  dia (`qualidade_central.v_completude`). A primeira medição mostrou lacunas em celular e e-mail de clientes e em
  algumas pendências sem número de apólice ou sem valor; as causas ainda estão em análise.
- **O mesmo KPI em todo lugar.** Cada KPI tem uma ficha com definição, dono e versão
  ([fichas](../governanca/kpis/FICHAS.md)) e é conferido todo dia às 06:45 na Genie, nos painéis e no Power BI. Em
  07/12, 38 de 38 conferências deram o mesmo número (P52).
- **Genie conferida.** Acertou 30 de 30 perguntas de avaliação em 04/12 e 29 de 30 na última rodada, em 06/12, comparando o resultado inteiro, não só o
  total.
- **Power BI igual ao painel.** 23 de 23 números iguais na foto de 09/01/2027 (paridade de 01/12).
- **A conta fecha.** A pergunta "quantos clientes ativos, em quais produtos, quantas parcelas pagas e quantos
  inadimplentes" é respondida da gold e conferida em 12 pontos: 12 de 12 em 07/12
  ([resposta](../governanca/caso_integrado/RESPOSTA.md)).
- **Contrato da gold.** Promete 20 tabelas, 312 colunas e 114 regras, com o horário de entrega
  ([contratos/](../contratos/README.md)).
- **Glossário completo.** Toda tabela, visão e coluna do catálogo tem descrição (3.927 colunas na auditoria de
  07/12), e todo ativo tem Wiki (184 de 184 em 07/12).

**Os limites:**
- **Os dados são sintéticos.** As proporções mostram o que a camada semântica responde, não um resultado de negócio.
- **A plataforma é o Databricks Free Edition**, com uma cota diária de computação. Quando a cota acaba, a carga
  agendada não roda naquele dia. Foi o que aconteceu em 03/12. O dia é refeito depois, por reprocessamento.
- **A Genie pode errar.** Confira com o painel o número que vai para uma decisão. Na Genie, você pode ver o SQL que
  ela usou.
- **Nem tudo foi testado.** O que já foi provado e o que falta testar, com o motivo, está no
  [quadro testado × falta testar](09_TESTADO_E_PENDENTE.md).

### 5 · Quando o dado chega

Horário de Brasília:

```
05:00  a carga diária começa
06:15  meta: carga terminada (SLA do contrato)
06:20  alerta para o time de dados, se a carga atrasou ou demorou mais que o normal
06:30  o DQX Studio avalia a qualidade da foto do dia
06:45  a sonda confere as views, as chaves, o contrato da gold, o mesmo KPI em todo lugar e as mudanças de layout
```

- **A conferência diária do contrato** roda na sonda das 06:45: se a gold quebrar uma promessa, o time de dados sabe
  no mesmo dia.
- **Antes das 06:15**, os painéis e a Genie mostram o dia anterior.
- **De 25 a 29/11**, a carga terminou no prazo nas 5 execuções agendadas ([sustentação](07_SUSTENTACAO.md)).
- **Os números de hoje não mudaram?** Talvez a carga tenha atrasado ou não tenha rodado.
  - Se a carga atrasou, o alerta das 06:20 avisa o time de dados.
  - Num dia sem cota, nem o alerta roda (foi o caso de 03/12). Quem percebe é a conferência diária do time de dados, e
    o dia é refeito depois, por reprocessamento.
  - Você não precisa pedir, mas pode perguntar ([seção 11](#11--como-reportar-um-problema)).

### 6 · Dado pessoal e acesso

- **A Genie e os painéis não mostram dado pessoal** de clientes nem de corretores: nome, CPF, RG, e-mail, telefone ou
  endereço. A camada semântica liga as entidades por uma chave substituta, nunca pelo identificador do cliente.
- **As colunas com dado pessoal são marcadas** pela tag `dado_pessoal` no Unity Catalog. Não há máscara, por decisão:
  a validação de qualidade precisa dos valores reais. Por isso, hoje, o acesso fica com poucas pessoas.
- **Para abrir a Genie a mais gente**, o dono escolheu em 05/12 permissões, sem máscara (item C01 do
  [backlog](../noturno/BACKLOG.md)): quem entra no grupo `genie_pos_venda_leitores` lê só as fontes dos espaços,
  que não têm dado pessoal, e nada nas tabelas com CPF, nome ou contato.

---

## Parte 2 · Playbook: como trabalhamos juntos

### 7 · Papéis

| Papel | Quem | Faz |
|---|---|---|
| Dono do dado | financeiro do pós-venda (`financeiro_pos_venda`) | responde pelo significado do dado e aprova cada mudança de regra |
| Dono de cada regra | indicado pelo dono do dado | tria as falhas da regra toda semana e propõe versões novas |
| Analistas | time de negócio | usam o painel e a Genie do analista e reportam o que parece errado |
| Diretoria | diretoria financeira | usa o painel e a Genie do diretor e decide o que depende dela ([seção 12](#12--o-que-está-em-aberto-com-você)) |
| Squad pós-venda | time de dados | carga, qualidade, semântica, Genie, painéis e reprocessamento |
| Plataforma | engenharia de dados | warehouse, cota, computação e custos do workspace |
| Origem | sistema de cobrança | corrige na fonte o dado que a triagem classificou como ruim |

No Free Edition, todos os papéis do lado de dados são a mesma pessoa. A tabela diz quem seria em produção (RACI
completo na [seção 8 do manual de sustentação](07_SUSTENTACAO.md#8--escalonamento-raci)).

### 8 · Ritos

| Quando | Quem | O quê | Onde |
|---|---|---|---|
| Todo dia, se quiser | analistas | olhar se a foto do dia chegou e o painel de qualidade | painel de qualidade |
| Toda semana, 30 min | dono de cada regra e time de dados | classificar cada semana em que uma regra passou do limite | `pos_venda.regras.v_triagem_pendente` |
| Todo mês | dono das regras | ver o falso positivo de cada regra, as semanas pendentes e os avisos sem limite | `pos_venda.regras.v_retroalimentacao` |
| Todo trimestre | área de negócio | responder de novo o [questionário](../regras/questionario/QUESTIONARIO_NEGOCIO.md) nos assuntos que mudaram | versões novas no catálogo |

A primeira fila foi triada em 30/11/2026: as 69 semanas × regra viraram 47 registros, com falso positivo 0
([catálogo de regras](../regras/catalogo/README.md)).

### 9 · Como classificar uma falha

A triagem aceita só estas quatro classificações:

| Classificação | Quer dizer | O que acontece |
|---|---|---|
| `dado_ruim` | a regra está certa e o dado está errado | a origem corrige (plano de ação) |
| `regra_errada` | o dado está certo e a regra acusou sem razão | pergunta nova no questionário e versão nova da regra |
| `fora_da_vigencia` | a versão aplicada não era a do período do dado | o time corrige a vigência no catálogo |
| `esperado` | falha conhecida e aceita, por um período | nada, no período registrado |

### 10 · Como pedir uma mudança

| Você quer | Caminho | Quem aprova |
|---|---|---|
| Mudar o que é dado certo (uma regra) | responda o bloco do questionário com um exemplo de dado certo e um de dado errado. O time transforma a resposta numa regra com `status: proposta` | o dono do dado |
| Uma regra que mudou numa data | a regra ganha uma **versão nova, com vigência**. O dado antigo continua julgado pela versão antiga, que nunca é apagada (P41) | o dono do dado |
| Uma métrica ou uma pergunta nova | descreva a pergunta e um exemplo de resposta. Ela vira métrica da ontologia e pergunta de avaliação da Genie | o dono do dado |
| Um painel ou uma página nova | descreva o público e as perguntas. O painel só fica pronto depois dos três portões da P46: estrutura, publicação, dado e consulta | o dono do dado |
| Abrir o acesso a mais pessoas | primeiro a decisão sobre máscara ou permissões ([seção 6](#6--dado-pessoal-e-acesso)) | o dono do dado |

### 11 · Como reportar um problema

Mande ao squad pós-venda:

1. **o produto:** qual Genie, painel e página, ou relatório do Power BI;
2. **a pergunta ou o filtro** que você usou;
3. **a data da foto** que aparece no número;
4. **o número que viu** e o que esperava, com a fonte do esperado;
5. **uma captura de tela**, se puder, **sem dado pessoal**.

**O que o time faz:**
- confere o número na metric view e no painel;
- classifica a falha;
- se for falha de dado, corrige e reprocessa o dia;
- registra o que mudou no [CHANGELOG](CHANGELOG.md).

O prazo de resposta ainda não foi combinado. Ele entra neste manual quando o dono do dado decidir.

### 12 · O que está em aberto com você

As sete perguntas do questionário foram respondidas por um **especialista financeiro simulado**, e o dono do projeto
aprovou em 09/12. **Ninguém do financeiro confirmou ainda.** Leia cada resposta e confirme, ou corrija:

| # | Assunto | Resposta em vigor |
|---|---|---|
| 1 | periodicidades `QUINZENAL` e `BIMESTRAL` | erro da origem, até o cadastro de produtos confirmar um lançamento; só avisam |
| 2 | estorno | é aceito e reabre a pendência, desde 11/01/2027 |
| 3 | status com outra grafia e status novos | a grafia é corrigida e `CANCELADO` é aceito, desde 11/01/2027; `PAGO` continua barrado |
| 4 | parcela zero ou negativa | erro de lançamento; fica barrada |
| 5 | multa de 2% no dia do vencimento | só começa com 1 dia de atraso, desde 11/01/2027 |
| 6 | e-mail ausente | até 10% é aceitável, e a meta é 5% |
| 7 | quem tria as falhas | um analista de qualidade do time de cobrança, às segundas, 30 minutos; **falta o nome** |

As datas são as do dado: o que veio antes continua julgado pela regra antiga. O porquê de cada resposta está no
[questionário do negócio](../regras/questionario/QUESTIONARIO_NEGOCIO.md).

Também falta dizer **quem entra no grupo que lê a Genie** ([seção 6](#6--dado-pessoal-e-acesso)) e o **prazo de resposta**
a um problema reportado ([seção 11](#11--como-reportar-um-problema)).

### 13 · Onde aprender mais

**Documentos:**

| Quero | Leia |
|---|---|
| O significado de um termo | Pages do domínio Pós-venda no Discover |
| O que a gold promete | [contrato de dados](../contratos/README.md) |
| As regras de qualidade, a vigência e a triagem | [catálogo de regras](../regras/catalogo/README.md) e [questionário](../regras/questionario/QUESTIONARIO_NEGOCIO.md) |
| As regras de cálculo (multa, juros, faixa) | [regras de negócio](../regras/README.md) |
| Os painéis e o Power BI | [painéis financeiros](../paineis_financeiros/README.md) |
| O modelo de dados | [modelo de dados](modelo_dados/README.md) |
| Como o dia a dia é sustentado | [manual de sustentação](07_SUSTENTACAO.md) |
| O que já foi testado e o que falta | [quadro testado × falta testar](09_TESTADO_E_PENDENTE.md) |
| A definição, o dono e a versão de cada KPI | [fichas dos KPIs](../governanca/kpis/FICHAS.md) |
| A pergunta da diretoria respondida e conferida | [caso integrado](../governanca/caso_integrado/RESPOSTA.md) |
| Governança e consumo num lugar só, com o nível de cada pilar | [guia 10](10_GOVERNANCA_E_CONSUMO.md) e o [quadro de maturidade](../governanca/maturidade/MATURIDADE.md) |

**Apresentações com os números de um painel:** o time de dados gera slides para seis usos, da diretoria à reunião periódica, com os mesmos
números do painel ([modelos](../paineis_html/README.md#apresentações-os-mesmos-números-por-público)). Ao ler um slide que veio de um relatório do Power BI,
olhe o rodapé: ele diz o período, se os números já foram homologados e se o Power BI abre com algum filtro.

**Apresentações, no Claude (privadas; o dono compartilha):**

| Público | Apresentação |
|---|---|
| Qualquer público, com um índice para escolher a parte | ["Pós-venda: o projeto inteiro"](https://claude.ai/artifact/R2vf3ZYk2raNnK5qFwesaF) (56 slides; começa pelo que o framework entrega; [cópia](apresentacoes/README.md)) |
| Cliente: o financeiro do pós-venda | "Pós-venda: seus produtos de dados" |
| Diretoria do cliente | "Pós-venda: visão para a diretoria" |
| Diretoria de dados | "Pós-venda: visão para o diretor de dados" (27/12: o estado na v1.19.1, com medições até 18/12, e as decisões pendentes); o histórico completo está em "Pós-venda: entrega final" (24 slides, números de 04/12) |
| Time técnico | "Pós-venda: apresentação para o time técnico" |
| Quem decide e não é técnico | "Do dado bruto à decisão" (24 slides animados, sem código, com o ganho de cada módulo; [cópia](apresentacoes/README.md)) |
| Quem vai usar ou manter o projeto | "Pós-venda: módulos, conexões e comandos" (20 slides; [cópia](apresentacoes/README.md)) |
