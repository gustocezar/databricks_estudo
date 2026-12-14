# Tarefas · <apelido do conjunto>

> Copiado de `specs/aplicar-base-bruta/modelos/TAREFAS.md`. Contrato: [SPEC](../aplicar-base-bruta/SPEC.md). Comandos de
> cada tarefa, em ordem: [passo a passo](../aplicar-base-bruta/PASSO_A_PASSO.md).
> Marque `[x]` só depois de rodar a **verificação** e anotar o resultado na linha "Resultado". Tarefa com **G#** para e
> pede aprovação antes de executar (R2).

**Bases (só apelidos):** `<origem_a, origem_b…>` · **Desenho:** 1 / 2 / 3 · **Perfil:** `<perfil>` · **Destino:** `<catalogo>.<prefixo>_*` ·
**Código:** `<pasta>` · **Trilha DQX:** A / B

> **Plano por módulos (P50):** nucleo, regras, qualidade, antes_depois. As tarefas dos outros módulos saíram; veja `PLANO.md`.

## E0 · Acesso e permissões

- [x] **T0.0 · G0** Perguntar quais bases entram, o papel de cada uma e o desenho (SPEC § 10). Não escolher sozinho (R9).
  - Dar um apelido genérico a cada base e gravar o nome real só em `specs/.local/origens.yml` (SPEC § 11, R10).
  - Verificação: `ORIGENS.md` com a lista, o desenho e a matriz de fatos × dimensões aprovados; D-000 registrada;
    `python3 governanca/apelidos.py verificar` sem achado.
  - Saída: ORIGENS e DECISOES. Resultado: (06/12/2026) base fictícia de sinistros escolhida pelo dono para provar a P50 (G0): origem_e (avisos de sinistro) e origem_f (indenizações pagas), geradas por `base_ficticia_sinistros.py`; nomes reais só em `specs/.local/origens.yml`. Desenho de fatos e dimensões não se aplica: o medalhão ficou fora do plano (G11).
- [x] **T0.0b · G0** Verificar a linhagem da base e o que já existe a partir dela (SPEC § 14).
  - Verificação: `python3 governanca/linhagem_base.py verificar <base>... --saida specs/<apelido>` gravou
    `LINHAGEM.md`, com apelidos. Se há fato ou dimensão, o dono escolheu A, B ou C (D-007). Na A, `ASSESSMENT.md` está
    gravado e cada item que falta virou ação no plano. Na B, a comparação fica marcada para o fim do T3.7 e do T6.2.
  - Saída: LINHAGEM, ASSESSMENT (A) e DECISOES. Resultado: `linhagem_base.py verificar`: 0 ativos a jusante, 0 espaços Genie: nada existe a partir das bases (opção C, seguir do zero).
- [x] **T0.1** Confirmar perfil e usuário.
  - Verificação: `databricks current-user me --profile <perfil>` retorna o seu usuário.
  - Saída: FICHA § Ambiente. Resultado: perfil `dbx-workshop` válido; o usuário foi confirmado pelo `bundle validate` (o e-mail não vai para o Git).
- [x] **T0.2** Detectar o cenário e anotar os grants da base e do destino.
  - Verificação: `python3 governanca/cenario.py detectar … --saida specs/<apelido>` gravou `CENARIO.md`, com o nível que
    cabe e o caminho de cada bloco (P43). Os grants (`SHOW GRANTS ON CATALOG …`, `SHOW GRANTS ON SCHEMA …` e a
    consulta do dono, FICHA § Consultas do perfil) estão na ficha: `SHOW GRANTS` não lista o dono, e o dono pode
    conceder (L93).
  - Saída: `CENARIO.md` e FICHA § Permissões. Resultado: `cenario.py detectar`: `CENARIO.md` gravado, conformidade e execução em N1; nomes reais trocados pelo apelido.
- [x] **T0.3 · G1** Decidir catálogo, schemas de destino e pasta do código; nunca o schema da base (R1).
  - Verificação: decisão D-001 registrada.
  - Saída: DECISOES. Resultado: D-001: catálogo `catalogo_piloto` (o do piloto C08), schemas próprios `sinistros_regras` e `sinistros_dq` (G1, escolha do dono), código em `dominios/piloto_sinistros/`; nada no schema da base (R1).
- [x] **T0.4 · G2** Decidir a trilha do DQX pela regra do SPEC § 8 e o caminho dos outros blocos.
  - Verificação: decisão D-002 com o caminho que o `CENARIO.md` escolheu para cada bloco, ou o motivo para outro.
  - Saída: DECISOES. Resultado: D-002: trilha A (DQX como código), escolhida com os módulos (G2); sem app.

## E1 · Ficha da base

- [x] **T1.1** Ler a estrutura da base.
  - Verificação: `databricks experimental aitools tools discover-schema <tabela> --profile <perfil>` com colunas e
    tipos copiados para a ficha.
  - Saída: FICHA § Colunas. Resultado: 2 tabelas, 15 colunas (10 em origem_e, 5 em origem_f), dinheiro em DECIMAL; ver `DESCOBERTA.md`.
