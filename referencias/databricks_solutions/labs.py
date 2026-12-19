"""Catálogo dos repositórios ativos da org databrickslabs, para o guia de opções (N89, 10/12/2026).

Os 6 projetos vigiados pelo loop noturno (`LABS_VIGIADOS` em noturno/noturno.py) foram triados em 02/12/2026; os outros
36 ativos foram lidos (descrição e README, por `gh`) em 10/12/2026. Os projetos Labs não têm suporte formal nem SLA: a
regra do projeto é aproveitar a ideia e só instalar o que já é dependência (DQX e dbldatagen).

Mesmos campos de `catalogo.py` (n, c, r, fe, fn, f, u, k, b, s, sn), mais a camada e as práticas do framework
(cm, pr) quando a categoria não basta. Gera `labs.json` (com estrelas, linguagem e último push de `repos_labs.json`),
lido por `gerar_opcoes.py`. A trava: todo repositório ativo da databrickslabs está aqui, e nenhum a mais.

    gh repo list databrickslabs --limit 300 --no-archived --json <campos> > repos_labs.json   # quando a org mudar
    python3 labs.py && python3 gerar_opcoes.py
"""
import json
from pathlib import Path

from catalogo import CATEGORIAS

AQUI = Path(__file__).parent
ORG = "databrickslabs"
NAO_INSTALAR = "Projeto Labs, sem suporte formal nem SLA: aproveitar a ideia, não instalar."

