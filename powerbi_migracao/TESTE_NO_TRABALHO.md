# Guia de teste no trabalho

Vai testar também o Copilot e uma base real na mesma ida? Comece pelo [roteiro do teste no trabalho](../specs/harness/ROTEIRO_TRABALHO.md), que aponta para cá.

Para testar com um relatório real. A análise não usa o Databricks; só o passo 4 gasta warehouse.

## Antes

1. **Escolha um relatório simples**, com até 5 páginas, que leia o Databricks, e que você possa usar em teste.
2. **Confirme que pode** copiar a definição dele para a sua máquina. Ela tem nomes de tabelas, regras e textos. O agente de
   código também lê esses documentos: use um que a empresa autorize.
3. Prepare a máquina com `python3 bootstrap.py instalar` (Python 3.11 ou mais novo; no Windows, `py`) e tenha o Databricks CLI com um perfil que leia as tabelas do relatório.
4. Na primeira vez, dê um **apelido** ao relatório, e nunca o nome real. Tudo fica em `specs/.local/`, fora do Git.

Teste da instalação:

```bash
python3 powerbi_migracao/migrar.py testar
```

## 1 · Arquivo (comece por aqui)

No Power BI Desktop: Arquivo > Exportar > Modelo do Power BI (`.pbit`). Ele não leva os dados.

```bash
python3 powerbi_migracao/migrar.py tudo "caminho/do/relatorio.pbit" --nome relatorio_teste
```

Com `.pbix`, o leitor do modelo entra junto. Se a empresa bloqueia a instalação de pacotes, use o `.pbit`:

```bash
uv run --no-project --with pbixray --with pyyaml python powerbi_migracao/migrar.py tudo "caminho/do/relatorio.pbix" --nome relatorio_teste
```

O `.pbix` pode ter vários GB. A leitura usa o disco: deixe livre 4 vezes o tamanho do arquivo. Para usar outro disco, aponte a
variável `TMPDIR` (no Windows, `TEMP`) para ele. Na tela do estúdio, o envio vai até 300 MB; acima disso, escreva o caminho do arquivo.

## 1a · Pela tela, sem comandos

Abra o estúdio e a caixa **Trazer um relatório do Power BI**. Tudo o que vem a seguir também se faz por lá, nas cinco abas
([manual](../paineis_html/MANUAL.md)):

```bash
python3 paineis_html/estudio.py servir
```

## 1b · Uma pasta com vários relatórios

Ponha numa pasta os arquivos que tiver, mesmo que sejam o mesmo relatório em formatos diferentes (`.pbix` com dados,
`.pbix` sem modelo, `.pbit`, `.pbip`):

```bash
python3 powerbi_migracao/migrar.py lote <pasta> --nome lote_teste
```

Recebeu em `.zip`? Não precisa abrir: deixe na pasta, ou aponte o próprio `.zip`.

O `LOTE.md` mostra como os arquivos foram agrupados, a fonte escolhida e se as versões do mesmo relatório diferem.

## 2 · Link