- [x] **T1.2** Descobrir a base pelos dados (SPEC § 13): `governanca/descobrir_base.py descobrir`, só leitura e só agregados
  (R1, R11). Mostrar ao dono o grão e a chave propostos, a ótica financeira e as perguntas, e esperar as respostas.
  - Verificação: `DESCOBERTA.md` gravado com apelidos; motor da análise decidido (D-005); respostas do dono na FICHA.
  - Saída: DESCOBERTA, FICHA e DECISOES. Resultado: `descobrir_base.py descobrir`: 40.076 e 25.005 linhas; quase-chave sinistro_id (76 repetidas) e indenizacao_id (30); 3 incoerências de data no futuro (59 violações em 34 linhas distintas: as 25 de ocorrência e as 25 de aviso caem nas mesmas linhas de origem_e, mais 9 pagamentos de origem_f; N60); relação origem_f→origem_e com 0,37% de órfãos; 2 colunas de dado pessoal. A 1ª rodada achou datas legítimas no futuro, um defeito do gerador, corrigido e regerado antes do G3.
- [x] **T1.2b** Completar o perfil, só com `SELECT` (R1), no que a descoberta não cobriu:
  - linhas por dia de extração;
  - nulos por coluna;
  - chaves duplicadas;
  - domínios de status, forma de pagamento e periodicidade;
  - faixas de datas e valores.
  - Verificação: os números estão na ficha, com a consulta usada.
  - Saída: FICHA § Perfil. Resultado: nada além da descoberta: o plano não tem medalhão nem painel de negócio que peçam faixas.
- [x] **T1.3 · G3** Responder às perguntas da ficha e escolher o perfil pronto (A a E do playbook).
  - Verificação: nenhuma pergunta em branco.
  - Saída: FICHA. Resultado: G3 (06/12/2026, dono): repetição é duplicata (regra de unicidade como aviso), CPF nulo é aviso, valores todos em reais.

> **Escolha dos módulos (G11, SPEC § 15):** rode `governanca/modulos.py avaliar` e, com a escolha do dono, `planejar
> --gravar-tarefas`. Este arquivo fica só com as tarefas dos módulos escolhidos; sem escolha, vale o spec inteiro.

## E2 · Mapeamento

- [x] **T2.3 · G4** Listar as regras de erro e de aviso, com nome estável (P09), a partir do
  [questionário do negócio](../../regras/questionario/QUESTIONARIO_NEGOCIO.md) respondido pela área dona.
  - Use como base as 14 regras de `regras/catalogo/catalogo_regras.yml`.
  - Considere também um aviso de chave repetida (pendência + dia + tipo); o ensaio achou 10.277 na bronze.
  - Regra que já mudou no passado entra com duas versões e vigência pela data do dado (P41).
  - Verificação: lista no MAPEAMENTO § Regras e catálogo copiado para a pasta do código, com
    `gerar_catalogo.py validar` ok.
  - Saída: MAPEAMENTO e catálogo. Resultado: G4 (06/12/2026, dono aprovou as 12): `specs/piloto_sinistros/regras/origem_e.yml` (8) e `origem_f.yml` (4), 5 de erro e 7 de aviso; 11 vêm da descoberta e 1 (`aviso_antes_da_ocorrencia`) é candidata do agente. Ficaram de fora 2 comparações entre tabelas que o DQX não checa por linha (pago acima do reclamado, pagamento antes do aviso).




## E4 · Qualidade: siga só a trilha escolhida em T0.4

### Trilha A · DQX como código

- [ ] **T4A.1** Gerar regras candidatas com `DQProfiler` e `DQGenerator` numa amostra e revisar
  ([dqx_codigo/README.md](../../dqx_codigo/README.md)).
  - Verificação: candidatas aceitas ou recusadas no MAPEAMENTO § Regras.
  - Resultado: não rodado: as candidatas vieram da descoberta (T1.2), como no piloto C08; o `DQProfiler` fica opcional, com cota e o sim do dono.
- [x] **T4A.2** Copiar `dqx_codigo/` e adaptar o YAML: colunas, domínios, catálogo das funções; mesmos nomes da barreira.
  - Verificação: `python3 -c "import yaml; yaml.safe_load(open('checks_<nome>.yml'))"` e
    `databricks bundle validate`.
  - Resultado: `dominios/piloto_sinistros/gerar_qualidade.py gerar`: 12 checagens em `src/dqx/checks_origem_{e,f}.yml`, cada uma com o filtro da vigência na coluna de data da base (P41); `testar` 8/8.
- [x] **T4A.3 · G6** Fazer o deploy e rodar numa janela conhecida (`filtro`).
  - Verificação: run SUCCESS; erros do DQX = quarentena da barreira na janela; toda regra em `dq_metricas_regras`.
  - Resultado: G6 (06/12/2026, sim do dono): `bundle deploy -t dev` e uma execução do job `piloto_sinistros_qualidade`: SUCCESS em cerca de 5,5 min. `conferir --gravar`: 10 das 12 regras reprovaram linhas e 2 ficaram em zero (status e forma de pagamento), números em `qualidade_conferencia.json`.