LABS = [
    # ---------------- em uso no projeto ----------------
    dict(n="dqx", c="GOV", r="A", fe="S", cm="Qualidade e Governança", pr="P09, P11, P38, P41",
         f="Biblioteca de qualidade de dados para DataFrames e tabelas PySpark (checagens em YAML ou código, perfilamento, "
           "quarentena) e o DQX Studio, app para cadastrar regras e acompanhar as execuções.",
         u="Biblioteca: `pip install databricks-labs-dqx` num job e checagens em YAML. Studio: app do Databricks com Lakebase.",
         k="Regras de qualidade que barram ou avisam, checagens geradas de um perfil dos dados ou de um contrato de dados "
           "(ODCS, na versão em desenvolvimento), monitoramento por janelas, impressão digital de cada regra nas métricas.",
         b="Já é a ferramenta de qualidade do pos_venda: trilha B (Studio como app) no domínio e trilha A (biblioteca num "
           "job) como modelo para quem não pode conceder privilégio no catálogo.",
         s="aplicado", sn="Fases 7 e 14: DQX Studio no pos_venda (P11) e dqx_codigo/ (P38); versão fixada e trocada só com "
                          "o teste da trilha A e a paridade. Pendentes: N90 (checagens do contrato ODCS) e N91 "
                          "(rule_fingerprint na vigência)."),
    dict(n="dbldatagen", c="ENG", r="A", fe="S", cm="Dados", pr="P04, P10",
         f="Gerador de dados sintéticos em escala no Spark, com distribuições, chaves e relacionamentos declarados.",
         u="`pip install dbldatagen` e uma especificação de colunas por DataFrame.",
         k="Dados de teste quando o dado real não pode sair do ambiente ou ainda não existe; defeitos injetados de propósito.",
         b="Gera a carteira sintética e os incidentes plantados do pos_venda.",
         s="aplicado", sn="Fase 1 (P04): a carga diária e as bases fictícias dos pilotos."),
    # ---------------- triados em 02/12 (LABS_VIGIADOS) ----------------
    dict(n="ontos", c="GOV", r="M", fe="C", cm="Governança e Consumo", pr="P14, P53",
         fn="App com Postgres: ocuparia a última vaga de app e pediria um banco no projeto Lakebase.",
         f="Catálogo de negócio sobre o Unity Catalog: domínios, produtos de dados e contratos de dados ODCS v3.1, com "
           "revisão por responsáveis.",
         u="Implantar o app, ligar ao Unity Catalog e cadastrar domínios, produtos e contratos.",
         k="Contrato de dados (ODCS) com fluxo de revisão e aprovação pelos responsáveis; catálogo de negócio por domínio.",
         b="A ideia do contrato ODCS já está no projeto sem o app (contratos/pos_venda_gold.odcs.yaml, por "
           "governanca/contratos.py). " + NAO_INSTALAR,
         s="adiado", sn="Triagem de 02/12: aproveitada a ideia (contrato ODCS gerado por código e conferido na sonda); "
                        "instalar só se o contrato precisar de revisão por responsáveis num app."),
    dict(n="automated-uc-metric-views", c="SEM", r="M", fe="C", cm="Semântica", pr="P19, P47",
         fn="App com Lakebase; mesma ferramenta publicada na databricks-solutions. {}".format(NAO_INSTALAR),
         f="Recomenda e cria metric views a partir das consultas que se repetem e custam no `system.query.history`: minera o formato das consultas, gera o YAML e o DDL, valida reescrevendo os exemplos com MEASURE() e acompanha a adoção todo dia.",
         u="Um bundle com app (React, FastAPI e Lakebase), um job de descoberta e um job de adoção; o modelo de linguagem só escreve nomes e descrições.",
         k="Descobrir que métricas o uso real pede, cobrir consultas repetidas com uma metric view governada, medir se cada view é lida ou regrediu.",
         b="Mesma leitura do repositório de mesmo nome na databricks-solutions: aproveitar a ideia (consultas repetidas fora das metric views), sem instalar."),
    dict(n="ontobricks", c="SEM", r="M", fe="C", cm="Semântica", pr="P17, P25",
         fn="App com Lakebase e chamadas de LLM.",
         f="Fábrica de contexto: transforma tabelas do Unity Catalog numa camada de contexto certificada, com grafos de "
           "conhecimento em padrões abertos.",
         u="Implantar o app, apontar para os schemas e revisar a ontologia gerada.",
         k="Ontologia com ciclo rascunho, revisão e publicado; restrições por entidade; grafo de conhecimento para agentes.",
         b="Ideias para a ontologia do pos_venda (ciclo de publicação e restrição por entidade). " + NAO_INSTALAR,
         s="adiado", sn="Triagem de 02/12: app, Lakebase e LLM; a ontologia do projeto sai de governanca/ontologia.py."),
    dict(n="sdp-meta", c="ENG", r="M", fe="S", cm="Dados", pr="P06, P39",
         f="Framework de pipelines declarativos (Spark Declarative Pipelines) dirigidos por metadados, para bronze e silver.",
         u="Descrever origens e destinos num arquivo de metadados e gerar os pipelines.",
         k="Muitas origens com o mesmo padrão de bronze e silver; onboarding de tabela nova sem escrever pipeline.",
         b="Opção do spec aplicar-base-bruta (§ 10) quando uma base tiver muitas origens; o pos_venda tem uma só."),
    dict(n="pytester", c="DEV", r="B", fe="S", cm="Fundação (ferramentas)", pr="P02",
         f="Fixtures de pytest para testar código Databricks contra um workspace (schemas, tabelas e jobs temporários).",
         u="`pip install databricks-labs-pytester` e as fixtures nos testes.",
         k="Testes de integração que criam objetos com nome único e garantem a limpeza.",
         b="Padrão dos ensaios do projeto (schema temporário com nome único e limpeza garantida). " + NAO_INSTALAR),
    dict(n="lsql", c="DEV", r="B", fe="S", cm="Fundação (ferramentas)", pr="P02",
         f="Camada leve de execução de SQL sobre o SDK do Databricks (paginação, linhas tipadas).",
         u="`pip install databricks-labs-lsql` e o executor de statements.",
         k="Scripts que rodam SQL no warehouse sem Spark.",
         b="Referência para governanca/sql_util.py, que já pagina e reconhece a cota esgotada. " + NAO_INSTALAR),
    dict(n="lakemeter-oss", c="PLT", r="M", fe="C", cm="Custo e uso", pr="P30, P34",
         fn="Estimador com preços de lista; no Free Edition o custo é a preço de lista (ListCost).",
         f="Estimador de custo de workloads Databricks: dimensionamento, preço de DBU, custo de nuvem e estimativas exportáveis.",
         u="Rodar localmente ou como app e descrever o workload a estimar.",
         k="Estimar o custo antes de rodar ou de dimensionar um workload novo.",
         b="Ideia: estimar o custo antes de rodar, enquanto a FinOps (pos_venda.finops) mede depois. " + NAO_INSTALAR),
    # ---------------- lidos em 10/12 ----------------
    dict(n="discoverx", c="GOV", r="B", fe="C", fn="Roda com Spark; serverless em notebook.",
         f="Canivete para administração: aplica modelos de SQL a muitas tabelas de uma vez e procura dados por padrão.",
         u="`pip install dbl-discoverx` num notebook e um modelo de SQL com {full_table_name}.",
         k="Operação em lote sobre muitas tabelas (DESCRIBE DETAIL, OPTIMIZE, VACUUM), busca de dado pessoal por padrão.",
         b="A conformidade e o tuning já leem o information_schema e as tabelas de sistema por código; útil só com muitos schemas."),
    dict(n="dataframe-rules-engine", c="GOV", r="B", fe="C", fn="Biblioteca Scala; sem atualização desde 2024.",
         f="Motor de regras extensível para validar DataFrames e Datasets (Scala).",
         u="Dependência Scala e regras declaradas em código.",
         k="Validação de dados em pipelines Scala.",
         b="O DQX cobre a mesma necessidade em Python e já está em uso."),
    dict(n="lakebridge", c="MIG", r="B", fe="C", fn="Avaliação e conversão rodam localmente; a reconciliação usa o workspace.",
         f="Acelera migrações para o Databricks: avaliação do legado, conversão de SQL e reconciliação de dados.",
         u="`databricks labs install lakebridge` e os comandos de assessment, transpile e reconcile.",
         k="Migrar um data warehouse legado (SQL Server, Oracle, Teradata e outros) para o Databricks.",
         b="Só se uma base de trabalho vier de um warehouse legado com SQL a converter; o pos_venda nasceu no Databricks."),
    dict(n="lakeflow-community-connectors", c="ING", r="B", fe="C",
         fn="Conectores da comunidade, sem SLA; rodam em pipelines declarativos.",
         f="Conectores de origem mantidos pela comunidade, sobre a Python Data Source API e os pipelines declarativos.",
         u="Escolher o conector, configurar a origem e criar o pipeline.",
         k="Origem sem conector gerenciado do Lakeflow Connect.",
         b="Os dados do pos_venda são sintéticos; volta quando houver origem real sem conector gerenciado."),
    dict(n="mcp", c="AGT", r="B", fe="C", fn="O Databricks já oferece servidores MCP gerenciados.",
         f="Servidores MCP do Databricks (Unity Catalog, Genie, funções) para agentes.",
         u="Rodar o servidor MCP e ligar ao cliente de agente.",
         k="Expor tabelas, funções e espaços Genie a um agente fora do Databricks.",
         b="As funções de regra e os espaços Genie poderiam ser ferramentas de um agente; nenhum agente pede isso hoje."),
    dict(n="chatx", c="SEM", r="B", fe="C", fn="Pede um bot no Microsoft Teams; código experimental.",
         f="Bot experimental que conversa com a Genie pela API, num chat como o Microsoft Teams.",
         u="Configurar o bot e o espaço Genie.",
         k="Levar a Genie para o chat da empresa.",
         b="Só se o negócio pedir a Genie no Teams; a interface nativa atende."),
    dict(n="coding-agents-databricks-apps", c="DEV", r="B", fe="C",
         fn="Ocuparia a última vaga de app; sem modelos Claude no Model Serving.",
         f="Roda agentes de código (Claude Code, Codex, Gemini CLI e outros) no navegador, como app do Databricks.",
         u="Implantar o app e ligar ao provedor do modelo.",
         k="Agente de código dentro do workspace, sem instalar nada na máquina.",
         b="O projeto já roda os agentes de código fora do workspace (Mac e nuvem)."),
    dict(n="kasal", c="AGT", r="B", fe="C", fn="App com chamadas de LLM; ocuparia a última vaga de app.",
         f="App para montar fluxos de agentes de IA de forma visual.",
         u="Implantar o app e desenhar os agentes e as tarefas.",
         k="Fluxos de vários agentes sem escrever código.",
         b="Sem caso de agente no pos_venda hoje."),
    dict(n="vibescaler", c="MLO", r="B", fe="C", fn="App com MLflow e LLM juiz.",
         f="Especialistas definem o que é uma boa resposta de um agente, anotam traces do MLflow e alinham um juiz LLM a eles.",
         u="Implantar o app, criar o projeto de avaliação e chamar os especialistas.",
         k="Avaliar a qualidade de um agente com o critério do negócio, em escala.",
         b="Ideia para a avaliação da Genie com especialistas; hoje os benchmarks e a triagem bastam (P21, P24)."),
    dict(n="pylint-plugin", c="DEV", r="B", fe="S",
         f="Plugin do PyLint com regras para código Databricks (notebooks, dbutils, Spark).",
         u="`pip install databricks-labs-pylint` e ativar o plugin.",
         k="Padronizar o código Python de notebooks e jobs.",
         b="O CI compila e testa os scripts; o lint entraria se o time crescer."),
    dict(n="dbx", c="DEV", r="N", fe="C", fn="Substituído pelos bundles (Declarative Automation Bundles).",
         f="Extensões antigas da CLI para desenvolvimento e implantação de workflows.",
         u="Não usar: os bundles substituem.", k="Projetos legados que ainda usam dbx.",
         b="Nenhum: o projeto usa bundles (P02)."),
    dict(n="ucx", c="MIG", r="N", fe="C", f="Migração automatizada do Hive metastore para o Unity Catalog.",
         u="`databricks labs install ucx` e o assessment.", k="Workspace com tabelas no Hive metastore.",
         b="Nenhum: o pos_venda nasceu no Unity Catalog."),
    dict(n="migrate", c="MIG", r="N", fe="C", fn="Sem atualização desde 2023.",
         f="Ferramentas antigas para migrar ativos entre workspaces.", u="Scripts de exportação e importação.",
         k="Mover ativos entre ambientes.", b="Nenhum: os ativos do projeto são código e bundles."),
    dict(n="databricks-sync", c="MIG", r="N", fe="C", fn="Experimental, sem atualização desde 2024.",
         f="Sincroniza um ambiente Databricks de origem com um de destino.", u="Terraform gerado pela ferramenta.",
         k="Recuperação de desastre entre workspaces.", b="Nenhum: os ativos do projeto são código e bundles."),
    dict(n="access-insights", c="PLT", r="N", fe="N", fn="Lê logs de storage da nuvem, que o Free Edition não expõe.",
         f="Painel que mostra quem lê e escreve tabelas externas, para escolher quais converter em gerenciadas primeiro.",
         u="Importar o painel e ligar aos logs de storage.", k="Converter tabelas externas do Unity Catalog em gerenciadas.",
         b="Nenhum: as tabelas do projeto já são gerenciadas."),
    dict(n="databricks-network-policy-helper", c="PLT", r="N", fe="N", fn="Políticas de rede são da conta.",
         f="CLI que propõe políticas de rede da conta a partir do tráfego visto nas tabelas de sistema.",
         u="Rodar a CLI em modo de ensaio e revisar antes de aplicar.", k="Fechar a rede de um workspace de produção.",
         b="Nenhum no Free Edition."),
    dict(n="migrate-ip-acls", c="PLT", r="N", fe="N", fn="Políticas de rede são da conta.",
         f="Recria a lista de IPs de um workspace como política de entrada por contexto.",
         u="Rodar a CLI com o workspace de origem.", k="Migrar listas de IPs para políticas de rede.",
         b="Nenhum no Free Edition."),
    dict(n="partner-connect-api", c="PLT", r="N", fe="N", fn="Contrato para parceiros do Partner Connect.",
         f="Especificação da API do Partner Connect para parceiros integrarem produtos ao Databricks.",
         u="Seguir o contrato e a certificação.", k="Parceiro que quer aparecer no Partner Connect.", b="Nenhum."),
    dict(n="splunk-integration", c="PLT", r="N", fe="C", f="Add-on do Splunk para consultar e acionar o Databricks.",
         u="Instalar o add-on no Splunk.", k="Empresa que monitora pelo Splunk.", b="Nenhum: sem Splunk no projeto."),
    dict(n="delta-oms", c="PLT", r="N", fe="C", fn="Sem atualização desde 2023.",
         f="Repositório central dos logs de transação do Delta e de métricas operacionais das tabelas.",
         u="Job que coleta os logs das tabelas.", k="Observar muitas tabelas Delta.",
         b="Nenhum: as tabelas de sistema e a sustentação cobrem a operação."),
    dict(n="delta-sharing-java-connector", c="ING", r="N", fe="C", f="Conector Java para ler Delta Sharing em qualquer JVM.",
         u="Dependência Java.", k="Consumir dados compartilhados fora do Spark, numa aplicação Java.", b="Nenhum."),
    dict(n="geobrix", c="ENG", r="N", fe="C", f="Biblioteca de processamento geoespacial de alto desempenho.",
         u="Dependência Python ou Scala no cluster.", k="Análise espacial em escala.", b="Nenhum: sem dado geográfico além da UF."),
    dict(n="impulse", c="ENG", r="N", fe="C", f="Análise de séries temporais de medição em larga escala (sensores), entre a silver e a gold.",
         u="Biblioteca Python sobre Spark e Delta.", k="Dados de sensores e telemetria.", b="Nenhum."),
    dict(n="tempo", c="ENG", r="N", fe="C", f="API de séries temporais no Spark: defasagens, janelas móveis, junções AS OF.",
         u="Biblioteca Python.", k="Séries temporais financeiras ou de IoT.",
         b="Nenhum: as métricas de tempo do projeto saem das metric views (P19)."),
    dict(n="brickster", c="DEV", r="N", fe="C", f="Kit em R para o Databricks.", u="Pacote R.", k="Times que trabalham em R.",
         b="Nenhum: o projeto é Python e SQL."),
    dict(n="databricks-sdk-r", c="DEV", r="N", fe="C", fn="Experimental, sem atualização desde 2024.",
         f="SDK do Databricks para R.", u="Pacote R.", k="Automação em R.", b="Nenhum: o projeto é Python e SQL."),
    dict(n="blueprint", c="DEV", r="N", fe="S", f="Base comum dos projetos Labs em Python (instalador, logs, testes).",
         u="Dependência dos projetos Labs.", k="Escrever um projeto Labs novo.", b="Nenhum."),
    dict(n="sandbox", c="EDU", r="N", fe="C", f="Coleção de projetos experimentais dos Labs.",
         u="`databricks labs install sandbox`.", k="Explorar protótipos.", b="Nenhum."),
    dict(n="firefly", c="APP", r="N", fe="C", f="Front-end próprio (Next.js) para o Databricks, com apps embutidos e várias formas de login.",
         u="Configurar o OAuth e implantar fora do Databricks.", k="Portal próprio sobre o workspace.", b="Nenhum."),
    dict(n="meta-conversions-api-app", c="APP", r="N", fe="C",
         f="App que liga o lakehouse à API de conversões da Meta (marketing).", u="Instalar pelo Marketplace.",
         k="Enviar conversões de marketing para a Meta.", b="Nenhum."),
    dict(n="feature-factory", c="MLO", r="N", fe="C", fn="Sem atualização desde 2023.",
         f="Acelerador para montar features de aprendizado de máquina.", u="Biblioteca e notebooks.",
         k="Engenharia de features para modelos.", b="Nenhum: o projeto não tem modelo."),
    dict(n="doc-qa", c="MLO", r="N", fe="C", fn="Sem atualização desde 2024.",
         f="Ferramenta de avaliação de perguntas e respostas sobre documentação.", u="`pip install` e os avaliadores.",
         k="Avaliar um assistente de documentação.", b="Nenhum."),
    dict(n="dolly", c="AGT", r="N", fe="N", fn="Modelo antigo; treino pede GPU.",
         f="O modelo de linguagem Dolly, treinado na plataforma Databricks (2023).", u="Não usar.",
         k="Histórico.", b="Nenhum."),
    dict(n="tika-ocr", c="AGT", r="N", fe="C", fn="Sem atualização desde 2024.",
         f="Digitalização de documentos com o Apache Tika no Databricks.", u="Formato de entrada no Spark.",
         k="Ler PDFs e imagens em lote.", b="Nenhum: não há documento a ler."),
]


def gerar():
    meta = {x["name"]: x for x in json.load(open(AQUI / "repos_labs.json")) if not x["isArchived"]}
    nomes = [e["n"] for e in LABS]
    faltando, sobrando = sorted(set(meta) - set(nomes)), sorted(set(nomes) - set(meta))
    dup = sorted({n for n in nomes if nomes.count(n) > 1})
    assert not faltando and not sobrando and not dup, (faltando, sobrando, dup)
    saida = []
    for e in LABS:
        m = meta[e["n"]]
        saida.append({**e, "org": ORG, "cat": CATEGORIAS[e["c"]], "url": m["url"], "stars": m["stargazerCount"],
                      "lang": (m.get("primaryLanguage") or {}).get("name") or "", "push": m["pushedAt"][:10],
                      "arq": m["isArchived"], "fn": e.get("fn", ""), "s": e.get("s", ""), "sn": e.get("sn", "")})
    (AQUI / "labs.json").write_text(json.dumps(saida, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    from collections import Counter
    print(len(saida), "repos da databrickslabs;", Counter(x["r"] for x in saida), Counter(x["s"] or "-" for x in saida))


if __name__ == "__main__":
    gerar()