Precisa de permissão de **Colaborador** (Contributor) no workspace do Power BI. **Não precisa do Azure CLI:** a página da Microsoft
abre no navegador, você entra, e o comando segue. Nenhum token é gravado. Se algo estiver bloqueado, veja as outras formas no
[README](README.md#o-que-cada-entrada-traz).

```bash
python3 powerbi_migracao/migrar.py tudo "https://app.powerbi.com/groups/<workspace>/reports/<relatorio>" --nome relatorio_teste
```

## 3 · Leia o resultado

Comece pelo `ASSESSMENT.md`: os big numbers (tabelas, colunas, joins, regras, indicadores, páginas e visuais), os riscos
e o que a migração cobre. Ele também é a baseline: a homologação vai comparar com ele.

Abra em `specs/.local/powerbi/relatorio_teste/`, nesta ordem: `MATRIZ.md`, `FIDELIDADE.md`, `PENDENCIAS.md`, `LINHAGEM.md`.
Se houver pendência, peça ao agente: `/migrar-powerbi resolva as pendências de relatorio_teste`.

## 3b · De onde vêm as tabelas (só API, sem warehouse)

Se o relatório lê o Databricks, ligue as tabelas dele ao Unity Catalog, com o seu acesso:

```bash
python3 powerbi_migracao/migrar.py linhagem relatorio_teste --perfil <perfil>
```

O `LINHAGEM.md` passa a ir do visual até a base bruta. Tabela "não achada" pode ser só falta de permissão.

## 3c · Escolher, acrescentar e ver sem a origem (opcional, sem Databricks)

Na tela do estúdio, são as abas **O que migrar** e **Dados fictícios**. Pelo comando:

1. Edite `escopo.yml`: marque `nao` no que não vai, escolha o `modelo` e ponha um indicador seu em `novos`.
2. Rode `python3 powerbi_migracao/migrar.py escopo relatorio_teste`.
3. Sem acesso à origem? `python3 powerbi_migracao/migrar.py ficticio relatorio_teste` e abra `ficticio/html/relatorio.html`.
   Os números são inventados. `FICTICIO.md` diz o que pedir a quem tem o dado.

## 4 · Números (usa o warehouse)

Só leitura, com o seu acesso. O `<warehouse>` é o id que aparece em SQL Warehouses.

```bash
python3 powerbi_migracao/migrar.py consultar relatorio_teste --perfil <perfil> --warehouse <warehouse>
```

Abra `html/relatorio.html` ao lado do original.

## 5 · Conferência

- **Pelo link:** o comando pergunta cada número ao próprio Power BI e compara. O administrador precisa ter liberado a API
  de consultas (Execute Queries).
- **Pelo arquivo:** preencha a coluna `power_bi` de `CONFERENCIA.csv` com o que o original mostra, com os filtros como na coluna `filtros`, e rode.

```bash
python3 powerbi_migracao/migrar.py conferir relatorio_teste
```

Diferença quase sempre é data: um modelo importado mostra o dado da última atualização.

## 5b · Homologação (o agente confere, explica e refaz)

```bash
python3 powerbi_migracao/migrar.py homologar relatorio_teste --perfil <perfil>
```

Abra `HOMOLOGACAO.md`: o parecer no topo, a seção "Por que não bate" e a matriz. Se a causa é do agente, ele corrige
`decisoes.yml` e roda `refazer` (usa o warehouse, até 3 rodadas). Se é sua (dado de outro dia, uma divergência que você
aceita), escreva em `decisoes.yml` → `aceites` o id da linha, o `motivo`, o seu nome em `aprovado_por` e a
`classe`: `defeito na origem`, `defeito no antigo` ou `mudança aprovada`.

## 5d · Layout (sem warehouse)

1. No Power BI, use Exportar > PowerPoint, como imagem, com os mesmos filtros do painel.
2. Rode `python3 powerbi_migracao/migrar.py layout <apelido> --original <arquivo.pptx>`.
3. Abra o `LAYOUT.html` e anote só o tipo do que ficou diferente (cor, letra, posição), sem nome nem número do relatório.

Sem PowerPoint, salve um `.png` por página numa pasta, com o nome da página e sem os menus.

## 5c · Tempo: Power BI × Databricks

Pelo link, a homologação já mede. Pelo arquivo: no Power BI Desktop, abra Exibir > Analisador de desempenho, clique
em Iniciar gravação e em Atualizar visuais em cada página, depois em Exportar. Então:

```bash
python3 powerbi_migracao/migrar.py desempenho relatorio_teste --analisador <arquivo exportado>.json
```

## 6 · Publicar, se valer a pena

- **AI/BI:** `python3 powerbi_migracao/migrar.py publicar relatorio_teste --perfil <perfil> --warehouse <warehouse>` mostra o
  comando de criação, sem rodar.
- **React:** siga `react/LEIA.md`.
- **HTML:** é só enviar o arquivo, se os números puderem sair. Quem tem o arquivo tem os dados.

## Se algo falhar

| Mensagem | O que fazer |
|---|---|
| "relatório ligado a um modelo publicado", "falta o modelo" | abra o `O_QUE_PEDIR.md` da pasta de saída, peça o modelo e rode de novo com `--modelo`; ou use o link |
| "O modelo não tem … campo(s) que o relatório usa" | confira se é o modelo certo e a versão certa |
| "não o modelo deste .pbix" | as páginas já foram lidas; o aviso diz o que faltou. Rode de novo com o `.pbit`, ou libere espaço |
| "acima do limite de 2 GB" | é um limite antigo da ferramenta, retirado em 18/12: atualize o repositório com `git pull` |
| pbixray | salve como `.pbit`, ou use o comando com `uv run` |
| confidencialidade | o arquivo tem rótulo que o criptografa: use o link, ou peça uma cópia sem rótulo |
| `AADSTS…` no login | a empresa bloqueia o aplicativo de login: peça um à TI (`PBI_CLIENT_ID`), ou baixe o arquivo no Power BI |
| certificado não reconhecido | peça o `.pem` à TI e aponte `SSL_CERT_FILE` para ele |
| 401 ou 403 no link | falta a permissão de Colaborador, ou o administrador bloqueou a API |
| a consulta falhou | o seu perfil não lê a tabela, ou a coluna mudou: veja em `LINHAGEM.md` |
| muitos visuais pendentes | o relatório usa recursos que o tradutor não cobre: a matriz já recomenda manter o Power BI |

## O que anotar

| Pergunta | Resposta |
|---|---|
| Quantos visuais: iguais, com troca, pendentes? | |
| Que funções DAX ficaram pendentes? | |
| Quantos números bateram e quantos não? | |
| Parecer da homologação e quantas rodadas até ele? As causas apontadas estavam certas? | |
| Os big numbers do assessment batem com o que você sabe do relatório? | |
| A origem de cada tabela, até a base bruta, está certa? Faltou alguma? | |
| As melhorias propostas fazem sentido? Qual você aplicaria primeiro? | |
| Tempo de abertura das páginas: Power BI × Databricks? | |
| Na pasta, o agrupamento das versões acertou? | |
| Deu para deixar de fora e acrescentar o que você queria? | |
| O dado fictício pareceu plausível? O que ficou estranho? | |
| A recomendação da matriz fez sentido? Que peso você mudaria? | |
| Quanto tempo levou? | |

Traga de volta só a tabela, sem nome de tabela, de medida nem de pessoa. Este repositório é público.