- [ ] **T4A.4** Montar o painel de qualidade sobre `dq_metricas_regras` (P12).
  - Verificação: todas as consultas do painel testadas no warehouse antes do deploy.
  - Resultado: não feito: o painel de qualidade não entrou nesta prova; as métricas estão em `sinistros_dq.dq_metricas_regras` e `qualidade_conferencia.json`.
- [x] **T4A.5 · G6** Pôr o DQX como tarefa no fim do job diário.
  - Verificação: run do job inteiro SUCCESS.
  - Resultado: adaptado: sem medalhão (fora do plano), o DQX é o próprio job, sem agenda (a sustentação também ficou fora do plano).

### Trilha B · DQX Studio como app

- [ ] **T4B.1 · G8** Confirmar os pré-requisitos:
  - vaga de app, Lakebase, warehouse e service principal;
  - `USE CATALOG` e `CREATE SCHEMA` concedidos ao service principal do app.
  - Verificação: grants conferidos com `SHOW GRANTS`.
  - Resultado:
- [ ] **T4B.2 · G8** Instalar o Studio conforme [dqx_studio/README.md](../../dqx_studio/README.md).
  - Verificação: o app RUNNING e o log com "Application startup complete" (L85).
  - Resultado:
- [ ] **T4B.3** Criar as views de janela, as regras e o Registro com as tabelas monitoradas (M5, trilha B).
  - Verificação: as tabelas aparecem no menu do Studio.
  - Resultado:
- [ ] **T4B.4 · G6** Rodar o `registro_studio.py executar`.
  - Verificação: todas as execuções SUCCESS com nota; reprovados = quarentena da barreira.
  - Resultado:

### Comum às duas trilhas

- [x] **T4.8 · G5** Criar o catálogo, a triagem e as visões de retroalimentação (`gerar_catalogo.py aplicar`) e rodar
  `conferir` e os cenários do catálogo (P41).
  - Verificação: `conferir` sem falha; cada regra com uma versão por dia da base; falhas da barreira na visão = linhas
    da quarentena.
  - Resultado: G5 (06/12/2026, sim do dono): `gerar_qualidade.py aplicar regras` criou os 2 schemas, o catálogo (12 versões), a triagem e as 4 visões; a `v_falhas_regras` lê só o DQX (não há barreira).

- [x] **T4.9** Montar o plano de ação: cada regra com reprovação ganha dono, ação e critério de pronto
  ([05](../../docs/05_SKILLS_E_GANHOS.md)). Combinar com o dono o rito semanal de triagem sobre `v_triagem_pendente`.
  - Verificação: tabela em DECISOES § Plano de ação; dono e dia do rito registrados.
  - Resultado: `aplicar triagem`: uma triagem `esperado` por regra com falha até 06/12 (defeitos plantados), com dono por base (regulação de sinistros, pagamento de indenizações) e a ação; com dado real, a área dona corrige na origem.











## E9 · Antes × depois (fechamento, P49)

- [x] **T9.1** Registrar a base em `DOMINIOS` de `governanca/antes_depois.py` e gerar o antes × depois
  (`gerar --dominio <nome>`), sem rede e sem cota.
  - Verificação: `antes_depois.py checar` sem falha; as 9 dimensões medidas dos dois lados, ou o motivo de cada
    "não medido" anotado aqui; nenhum número fora do que os arquivos citados dão.
  - Resultado: `antes_depois.py gerar --dominio piloto_sinistros`: Qualidade medida dos dois lados; as outras 8 dimensões aparecem como "fora do plano (P50)". `checar` sem falha.
- [x] **T9.2** Levar o antes × depois às entregas por público (P48): o slide de antes × depois cita
  `ANTES_DEPOIS.md`, e o que ficou pendente com o dono aparece ao lado.
  - Verificação: cada número do slide está na tabela gerada; nada de ganho de negócio sem o número do negócio.
  - Resultado (13/12/2026): o piloto não tinha apresentação (a T6.4 ficou fora do plano, D-008); nasceu a
    "Piloto de sinistros: antes × depois", privada, com 3 slides no molde da do piloto C08 (cores do `deck.css` do
    molde, iguais ao bloco `apresentacao` de `marca.json`). O slide "De 2 bases brutas a 12 regras medidas" traz as 9
    dimensões de `ANTES_DEPOIS.md` (gerado em 11/12), que ele cita no rodapé: Qualidade medida dos dois lados (3
    incoerências e 59 violações, sem regra → 12 regras, 5 de erro e 7 de aviso; 10 de 12 reprovaram linhas em 07/12)
    e as outras 8 como "fora do plano (P50)". O slide seguinte, do que ficou com o dono, cita TAREFAS e DECISOES: o
    número do negócio, que falta e não foi estimado; as 2 checagens entre tabelas fora no G4 (D-010); o painel
    (T4A.4) e o DQProfiler (T4A.1), que gastam cota; e mais módulos (G11). Prova: cada número do slide foi conferido
    contra a tabela gerada; numa cópia local com o CSS do deck, a tabela termina em 888 px (limite 920), nada sobrepõe
    o rodapé e não há texto abaixo de 24 px. Nenhum ganho de negócio entrou: a tabela não o mede.
